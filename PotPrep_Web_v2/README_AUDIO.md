# PotPrep Audio v2.1: closing trigger fix

The previous audio.js played `closing.mp3` only when `app.js` dispatched `potprep:closing`. If app.js wasn't patched, there was no closing sound.

This version retains the explicit event listener and adds an automatic fallback watching `#clockText`. When normal Play playback crosses 22:00, it plays `closing.mp3` once. Reset rearms it for the next day, and manual timeline seeking is ignored.

## Install

Replace **frontend/audio.js** in your deployed project with the file in this ZIP. Keep your existing index.html, audio.css and audio assets. The other files are included for completeness. Clear browser cache (Ctrl+Shift+R) after deploying.

For the strongest integration, also add this line to the natural closing branch of `frontend/app.js`:

```js
window.dispatchEvent(new Event('potprep:closing'));
```

Do **not** add this to a generic render function or an unconditional clock update. The fallback works without this line if the UI clock transitions from before 22:00 to 22:00 during playback.

Closing is an **SFX** (`closing.mp3`), not the looping BGM (`bgm.mp3`), so `♪ SFX on` must be enabled. Audio can also be blocked if the browser has not received a user interaction.

Note: `frontend/app.js` was not among the supplied files, so its exact closing branch could not be inspected. This patch targets the `#clockText`, `#playBtn`, `#resetBtn`, and `#timeSeek` elements present in the uploaded index.html.
