"""Mini-hotpot preparation environment, shared by DQN/PPO/A2C and baselines.

The agent chooses how many sets to START preparing every 15 simulated minutes.
Internal time advances one minute at a time, independently of learner updates.
Raw ingredient supply is assumed sufficient; ready stock and WIP are finite.
"""
from dataclasses import dataclass, asdict
from collections import deque
from typing import Optional
import numpy as np
import gymnasium as gym
from gymnasium import spaces


@dataclass(frozen=True)
class HotpotConfig:
    opening_hour: int = 10
    closing_hour: int = 22
    decision_minutes: int = 15
    preparation_minutes: int = 20
    final_admission_minute: int = 660  # 21:00, minutes from 10:00
    seat_capacity: int = 50
    max_action_sets: int = 8
    simultaneous_prep_capacity: int = 12
    reserved_storage_capacity: int = 30  # ready + WIP, reserves a future space
    opening_ready_sets: int = 0  # no free stock: the controller chooses its opening batch
    preopening_minutes: int = 30  # one decision at 09:30, 30 minutes before opening
    patience_min_minutes: int = 20
    patience_max_minutes: int = 35
    patience_grace_minutes: int = 5
    dining_min_minutes: int = 40
    dining_max_minutes: int = 60
    # v1.5: commitment cost at START; credit + base service benefit at SERVE.
    # These coefficients produce +6 served / -4 started, NOT a second closing charge.
    reward_per_served: float = 6.0  # +2 service benefit +4 used-set reimbursement
    cost_per_started_set: float = 4.0
    cost_per_customer_wait_minute: float = 0.05
    cost_per_ingredient_abandonment: float = 12.0
    cost_per_unfulfilled_at_close: float = 12.0

    @property
    def total_minutes(self) -> int:
        return (self.closing_hour - self.opening_hour) * 60

    @property
    def decision_steps(self) -> int:
        assert self.total_minutes % self.decision_minutes == 0
        return self.total_minutes // self.decision_minutes + 1  # 09:30 + 48 operating slots


# Synthetic rates in arrivals/hour, indexed from 10:00 until 22:00.
# These are illustrative, not empirical observations.
ARRIVAL_RATES = {
    "weekday": (4, 7, 14, 20, 14, 9, 7, 8, 13, 20, 16, 7),
    "weekend": (6, 12, 16, 22, 20, 15, 11, 12, 18, 25, 23, 12),
    "holiday": (10, 15, 21, 27, 25, 20, 16, 17, 23, 30, 26, 14),
}
SCENARIOS = ("weekday", "weekend", "holiday", "surge", "drop")


class HotpotEnv(gym.Env):
    """Gymnasium-compatible finite-horizon preparation controller.

    Scenario surge/drop is unannounced to the agent: it receives weekday indicators,
    current time, recent realised arrivals, and inventory/waiting observations only.
    """
    metadata = {"render_modes": []}

    OBSERVATION_NAMES = (
        "day_progress", "time_sin", "time_cos", "ready_stock", "work_in_progress",
        "wip_due_next_interval", "waiting_customers", "longest_wait",
        "seat_occupancy", "recent_arrivals_15m", "recent_arrivals_60m",
        "is_weekend", "is_public_holiday",
    )

    def __init__(self, config: Optional[HotpotConfig] = None, scenario: str = "random"):
        super().__init__()
        self.cfg = config or HotpotConfig()
        if scenario not in (*SCENARIOS, "random"):
            raise ValueError(f"Unknown scenario: {scenario}")
        self.requested_scenario = scenario
        if self.cfg.decision_steps <= 0:
            raise ValueError("Operating day and decision interval are incompatible")
        if not (0 <= self.cfg.opening_ready_sets <= self.cfg.reserved_storage_capacity):
            raise ValueError("Initial ready stock exceeds storage capacity")
        if self.cfg.patience_grace_minutes >= self.cfg.patience_min_minutes:
            raise ValueError("Patience grace must be shorter than minimum patience")
        self.action_space = spaces.Discrete(self.cfg.max_action_sets + 1)
        self.observation_space = spaces.Box(low=0.0, high=1.0,
                                             shape=(len(self.OBSERVATION_NAMES),),
                                             dtype=np.float32)
        self._has_reset = False

    def _generate_schedule(self):
        # Every potential arrival's attributes are pre-generated for fair comparisons:
        # identical (scenario, seed) => identical exogenous arrival/patience/dining events
        # even when competing agents accept different customers.
        base_day = self.scenario if self.scenario in ARRIVAL_RATES else "weekday"
        rates = ARRIVAL_RATES[base_day]
        self.arrival_schedule = {}
        for minute in range(self.cfg.final_admission_minute):
            hr = minute // 60
            rate = rates[hr]
            # Surprise multipliers affect actual arrivals, but are never exposed as flags.
            if self.scenario == "surge" and 120 <= minute < 240:
                rate *= 2.5  # Noon-to-2pm unexpected rush
            elif self.scenario == "drop" and 480 <= minute < 600:
                rate *= 0.25  # 6pm-to-8pm unexpected demand collapse
            arrivals = int(self.np_random.poisson(rate / 60.0))
            if arrivals:
                self.arrival_schedule[minute] = [(
                    int(self.np_random.integers(self.cfg.patience_min_minutes,
                                                self.cfg.patience_max_minutes + 1)),
                    int(self.np_random.integers(self.cfg.dining_min_minutes,
                                                self.cfg.dining_max_minutes + 1))
                ) for _ in range(arrivals)]

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        selected = (options or {}).get("scenario", self.requested_scenario)
        if selected == "random":
            selected = str(self.np_random.choice(SCENARIOS))
        if selected not in SCENARIOS:
            raise ValueError(f"Unknown scenario: {selected}")
        self.scenario = selected
        self.minute = -self.cfg.preopening_minutes
        self.step_count = 0
        self.ready = self.cfg.opening_ready_sets
        self.wip = []  # completion minutes, one entry per committed set
        self.waiting = deque()  # dicts with arrival minute, patience, dining length
        self.dining = []  # seat release minutes
        self.recent_arrivals = []  # realised arrivals only; future demand is hidden
        self.customer_events = []  # event ledger for the future Streamlit playback
        self.next_customer_id = 1
        self.records = []  # per-decision trace for prototype / debugging
        self.total_reward = 0.0
        self.total_arrivals = 0
        self.capacity_rejected = 0
        self.admitted = 0
        self.ready_shortage_arrivals = 0
        self.served = 0
        self.ingredient_abandoned = 0
        self.unfulfilled_at_close = 0
        self.waiting_customer_minutes = 0
        self.service_waits = []
        self.satisfaction_scores = []
        self.started_sets = 0
        self.opening_prepared_sets = 0
        self.finished_sets = 0
        self.wasted_sets = 0
        self.clipped_actions = 0
        self._generate_schedule()
        self._has_reset = True
        return self._get_obs(), {"scenario": self.scenario}

    def _get_obs(self):
        t = self.minute
        cfg = self.cfg
        # 09:30 maps to 0 and 22:00 maps to 1; opening at 10:00 is distinguishable.
        progress = min(1.0, max(0.0, (t + cfg.preopening_minutes) /
                                  (cfg.total_minutes + cfg.preopening_minutes)))
        due = sum(1 for end in self.wip if end <= t + cfg.decision_minutes)
        oldest = (t - self.waiting[0]["arrival"]) if self.waiting else 0
        arrivals_15 = sum(t - 15 < m < t for m in self.recent_arrivals)
        arrivals_60 = sum(t - 60 < m < t for m in self.recent_arrivals)
        values = [
            progress, (np.sin(2 * np.pi * progress) + 1) / 2,
            (np.cos(2 * np.pi * progress) + 1) / 2,
            self.ready / max(1, cfg.reserved_storage_capacity),
            len(self.wip) / max(1, cfg.simultaneous_prep_capacity),
            due / max(1, cfg.simultaneous_prep_capacity),
            len(self.waiting) / cfg.seat_capacity,
            oldest / cfg.patience_max_minutes,
            (len(self.waiting) + len(self.dining)) / cfg.seat_capacity,
            arrivals_15 / 20, arrivals_60 / 60,
            float(self.scenario == "weekend"),
            float(self.scenario == "holiday"),
        ]
        return np.clip(np.asarray(values, dtype=np.float32), 0.0, 1.0)

    def _max_legal_action(self):
        cfg = self.cfg
        if self.minute + cfg.preparation_minutes >= cfg.total_minutes:
            return 0
        free_prep = cfg.simultaneous_prep_capacity - len(self.wip)
        free_reserved_storage = cfg.reserved_storage_capacity - self.ready - len(self.wip)
        return max(0, min(cfg.max_action_sets, free_prep, free_reserved_storage))

    def action_masks(self):
        """True legal action flags for an OPTIONAL future MaskablePPO experiment.

        Core DQN/PPO/A2C training instead uses a common deterministic safety cap.
        """
        legal_max = self._max_legal_action()
        return np.array([a <= legal_max for a in range(self.cfg.max_action_sets + 1)],
                        dtype=bool)

    def _serve(self, guest, minute):
        if self.ready <= 0:
            raise AssertionError("Cannot serve without prepared stock")
        self.ready -= 1
        self.served += 1
        wait = minute - guest["arrival"]
        self.service_waits.append(wait)
        threshold = guest["patience"]
        grace = self.cfg.patience_grace_minutes
        sat = 100.0 if wait <= grace else 100.0 * max(0.0, 1.0 - (wait - grace) / (threshold - grace))
        self.satisfaction_scores.append(sat)
        self.dining.append((minute + guest["dining"], guest["customer_id"]))
        self.customer_events.append({"minute": minute, "customer_id": guest["customer_id"],
                                     "event": "served", "wait_minutes": wait,
                                     "satisfaction": round(sat, 3)})

    def _minute_tick(self, minute):
        # 1. Release diners and impatient customers BEFORE any new food is served.
        remaining_dining = []
        for release, customer_id in self.dining:
            if release <= minute:
                self.customer_events.append({"minute": minute, "customer_id": customer_id,
                                             "event": "finished_dining"})
            else:
                remaining_dining.append((release, customer_id))
        self.dining = remaining_dining
        while (self.waiting and
               minute - self.waiting[0]["arrival"] >= self.waiting[0]["patience"]):
            guest = self.waiting.popleft()
            self.ingredient_abandoned += 1
            self.satisfaction_scores.append(0.0)
            self.customer_events.append({"minute": minute,
                                         "customer_id": guest["customer_id"],
                                         "event": "ingredient_abandoned",
                                         "wait_minutes": minute-guest["arrival"],
                                         "satisfaction": 0.0})

        # 2. Finish WIP and serve the oldest eligible waiting guests.
        newly_completed = sum(end <= minute for end in self.wip)
        if newly_completed:
            self.wip = [end for end in self.wip if end > minute]
            self.ready += newly_completed
            self.finished_sets += newly_completed
        while self.ready and self.waiting:
            self._serve(self.waiting.popleft(), minute)

        # 3. Process potential arrivals from a PREGENERATED exogenous schedule.
        for patience, dining_duration in self.arrival_schedule.get(minute, []):
            self.total_arrivals += 1
            customer_id = self.next_customer_id
            self.next_customer_id += 1
            self.recent_arrivals.append(minute)
            if len(self.waiting) + len(self.dining) >= self.cfg.seat_capacity:
                self.capacity_rejected += 1
                self.customer_events.append({"minute": minute,
                                             "customer_id": customer_id,
                                             "event": "capacity_rejected"})
                continue
            self.admitted += 1
            guest = {"customer_id": customer_id, "arrival": minute,
                     "patience": patience, "dining": dining_duration}
            self.customer_events.append({"minute": minute,
                                         "customer_id": customer_id,
                                         "event": "admitted", "patience": patience})
            if self.ready:
                self._serve(guest, minute)
            else:
                self.ready_shortage_arrivals += 1
                self.waiting.append(guest)
                self.customer_events.append({"minute": minute,
                                             "customer_id": customer_id,
                                             "event": "waiting_for_ingredients"})

        # Each waiting guest at the end of this minute accrues one waiting minute.
        self.waiting_customer_minutes += len(self.waiting)

    def _summary(self):
        served_wait_avg = (float(np.mean(self.service_waits)) if self.service_waits else 0.0)
        served_wait_p95 = (float(np.percentile(self.service_waits, 95)) if self.service_waits else 0.0)
        return {
            "scenario": self.scenario,
            "total_arrivals": self.total_arrivals,
            "capacity_rejected": self.capacity_rejected,
            "admitted": self.admitted,
            "served": self.served,
            "ingredient_abandoned": self.ingredient_abandoned,
            "unfulfilled_at_close": self.unfulfilled_at_close,
            "ready_shortage_arrivals": self.ready_shortage_arrivals,
            "ready_shortage_rate": self.ready_shortage_arrivals / max(1, self.admitted),
            "service_rate": self.served / max(1, self.admitted),
            "arrival_coverage_rate": self.served / max(1, self.total_arrivals),
            "total_lost_sales": self.capacity_rejected + self.ingredient_abandoned + self.unfulfilled_at_close,
            "average_served_wait_minutes": served_wait_avg,
            "p95_served_wait_minutes": served_wait_p95,
            "total_waiting_customer_minutes": self.waiting_customer_minutes,
            "average_satisfaction": float(np.mean(self.satisfaction_scores)) if self.satisfaction_scores else 0.0,
            "opening_ready_sets": self.cfg.opening_ready_sets,
            "opening_prepared_sets": self.opening_prepared_sets,
            "started_sets": self.started_sets,
            "wasted_sets": self.wasted_sets,
            "waste_rate": self.wasted_sets / max(1, self.cfg.opening_ready_sets + self.started_sets),
            "action_capped_count": self.clipped_actions,
            "cumulative_reward": round(self.total_reward, 6),
            "reward_revision": "v1.5-immediate-preparation-commitment-candidate",
        }

    def step(self, action):
        if not self._has_reset or self.minute >= self.cfg.total_minutes:
            raise RuntimeError("Reset the environment before taking another step")
        requested = int(action)
        if not self.action_space.contains(requested):
            raise ValueError(f"Action {requested} is not in {self.action_space}")
        legal_limit = self._max_legal_action()
        executed = min(requested, legal_limit)
        if executed != requested:
            self.clipped_actions += 1
        if executed:
            self.wip.extend([self.minute + self.cfg.preparation_minutes] * executed)
            self.started_sets += executed

        old = (self.served, self.ingredient_abandoned,
               self.waiting_customer_minutes, self.unfulfilled_at_close,
               self.total_arrivals, self.capacity_rejected)
        start_min = self.minute
        if start_min < 0:
            self.opening_prepared_sets = executed
        # Opening batch has 30 minutes to finish; all other actions advance 15m.
        duration = self.cfg.preopening_minutes if start_min < 0 else self.cfg.decision_minutes
        for minute in range(start_min, start_min + duration):
            self._minute_tick(minute)
        self.minute += duration
        self.step_count += 1
        terminated = self.minute >= self.cfg.total_minutes
        truncated = False  # the planned end of a finite day is a TERMINATION

        if terminated:
            self.unfulfilled_at_close = len(self.waiting)
            for guest in self.waiting:
                self.satisfaction_scores.append(0.0)
                self.customer_events.append({"minute": self.minute,
                                             "customer_id": guest["customer_id"],
                                             "event": "unfulfilled_at_close",
                                             "satisfaction": 0.0})
            self.waiting.clear()
            self.wasted_sets = self.ready + len(self.wip)
            self.ready = 0
            self.wip.clear()

        d_served = self.served - old[0]
        d_abandoned = self.ingredient_abandoned - old[1]
        d_wait = self.waiting_customer_minutes - old[2]
        d_closing = self.unfulfilled_at_close - old[3]
        # v1.5: reward is charged for ACTUAL new preparation, not the request.
        # Served credit +6 is the combined +2 customer benefit and +4 reimbursement.
        # Waste is tracked as a physical KPI, but NOT charged again at closing.
        r_prep = -self.cfg.cost_per_started_set * executed
        r_served = self.cfg.reward_per_served * d_served
        r_wait = -self.cfg.cost_per_customer_wait_minute * d_wait
        r_abandon = -self.cfg.cost_per_ingredient_abandonment * d_abandoned
        r_close = -self.cfg.cost_per_unfulfilled_at_close * d_closing
        r_waste = 0.0  # legacy info key, retained to prevent downstream KeyError
        reward = r_prep + r_served + r_wait + r_abandon + r_close
        # Reporting-only breakdown of r_served; do NOT add either again.
        r_service_benefit = 2.0 * d_served
        r_used_set_credit = r_served - r_service_benefit
        self.total_reward += reward
        active_satisfaction = []
        for guest in self.waiting:
            waited = self.minute - guest["arrival"]
            grace = self.cfg.patience_grace_minutes
            score = 100.0 if waited <= grace else 100.0 * max(0.0, 1.0 - (waited - grace)/(guest["patience"] - grace))
            active_satisfaction.append(score)
        info = {"minute": self.minute, "decision_minute": start_min,
                "is_preopening_decision": start_min < 0,
                "requested_action": requested,
                "executed_action": executed, "legal_action_max": legal_limit,
                "interval_served": d_served, "interval_abandoned": d_abandoned,
                "interval_arrivals": self.total_arrivals-old[4],
                "interval_capacity_rejected": self.capacity_rejected-old[5],
                "interval_wait_customer_minutes": d_wait,
                "interval_unfulfilled_at_close": d_closing,
                "interval_started_sets": executed,
                "reward_preparation": r_prep,
                "reward_served": r_served, "reward_wait": r_wait,
                "reward_abandon": r_abandon, "reward_close": r_close,
                "reward_waste": r_waste,
                "reward_service_benefit": r_service_benefit,
                "reward_used_set_credit": r_used_set_credit,
                "reward_total": float(reward),
                "ready_sets": self.ready, "wip_sets": len(self.wip),
                "waiting_customers": len(self.waiting),
                "seat_occupancy": len(self.waiting) + len(self.dining),
                "capacity_rejected_total": self.capacity_rejected,
                "served_total": self.served, "abandoned_total": self.ingredient_abandoned,
                "total_arrivals": self.total_arrivals, "wasted_sets_total": self.wasted_sets,
                "cumulative_reward": round(self.total_reward, 6),
                "waiting_satisfaction_mean": (round(float(np.mean(active_satisfaction)), 3)
                                              if active_satisfaction else None),
                "ready_shortage_total": self.ready_shortage_arrivals}
        self.records.append({"step": self.step_count, "minute": self.minute,
                             "reward": reward, **info})
        if terminated:
            # Inventory balance is an essential test of the simulator.
            assert (self.cfg.opening_ready_sets + self.started_sets
                    == self.served + self.wasted_sets), "Inventory conservation failed"
            assert self.admitted == (self.served + self.ingredient_abandoned
                                     + self.unfulfilled_at_close), "Customer accounting failed"
            info["episode_summary"] = self._summary()
        return self._get_obs(), float(reward), terminated, truncated, info
