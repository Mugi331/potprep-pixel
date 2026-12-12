/* PotPrep audio v2.1: closing sound with event hook + playback-clock fallback. */
const AUDIO_DIR = '/static/assets/audio/';
const FILES = {
  bgm: 'bgm.mp3', select: 'select.mp3', play: 'play.mp3',
  pause: 'pause.mp3', replay: 'replay.mp3', closing: 'closing.mp3'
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
let playing = false;
let closingPlayed = false;
let suppressClockClosing = false;
let lastClockMinute = null;

function parseClock(value) {
  const match = String(value || '').trim().match(/^(\d{1,2}):(\d{2})$/);
  if (!match) return null;
  const hour = Number(match[1]);
  const minute = Number(match[2]);
  return hour <= 23 && minute <= 59 ? hour * 60 + minute : null;
}
function playSound(key) {
  if (!sfxEnabled || !effects[key]) return;
  const sound = effects[key];
  sound.pause();
  sound.currentTime = 0;
  sound.play().catch((error) => console.warn(`PotPrep ${key} audio blocked or unavailable:`, error));
}
function triggerClosing() {
  if (closingPlayed) return;
  closingPlayed = true;
  playing = false;
  playSound('closing');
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
  const clock = document.getElementById('clockText');
  if (!bgm || !sfx) {
    console.warn('PotPrep audio: buttons missing. Run tools/install_audio.py.');
    return;
  }
  renderAudioButtons();
  lastClockMinute = parseClock(clock?.textContent);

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
  document.addEventListener('change', (event) => {
    if (event.target.matches('select')) playSound('select');
  });
  document.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button || button.disabled || button === bgm || button === sfx) return;
    if (button.id === 'resetBtn') {
      playing = false;
      closingPlayed = false;
      lastClockMinute = null;
      playSound('replay');
    } else if (button.matches('.nav-button, .filter-pill')) {
      playSound('select');
    }
  }, true);

  // Capture the Play/Pause state before app.js updates the button.
  document.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button || button.id !== 'playBtn' || button.disabled) return;
    const wasPlaying = button.textContent.includes('Pause');
    playing = !wasPlaying;
    if (playing && parseClock(clock?.textContent) < 22 * 60) {
      closingPlayed = false;
    }
    lastClockMinute = parseClock(clock?.textContent);
    playSound(wasPlaying ? 'pause' : 'play');
  }, true);

  // Do not interpret a user scrubbing to 22:00 as a real closing event.
  const seek = document.getElementById('timeSeek');
  let seekEpoch = 0;
  function markSeeking() {
    suppressClockClosing = true;
    const epoch = ++seekEpoch;
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (epoch === seekEpoch) suppressClockClosing = false;
    }));
  }
  seek?.addEventListener('input', markSeeking);
  seek?.addEventListener('change', markSeeking);

  // Preferred explicit signal from app.js. Deduplicated with fallback below.
  window.addEventListener('potprep:closing', triggerClosing);

  // Fallback for deployments where the app.js event hook was never installed.
  // Only trigger on a clock transition during actual Play, never on manual seek.
  if (clock) {
    const observer = new MutationObserver(() => {
      const now = parseClock(clock.textContent);
      const before = lastClockMinute;
      lastClockMinute = now;
      if (now === null || before === null) return;
      if (now < 22 * 60 && before >= 22 * 60) closingPlayed = false;
      if (playing && !suppressClockClosing && !closingPlayed &&
          before < 22 * 60 && now >= 22 * 60) triggerClosing();
    });
    observer.observe(clock, { subtree: true, childList: true, characterData: true });
  }
}
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', setupAudio, { once: true });
} else {
  setupAudio();
}
