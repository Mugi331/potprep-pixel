**05A update:** Read START_HERE_05A.md first. Older model names, defaults and research-data descriptions below are historical.

# PotPrep v1.1: Fresh simulation on Render Free

This update enables genuinely new **v1.5 simulator days** using the frozen DQN,
PPO and A2C networks. No retraining, ONNX, model-weight modifications, or
remote ML inference service is required.

## How it stays lightweight

The original Stable-Baselines3 `.zip` checkpoints are **unchanged**.
Their policy network weights have been exported once into small `.npz` arrays.
During web inference, NumPy evaluates the same dense layers and deterministic
argmax decisions. The original `backend/potprep_sim/env.py` still generates
arrivals, preparation, patience, service and rewards.

- DQN uses two ReLU hidden layers followed by 9 Q-values.
- PPO and A2C use two Tanh policy layers followed by 9 action logits.
- Agent decision → optional Late-Stop Supervisor → kitchen capacity clipping.
- Results can be replayed using the same restaurant animation.
- Saved models remain available for verification/research, but are not imported
  by the deployed NumPy inference backend.

## Deploy updates to an existing GitHub + Render app

1. **Back up your GitHub repository.** Download the current source if you've
   changed the logo/CSS.
2. Use the `PotPrep_Fresh_Simulation_Patch.zip` files, copying/replacing each
   path inside your existing repository. **Do not overwrite your edited
   `frontend/index.html` or `frontend/styles.css`**. This patch does not contain
   either of those files.
3. Commit the changes to `main`. Ensure the new files
   `backend/lite_policy.py`, `backend/models/*_policy_lite.npz`, and
   `.python-version` appear in the GitHub repo.
4. Open your existing Render service. Under **Environment**, set:

   | Key | Value |
   | --- | --- |
   | `REPLAY_ONLY` | `0` |
   | `INFERENCE_BACKEND` | `lite` |
   | `PYTHON_VERSION` | `3.12.9` |

   Save and redeploy. The `render.yaml` values are also updated, but **a
   manually created Render service must be updated in the dashboard**.
5. In **Settings**, verify that Root Directory contains your project root,
   Build Command is `pip install -r requirements.txt`, and Start Command is
   `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`.
6. Choose **Manual Deploy → Deploy latest commit** if needed.
7. Visit `https://YOUR-APP.onrender.com/api/health`. Confirm
   `"fresh_inference_enabled": true`. If false, check the Render logs, the
   requirements installation and the environment variables.
8. Open PotPrep → **Advanced Settings** → **Simulation Source** →
   **Run new simulated day**. Pick an algorithm, scenario and operation mode.
   Choose **🎲 New random simulated day** from the seed selector to generate a
   previously unseen synthetic restaurant day.

### If Render deployment fails

- `No module named gymnasium`: install the updated `requirements.txt`.
- `fresh_inference_enabled:false`: inspect `REPLAY_ONLY`, NumPy/Gymnasium and
  `INFERENCE_BACKEND`; verify `.npz` policy files are present.
- `Out of memory`: revert `REPLAY_ONLY=1` to restore recorded playback.
  This implementation greatly reduces runtime dependencies, but successful
  operation within Render's free instance has not yet been measured.
- `requirements.txt` not found: correct the Render Root Directory or move the
  project files to the repo root.
- `ModuleNotFoundError: backend`: use the project root as the working directory.
- Blank dashboard after a redeploy: reload with Ctrl+Shift+R and inspect
  the browser Console / Network tab for stale frontend assets.

## Development and held-out seeds

- `3000–3019`: existing development seeds for controlled reproducibility.
- `20000–999999999`: fresh presentation/demo seeds.
- `9000–9019`: RESERVED for the project's final held-out test; the demo API
  deliberately rejects these seeds.
- Fresh demo runs **do not count as official test-set evaluation**.

## Optional local full SB3 inference

If you want to validate against the original Stable-Baselines3 library on a
capable laptop, install `requirements-models.txt`, set `INFERENCE_BACKEND=sb3`,
and set `REPLAY_ONLY=0`. The API switches to loading original `.zip` policies.
For Render Free, **use `lite`**.

## Testing

```bash
pip install -r requirements.txt
pip install pytest httpx
python -m pytest -q
uvicorn backend.main:app --reload
```

The suite includes replay integrity checks, new day smoke tests, and parity
checks against 30 archived model/scenario/mode trajectories.

## Verification performed during development

- Policy outputs compared with PyTorch on 1,000 generated observations per
  algorithm (3,000 total decisions), all argmax actions matched.
- Reproduced 30 archived days across 3 algorithms × 2 modes × 5 scenarios,
  including all 49 actions and summary metrics for seed 3000.
- Used a minimal local Gym-compatible test shim for the full simulator parity
  because Gymnasium package installation was unavailable in this environment.
  **The real Gymnasium package still needs a deployment smoke test.**
