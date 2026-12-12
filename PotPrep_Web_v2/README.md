**05A update:** Read START_HERE_05A.md first. Older model names, defaults and research-data descriptions below are historical.

# 🍲 PotPrep · Pixel Restaurant Prototype

**Prep smarter. Waste less.** A browser-animated mini-hotpot restaurant simulator built for a reinforcement-learning university assignment.

## Quick start (all visuals and archived results work immediately)

1. Install **Python 3.11+**.
2. From the repository root, run:
   ```bash
   python -m pip install -r requirements.txt
   uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
   ```
3. Open **http://127.0.0.1:8000**. Use the **Restaurant**, **Performance**, and **Training Lab** tabs.

No JavaScript build step, Node.js runtime, Google Drive connection, API key, or GPU is required for the default mode.

## Features

- **Restaurant dashboard:** browser-rendered 16:9 wooden pixel-restaurant, 50 labelled tables arranged in 10 columns × 5 seating pairs (= 10 logical visual rows), 50 customer positions, 6 supplied pixel-character skins, entrance and routes, animated waiting/dining, actual hotpot service, patience indicators, and clickable customer profiles.
- **Operation modes:** AI Only (pure DQN/PPO/A2C) vs AI + Late-Stop Rule (a *separate* operational safeguard after 9 PM when admissions are closed and no queue remains). This does **not** retrain the AI models.
- **Sources:** immediately replay a genuine precomputed v1.5 day (recorded seed **3000**), or enable optional fresh simulation with saved model checkpoints when resources allow.
- **Performance:** 100-day **development** scorecards, 5 demand scenarios, selected frozen models and 8:15 PM cutoff baseline. Targets: overall mean daily waste ≤10%; mean fulfilment ≥90% **for every demand scenario**. Neither target is an academic pass/fail requirement.
- **Training Lab:** original training-episode reward / waste / fulfilment curves; DQN epsilon; precise algorithm explanations. No fabricated policy-loss or per-update weight charts.

### Operational definitions

| UI name | Definition |
|---|---|
| Ready sets | Assembled ingredient sets available for immediate service |
| Assembling | Sets already started but still in progress (20-minute preparation) |
| Waiting | Admitted customers without their ingredient set |
| Dining | Admitted customers who have been served and haven't left |
| Served today | Cumulative customers served today |
| Sets started today | Cumulative *physical* preparation starts (including 09:30 opening batch), not requested actions |
| Waste | Assembled sets remaining at closing, counted at day's end; raw ingredients excluded |
| AI requested | Frozen model's action (0–8 additional sets) |
| Supervisor approved | Raw request or zero after the late-stop safeguard activates |
| Kitchen started | Approved quantity clipped by physical preparation/storage limits |

The simulation uses 10:00–22:00 operations, final admissions 21:00, a decision every 15 minutes, 20-minute preparation, 20–35-minute customer patience, and seating capacity 50. It represents a **synthetic simulator**, not real-world sensor telemetry.

## File structure

```text
frontend/
  index.html              Static layout and interaction controls
  styles.css              Cream/peach/wood theme and responsive layout
  app.js                  App state, playback, API, profiles, research tabs
  scene.js                Canvas 16:9 pixel scene, 50 seats, path animation
  charts.js               Small, dependency-free SVG data plots
  assets/                 Exact user-supplied character + furniture + logo artwork
backend/
  main.py                 FastAPI endpoints and static frontend hosting
  service.py              Safe archive API and inference switch
  inference.py            Lazy model inference; never imported in replay-only mode
  data/                   50 precomputed real replays, training and audit aggregates
  models/                 Frozen DQN / PPO / A2C SB3 model ZIPs
  potprep_sim/            Original unchanged PotPrep v1.5 simulator modules
requirements.txt          Lightweight default production setup
requirements-models.txt   Optional PyTorch + SB3 install for fresh inference
render.yaml               Render Free blueprint with REPLAY_ONLY=1
DEPLOY_RENDER.md          Beginner setup and troubleshooting
```

## API

- `GET /api/health`, `GET /api/config`
- `GET /api/replay?controller=PPO_late_stop&scenario=weekday`
- `GET /api/performance`, `GET /api/training?algorithm=DQN`
- `POST /api/simulate` JSON `{"algorithm":"PPO","scenario":"weekday","seed":3001,"mode":"late_stop"}` (optional)
- `GET /api/action-insight?algorithm=DQN&scenario=weekday&seed=3000&step=10&mode=pure` (optional)

All archived days use recorded **seed 3000**, while aggregate scorecards use **development seeds 3000–3019**. Held-out seeds 9000–9019 are intentionally not used in the public prototype.

## Optional real ML inference

Only for a machine with sufficient CPU RAM:

```bash
pip install -r requirements-models.txt
# Linux/macOS
REPLAY_ONLY=0 uvicorn backend.main:app --host 127.0.0.1 --port 8000
# Windows PowerShell: $env:REPLAY_ONLY="0" ; uvicorn backend.main:app --port 8000
```

Fresh inference loads a frozen SB3 checkpoint lazily, then runs the original Python simulator without retraining it. The `REPLAY_ONLY=1` default is recommended for **Render Free** due to PyTorch RAM overhead. Recorded replays always remain available.

## Tests

```bash
pip install pytest httpx
python -m pytest -q
```

The 50 archived datasets were rebuilt from the user's real PotPrep 04A audit using `tools/build_archives.py`. That script uses Python's standard library and the bundled archives, so no machine-learning packages are required to reproduce the archived JSON files.

## Implementation boundaries

- Customer patience/emotion emojis and canvas walking are **visual-only**. They do not alter the simulated rewards, service order, abandonment, or model observations.
- Archived seed-3000 days are **real precomputed simulation outcomes**, not hardcoded customer behaviour. Generation with optional saved checkpoints is separate.
- Each model's trained network is frozen. DQN's Q-network is **not** a tabular Q-table.
- The cutoff baseline is **rule-only**, not a fourth RL model.
- The provided `door.PNG` was not available as a separate uploaded asset; the entrance is currently drawn programmatically in pixel style and can be replaced later.

Art and UI references were supplied by the project team; keep attribution/rights appropriate before public reuse. See `DEPLOY_RENDER.md` for hosting steps and `CUSTOMIZE.md` for editable components. Preview screenshots are under `docs/previews/`.


**Current consolidated version:** see [START_HERE_05AD.md](START_HERE_05AD.md) for 05A–05D deployment and testing instructions.
