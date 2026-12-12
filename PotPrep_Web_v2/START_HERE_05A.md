# PotPrep 05A — frozen engine integration

Base: GitHub source archive commit 4dad4acf653f1da9279b44d193de5e3c35641ea8. Freeze: PotPrep_v1_5_04G. This is a staged complete replacement of the existing `PotPrep_Pixel_Web_v1` folder, not a patch to the older weights. Keep a backup/branch; do not merge the old data/models directories back into it. The old setup documents describe prior versions; this file supersedes their model IDs and defaults.

## Deploy
1. Unzip the download. Replace the repository's `PotPrep_Pixel_Web_v1` folder contents with this folder (including deletions of stale data and model files). Keep the repository's `.git` directory and settings. Commit the updated files on a test branch first.
2. Render root directory remains `PotPrep_Pixel_Web_v1`; build `pip install -r requirements.txt`; start `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`. Set `REPLAY_ONLY=0`, `INFERENCE_BACKEND=lite`. No PyTorch required on Render.
3. Locally, from this folder: `python -m pip install -r requirements.txt pytest httpx`, then `python -m pytest -q`. Start with `REPLAY_ONLY=0 INFERENCE_BACKEND=lite uvicorn backend.main:app --reload` (PowerShell: set `$env:REPLAY_ONLY='0'; $env:INFERENCE_BACKEND='lite'` first).
4. Open the app: default Ensemble + Late-stop, weekday, recorded development seed 3000. Select fresh and a random day to test inference. Select A2C to confirm automatic Late-stop & Surge Support. Test audio and scene assets, and switch tabs. `/api/health` should show fresh inference enabled.

## Frozen implementation
- Five original checkpoints and five portable NumPy networks; loader verifies NPZ hashes, SB3 optional loader verifies original ZIP hashes. `Ensemble` is PA_mean: PPO_clip and A2C_lower, equal mean with half-up rounding. Standalone PPO_entropy and A2C_control are not its constituents.
- All three operating modes use the same frozen rules as 04H. Exact research simulator source restored, including its dormant closing-unfulfilled term (zero in evaluated days). No reward redesign or retraining. FIFO-head patience behavior preserved.
- 65 recorded development replays, seed 3000, regenerated and checked against original 04F decision/episode traces. Fresh demo seeds 3000–3019 and 20000–999999999; held-out seeds remain unavailable for fresh inference.
- Performance API uses final held-out scorecards (13 configurations × 5 scenarios), preferred filter uses 5 frozen controllers. Training API uses selected tuning runs, not obsolete training histories. `/api/partitions` exposes all four frozen evaluation partitions. `backend/data/research/` contains data for upcoming chart work. No live-day results are added to research averages.
- Basic UI changes: Ensemble default and constituent actions, surge support option and notes, Advanced Settings, mini-hotpot labels, customer coverage/rejection/lost-sales columns, common abandonment chart, DQN-only epsilon, learning explanation at bottom. Original assets and audio files preserved. Existing playback is still precomputed; reward in decision detail still describes the whole interval.

## Verification and limitations
- 361/361 04J export file hashes verified. 130 day traces (all 13 configurations × 5 scenarios × one development and one held-out seed) matched original archived decisions, override reasons, available constituent actions, interval rewards and common numeric summary fields; 6,370 decision intervals. See `backend/data/research/integration_parity.json`.
- Environment lacks Gymnasium/SB3 and package install failed. Trajectory parity and generated replays used an isolated, minimal test-only Gymnasium shim (seeded NumPy default_rng, Discrete.contains, Box); NumPy 2.3.5. Shim is NOT shipped. Native tests 7 passed / 2 skipped; 9 passed with shim. SB3 parity was previously recorded by 04J; not rerun here. Real Gymnasium runtime, hosted deployment and browser/audio playback still require confirmation.
- Model Generalisation visuals, full optimization/stress dashboard and fourth Day Analysis tab are not implemented yet; their data is prepared. Next stages 05C/05D. No new real-world validation is implied.
