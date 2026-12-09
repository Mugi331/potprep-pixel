POTPREP v1.1 – FRESH SIMULATION PATCH
=======================================

Apply these files to the root of your existing PotPrep GitHub repository,
preserving the subfolder structure. Replace files with the same paths.

YOUR CUSTOM LOGO / CSS ARE PROTECTED:
This ZIP intentionally does NOT contain frontend/index.html or
frontend/styles.css, so your latest header/logo edits are untouched.

Render Dashboard → Environment variables:
  REPLAY_ONLY=0
  INFERENCE_BACKEND=lite
  PYTHON_VERSION=3.12.9

Render build: pip install -r requirements.txt
Render start: uvicorn backend.main:app --host 0.0.0.0 --port $PORT

Visit /api/health for fresh_inference_enabled:true.
Advanced Settings → Simulation source → Run new simulated day.
Choose 'New random simulated day' under seed to generate a genuinely new day.

Full details: FRESH_SIMULATION_SETUP.md

Do NOT upload the ZIP itself to GitHub; upload the extracted files.
