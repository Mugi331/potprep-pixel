/* PotPrep audio v2: one sound per real user action; no Python dependencies. */
const AUDIO_DIR = '/static/assets/audio/';
const FILES = {
  bgm: 'bgm.mp3',
  select: 'select.mp3',
  play: 'play.mp3',
  pause: 'pause.mp3',
  replay: 'replay.mp3',
  closing: 'closing.mp3'
};

const backgroundMusic = new Audio(`${AUDIO_DIR}${FILES.bgm}`);
backgroundMusic.loop = true;
backgroundMusic.preload = 'none';
backgroundMusic.volume = 0.16;

const effects = {};
for (const key of ['select', 'play', 'pause', 'replay', 'closing']) {
  const sound = new Audio(`${AUDIO_DIR}${FILES[key]}`);
  sound.preload = 'none';
  sound.volume = key === 'closing' ? 0.50 : key === 'select' ? 0.34 : 0.42;
  effects[key] = sound;
}

let musicEnabled = false;
let sfxEnabled = true;

function playSound(key) {
  if (!sfxEnabled || !effects[key]) return;
  const sound = effects[key];
  sound.pause();
  sound.currentTime = 0;
  sound.play().catch(() => {
    // Browsers can reject playback before interaction; keep UI functional.
  });
}

function renderAudioButtons() {
  const bgm = document.getElementById('bgmToggle');
  const sfx = document.getElementById('sfxToggle');
  if (!bgm || !sfx) return;
  bgm.textContent = musicEnabled ? '♫ Music on' : '♫ Music off';
  bgm.setAttribute('aria-pressed', String(musicEnabled));
  sfx.textContent = sfxEnabled ? '♪ SFX on' : '♪ SFX off';
  sfx.setAttribute('aria-pressed', String(sfxEnabled));
}

function setupAudio() {
  const bgm = document.getElementById('bgmToggle');
  const sfx = document.getElementById('sfxToggle');
  if (!bgm || !sfx) {
    console.warn('PotPrep audio: buttons missing. Run tools/install_audio.py.');
    return;
  }
  renderAudioButtons();

  // Music is explicitly opt-in to respect browser autoplay rules.
  bgm.addEventListener('click', async () => {
    if (musicEnabled) {
      backgroundMusic.pause();
      musicEnabled = false;
    } else {
      try {
        await backgroundMusic.play();
        musicEnabled = true;
      } catch (error) {
        musicEnabled = false;
        console.warn('PotPrep music could not start:', error);
      }
    }
    renderAudioButtons();
  });

  sfx.addEventListener('click', () => {
    sfxEnabled = !sfxEnabled;
    renderAudioButtons();
  });

  // A real select/change sound, not every click within a dropdown.
  document.addEventListener('change', (event) => {
    if (event.target.matches('select')) playSound('select');
  });

  document.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button || button.disabled || button === bgm || button === sfx) return;

    if (['resetBtn','dayReset'].includes(button.id)) {
      playSound('replay');
    } else if (['playBtn','dayPlay'].includes(button.id)) {
      // app.js toggles the button's state in its click listener.
      // Read it BEFORE that listener updates the label by using capture phase
      // in the separate handler below instead.
    } else if (button.matches('.nav-button, .filter-pill')) {
      playSound('select');
    }
  });

  // On Play/Pause, capture the action from the pre-click state.
  // Event capture runs before app.js changes the button text/state.
  document.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button || !['playBtn','dayPlay'].includes(button.id) || button.disabled) return;
    const wasPlaying = button.textContent.includes('Pause');
    playSound(wasPlaying ? 'pause' : 'play');
  }, true);

  // Emitted by app.js when the simulation reaches 10 PM naturally.
  window.addEventListener('potprep:closing', () => playSound('closing'));
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', setupAudio, {once: true});
} else {
  setupAudio();
}
