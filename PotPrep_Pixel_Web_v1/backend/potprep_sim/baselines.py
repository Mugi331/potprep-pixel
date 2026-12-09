"""Rule-based policies run on precisely the same simulator as DRL policies."""
from .env import HotpotEnv


def fixed_schedule(obs, env: HotpotEnv) -> int:
    """No feedback from inventory/demand; fixed actions by hour."""
    if env.minute < 0:
        return 5  # predetermined opening batch, not free inventory
    hour = env.cfg.opening_hour + (env.minute // 60)
    return 5 if hour in (10, 11, 12, 13, 17, 18, 19, 20) else 2


def threshold(obs, env: HotpotEnv) -> int:
    """Replenish when ready+pipeline is below 8 complete sets."""
    return max(0, min(env.cfg.max_action_sets, 8 - (env.ready + len(env.wip))))


def demand_aware(obs, env: HotpotEnv) -> int:
    """Use realised arrivals in prior 60 minutes, NOT future arrivals."""
    observed = sum(minute > env.minute - 60 for minute in env.recent_arrivals)
    demand_per_15 = observed / 4.0
    target = min(env.cfg.reserved_storage_capacity,
                 max(5, round(2.2 * demand_per_15)))
    return max(0, min(env.cfg.max_action_sets, target - env.ready - len(env.wip)))


def closing_aware_threshold(obs, env: HotpotEnv) -> int:
    """Threshold baseline that reduces its stock target as closing approaches.

    Uses only public clock and current prepared/WIP inventory; no future
    arrivals or scenario labels. Same discrete actions and safety cap as RL.
    Targets are intentionally simple, un-tuned, and defined in 15-min slots.
    """
    minutes_left = env.cfg.total_minutes - env.minute
    if minutes_left > 90:
        target = 8
    elif minutes_left > 60:
        target = 6
    elif minutes_left > 30:
        target = 3
    else:
        target = 0

    inventory_position = env.ready + len(env.wip)
    return max(0, min(env.cfg.max_action_sets, target - inventory_position))


BASELINES = {"fixed_schedule": fixed_schedule,
             "threshold": threshold,
             "demand_aware": demand_aware,
             "closing_aware_threshold": closing_aware_threshold}
