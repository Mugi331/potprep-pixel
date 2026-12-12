# 🍲 PotPrep: GitHub → Render Free, step by step

## A. Prepare the GitHub repository

1. Download and **extract** `PotPrep_Pixel_Web_GitHub_Ready.zip` on Windows (right-click → Extract All).
2. Open the extracted `PotPrep_Pixel_Web_v1` folder. Check that it contains `frontend`, `backend`, `requirements.txt`, `render.yaml` and `README.md`.
3. Go to **https://github.com/new**, create a repository e.g. `potprep-pixel` (public, or private if you configure Render's GitHub access).
4. In the repository select **Add file → Upload files** and drag the **contents** of the extracted project folder, not the ZIP. Preserve all subfolders. Click **Commit changes**.
5. Open the repo homepage and verify `requirements.txt` is at the root, not nested inside another folder. You should be able to browse `frontend/index.html` and `backend/main.py`.

Tip: For large folder uploads, GitHub Desktop (`File → Add local repository`) is often more reliable than dragging folders into the browser.

## B. Create the Render service

1. Go to **https://dashboard.render.com/** and sign up/log in with GitHub.
2. Choose **New → Web Service** (not **Static Site**: this app serves JSON through FastAPI).
3. Connect your GitHub account, choose `potprep-pixel`.
4. Configure:

| Setting | Value |
|---|---|
| Name | `potprep-pixel` (or any available name) |
| Language / Runtime | Python 3 |
| Branch | `main` |
| Root Directory | *(leave empty)* |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn backend.main:app --host 0.0.0.0 --port $PORT` |
| Instance | Free (when available) |
| Environment Variable | `REPLAY_ONLY=1` |

The repository also contains `render.yaml`, so you can alternatively use **New → Blueprint** and connect the repository to apply the same configuration automatically.

5. Click **Deploy Web Service**. Once the service becomes live, open the provided `https://...onrender.com/` address.
6. Verify the `Restaurant` dashboard loads, that pressing **Play day** advances time, and that changing to `Performance` and `Training Lab` displays actual results.

### Recommended tutor demo order

1. Open the site before the presentation in case the free service has spun down.
2. Default PPO + Late-Stop + Weekday + Recorded day: seek to 12:30 and click a character; show its ID, assigned table, patience bar and service status.
3. Seek to 21:15: compare **AI Only** versus **AI + Late-Stop Rule** using Advanced Settings. Observe `AI requested → Approved → Kitchen started`.
4. Open Performance: compare pure DQN/PPO/A2C, rule-assisted controllers and the 8:15 PM cutoff baseline against the 10% / 90% targets.
5. Open Training Lab: show the original DQN reward and epsilon curves, then PPO and A2C learning summaries.

## C. Common problems

**`ModuleNotFoundError: backend`**: Build/start commands are running in the wrong directory. Leave Render's Root Directory empty and keep `backend/` at the repository root.

**`No module named fastapi`**: Check the build logs and confirm `requirements.txt` was uploaded.

**Images missing**: Check folder case and filenames (`frontend/assets/characters/boy1_sprite.webp`). Asset URLs are `/static/assets/...`.

**The fresh simulation option is disabled**: This is expected in the default free configuration. Recorded days are real simulator outputs. Fresh DQN/PPO/A2C inference needs `requirements-models.txt`, `REPLAY_ONLY=0`, and enough RAM. Do not enable Torch packages blindly on a limited Free instance.

**The site is slow on its first open**: Render Free services may sleep after inactivity. Load the site before the presentation.

**Upload via GitHub fails**: Extract the ZIP first. Use GitHub Desktop or the Git CLI if the browser fails to upload folders.

**Another student opens the same demo**: The archived replay is stateless and safe to share. Each browser controls its own playback time.

## D. Run locally

```bash
python -m pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000
```

Then visit `http://127.0.0.1:8000`. Optional tests: `pip install pytest httpx && python -m pytest -q`.

## E. Keep academic results correct

- **All recorded replay screens use seed 3000.** Aggregate scorecards use 100 development days per controller. Do not present the aggregate as the current day.
- **Pure RL** and **rule-assisted RL** are distinct. The late-stop supervisor is an external rule, not a learned model constraint.
- **The reward coefficients are fixed** during training; only neural-network weights were updated.
- Keep v1.5 patience **20–35 minutes**, 15-minute decision interval, 20-minute preparation time and 50 seats.
- The frontend animation is not connected to real restaurant sensors.
- Don't use held-out test seeds for hyperparameter tuning.

**Official deployment reference:** https://render.com/docs/deploy-fastapi
