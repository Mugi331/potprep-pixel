# PotPrep Audio v2: Six distinct tracks

Provided assets:
- `bgm.mp3` - Cozy music (loops while Music is on, independently of playback).
- `select.mp3` - Dropdown changes and nav/performance tab selections.
- `play.mp3` - Click Play when the simulation is stopped/paused.
- `pause.mp3` - Click Pause while the simulation is playing.
- `replay.mp3` - Click Restart (↺), resets the simulated day to 09:30.
- `closing.mp3` - Natural playback reaches 22:00, once per completion.

The BGM starts OFF; SFX starts ON. Audio files are served from `frontend/assets/audio/`. No backend, ONNX or Python dependencies are needed for audio playback.

## Install (preserves existing branding)

1. Extract this ZIP anywhere on your computer.
2. Copy `frontend/audio.js`, `frontend/audio.css`, all six `frontend/assets/audio/*.mp3`, and `tools/install_audio.py` into the equivalent directories of your current PotPrep project. If necessary, create `tools/`.
3. From the PotPrep repository root run `python tools/install_audio.py` (Windows: `py tools/install_audio.py`).
4. Commit the resulting `frontend/index.html`, `frontend/app.js`, `frontend/audio.js`, `frontend/audio.css`, six MP3s, and `tools/install_audio.py` to GitHub.
5. Wait for Render auto-deploy; hard-refresh browser (Ctrl+Shift+R).

The installer is safe to run again. It does not overwrite your customized `frontend/styles.css` or replace the header/logo markup in `frontend/index.html`.

## If you edit only through github.com, without running Python

After uploading the files, edit `frontend/index.html`:
- In `<head>`, before `</head>` add `<link rel="stylesheet" href="/static/audio.css" />`.
- Immediately after `<div class="topbar-right">`, add:
  `<div class="audio-controls"><button type="button" id="bgmToggle" class="audio-toggle">♫ Music off</button><button type="button" id="sfxToggle" class="audio-toggle">♪ SFX on</button></div>`
- Before `</body>`, add `<script type="module" src="/static/audio.js"></script>`.

In `frontend/app.js`, locate the closing-time `toast('Closing time! End-of-day waste and fulfilment are now available.');`. Immediately **before** it insert:
`window.dispatchEvent(new Event('potprep:closing'));`

**Do not** add a `control.mp3` reference; v2 uses separate `play.mp3`, `pause.mp3`, and `replay.mp3`.

## Trigger notes

- The Play/Pause button is a single toggling button in the existing PotPrep UI. The audio listener checks its state before the click changes it.
- Restart plays its own sound only, even though internally it calls `pause()`.
- Dragging the timeline to 22:00 does not play the closing sound.
- Disabling SFX mutes all five effects, not the music; disabling music does not mute SFX.
- Browser user-gesture/autoplay protection means music only starts when the user explicitly toggles it on.
- Music assets are user-supplied. Keep licence/credit records if their sources require them.
