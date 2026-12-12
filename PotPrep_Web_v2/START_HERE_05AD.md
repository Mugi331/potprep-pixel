# PotPrep v1.5.2 — consolidated 05A–05D integration

Use this package instead of the earlier 05A ZIP. Full integration testing is the next stage (05E). Based on the latest supplied GitHub source and verified 05A integration. The complete folder replaces the old `PotPrep_Pixel_Web_v1` folder; do not merge old models or archived data into it. Keep the repository metadata and a backup/test branch.

## Run and deploy

Render root: `PotPrep_Pixel_Web_v1`; build `pip install -r requirements.txt`; start `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`. Environment: `REPLAY_ONLY=0`, `INFERENCE_BACKEND=lite`. Use Python compatible with the requirements. On Windows PowerShell, from the project folder:

```
python -m pip install -r requirements.txt pytest httpx
$env:REPLAY_ONLY='0'
$env:INFERENCE_BACKEND='lite'
python -m uvicorn backend.main:app --reload
```

Open http://127.0.0.1:8000. `/api/health` should report `fresh_inference_enabled: true`.

## Four tabs

- Simulation: default Ensemble + Late-stop, weekday, capacity 50, recorded development seed 3000. Advanced Settings offers pure, late-stop, late-stop plus surge support. Fresh rollouts accept development seeds or new random seeds, not held-out seeds. The dedicated PPO Clip and A2C Lower LR networks are aggregated by half-up mean; no retraining. The reward panel displays accrued rather than future interval reward.
- Day Analysis: shared clock/play/pause/reset/seek; running counts, kitchen state, action requests and overrides, outcomes and cumulative reward. Final waste, fulfilment and coverage are revealed only at closing. The benchmark compares one day against its own controller/mode/scenario's held-out mean (20 days). Recorded replays and fresh rollouts remain separate from research averages. Playback is of a precomputed trajectory, not online learning.
- Performance: four evaluation partitions, preferred/pure/all/assisted filters, five demand scenarios, trade-off scatter, target checks, three scorecard groups, selectable scenario metrics, 04I capacity comparison and customer-loss breakdown, paired confidence interval tables. Scenario-specific thresholds are exploratory, not the full project criterion. Stress data are a matched intervention on held-out schedules, not a new split. Seating capacity remains fixed at 50 in interactive simulations.
- Model Lab: 12 actual archived training runs, selected checkpoint marker, common reward/waste/fulfilment/abandonment/rejection charts plus DQN epsilon, validation checkpoint progression, actual configuration and tuning comparisons, ensemble candidate and constituent comparison, same-checkpoint generalisation across four partitions (pure by default; preferred or other modes available). Learning explanation at bottom. Training-reference schedules were reconstructed, not original logged customer-level tapes. No fabricated optimisation metrics or joint ensemble training.

Research API additions: `/api/research`, `/api/trial-history?algorithm=DQN&trial=control`. `tools/build_research_dashboard.py` regenerates compact JSON from packaged CSVs/configs. Original CSV evidence remains in `backend/data/research/`. Existing model files and simulator from 05A unchanged. Audio asset files unchanged; audio event handlers include new Day Analysis controls and natural closing event.

## Verification status

Current build: Python compilation, JS module syntax, static HTML ID checks, API tests including all 12 training histories and 65 replay reward reconciliations. 9 passed, 2 skipped (Gymnasium missing). Earlier 05A sampled trajectory parity used an isolated minimal Gymnasium shim (130 trajectories / 6,370 decisions); see START_HERE_05A.md for historical verification. No shim shipped. Browser runtime, layout, audio, actual Gymnasium fresh inference and Render deployment are not verified in this build. Playwright browser executable unavailable. No claim of completed 05E testing.

## 05E checklist

1. Check initial default Ensemble + Late-stop and run a recorded day to closing.
2. Switch to Day Analysis during play; verify clock, controls, seek/restart, counts, closing-only final metrics and benchmark. Compare counts with Simulation.
3. Enable fresh, choose random seed, verify results reset and change, then repeat same seed and configuration to reproduce. Verify Performance stays unchanged. Test failed request / rapid switching.
4. Try each model and all modes. Check A2C preferred surge support, ensemble constituent actions, late-stop after 21:00 and physical caps.
5. Check every partition, scenario, controller filter, metric group, stress selection and paired interval table. Compare values to research CSVs.
6. Check DQN/PPO/A2C training run selectors, checkpoint markers, tuning partition and generalisation modes; ensemble candidate comparisons; no invented data. Test screen widths and audio/closing cues.
7. Run `python -m pytest -q` with native requirements installed and verify fresh runtime tests no longer skip. Review console and network errors, then deploy to Render.

Known scientific limitations: simulated demand, single training seed, FIFO-head patience rule, no direct capacity rejection penalty. No policy or reward modifications beyond the frozen implementation. All prior research results preserved.

## Repository cleanup
This clean package supersedes the prior 05A-05D archive for installation. Replace only the existing `PotPrep_Pixel_Web_v1` project folder within your cloned repository, not the repository itself or its `.git` metadata. Do not upload a flattened selection of files through the browser. Nine obsolete root audio-patch files were removed; the active frontend audio scripts and six audio assets remain unchanged. `tools/install_audio.py` is retained for historical maintenance; no installer is needed. The current frozen models, research data, code and tests are unchanged. Older patch instructions are historical. A `.gitignore` excludes local caches and environments.
