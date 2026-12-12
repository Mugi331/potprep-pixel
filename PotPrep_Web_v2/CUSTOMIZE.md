# PotPrep · Editing guide (no external AI required)

| What you want to edit | Open this file | Look for |
|---|---|---|
| Change cream / paprika colours | `frontend/styles.css` | `:root{--cream:...}` |
| Rearrange the 5 dashboard KPI cards | `frontend/index.html` | `<div class="metric-grid">` |
| Edit buttons or dropdown labels | `frontend/index.html` | `modelSelect`, `scenarioSelect` |
| Change 50 table positions, entrance or wooden floor | `frontend/scene.js` | `seatPosition()`, `draw()`, `_route()` |
| Change customer profile fields | `frontend/index.html`, `frontend/app.js` | `customerProfile`, `updateProfile()` |
| Change emojis / patience bar appearance | `frontend/scene.js` | `_drawPerson()` |
| Change UI simulation playback speed | `frontend/index.html` | `speedSelect` |
| Change graph styling | `frontend/charts.js` | `lineChart()` |
| Change which model starts by default | `frontend/app.js` | `algorithm:'PPO'` |
| Change safeguard text | `frontend/app.js` | `Late-stop safeguard` |
| Change actual business rule (future experiment only) | `backend/inference.py` | `mode=='late_stop'` |
| Connect real sensors later | Build a separate sensor adapter | **Not included** in current academic simulator |

## Adding `door.PNG` later

1. Save it under `frontend/assets/props/door.png` (lowercase filename recommended).
2. In `frontend/scene.js`, load `door:'props/door.png'` into `urls` and replace the fallback door drawing in `draw()` with `c.drawImage(this.images.door,...)`.
3. Keep the door at the bottom centre so customer routes still begin at x≈638, y≈655.

## Adding a seventh customer avatar

1. Add both `skinname_sprite.webp` (transparent) and `skinname_profile.png` in `frontend/assets/characters/`.
2. Add `skinname` to `SKINS` in `frontend/scene.js`.
3. The canvas renderer chooses skins deterministically per customer ID and seed; no customer attributes or patience values are invented.

## Architecture notes

- An uploaded model **`.zip`** is a frozen Stable-Baselines3 checkpoint. Leave it unchanged when editing frontend styles.
- The browser drives **animations only**. It never generates new restaurant demand or alters reward accounting.
- The graphical seating layout assigns visual table IDs. The underlying simulator models aggregate **seat capacity**, not real-world table allocation.
- Archived day playback is already real data. This build does **not** implement ONNX; that can be investigated separately after the web prototype is stable.
- Do not replace archived evaluation numbers with hand-edited constants to make a model look better.
