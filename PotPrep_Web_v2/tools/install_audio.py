"""PotPrep audio v2 installer. Run in the GitHub repository root.

Copies audio.js, audio.css and six MP3s; updates existing HTML and JS in-place.
Does not replace/format index.html, styles.css or app.js.
Idempotent, including when audio v1 was previously installed.
"""
from pathlib import Path
import shutil

root = Path.cwd()
frontend = root / 'frontend'
html_path = frontend / 'index.html'
app_path = frontend / 'app.js'
if not html_path.exists() or not app_path.exists():
    raise SystemExit('Please run from your PotPrep repository root (frontend/index.html required).')

source_root = Path(__file__).resolve().parent.parent
for filename in ('audio.js', 'audio.css'):
    src = source_root / 'frontend' / filename
    dst = frontend / filename
    if src.resolve() != dst.resolve():
        shutil.copy2(src, dst)

asset_dir = frontend / 'assets' / 'audio'
asset_dir.mkdir(parents=True, exist_ok=True)
for filename in ('bgm.mp3', 'select.mp3', 'play.mp3', 'pause.mp3', 'replay.mp3', 'closing.mp3'):
    src = source_root / 'frontend' / 'assets' / 'audio' / filename
    dst = asset_dir / filename
    if src.resolve() != dst.resolve():
        shutil.copy2(src, dst)

html = html_path.read_text(encoding='utf-8')
if 'href="/static/audio.css"' not in html:
    if '</head>' not in html:
        raise SystemExit('index.html is missing </head>')
    html = html.replace('</head>', '  <link rel="stylesheet" href="/static/audio.css" />\n</head>', 1)
if 'id="bgmToggle"' not in html or 'id="sfxToggle"' not in html:
    anchor = '<div class="topbar-right">'
    if anchor not in html:
        raise SystemExit('index.html missing <div class="topbar-right">')
    controls = (
        '<div class="topbar-right">\n'
        '        <div class="audio-controls" aria-label="Audio settings">\n'
        '          <button type="button" id="bgmToggle" class="audio-toggle" aria-pressed="false">♫ Music off</button>\n'
        '          <button type="button" id="sfxToggle" class="audio-toggle" aria-pressed="true">♪ SFX on</button>\n'
        '        </div>\n'
    )
    html = html.replace(anchor, controls, 1)
if 'src="/static/audio.js"' not in html:
    if '</body>' not in html:
        raise SystemExit('index.html missing </body>')
    html = html.replace('</body>', '  <script type="module" src="/static/audio.js"></script>\n</body>', 1)
html_path.write_text(html, encoding='utf-8')

app = app_path.read_text(encoding='utf-8')
marker = "toast('Closing time! End-of-day waste and fulfilment are now available.');"
closing_emit = "window.dispatchEvent(new Event('potprep:closing'));"
if closing_emit not in app:
    if marker not in app:
        raise SystemExit('Closing toast marker missing from app.js. No changes applied to app.js.')
    app = app.replace(marker, closing_emit + marker, 1)
    app_path.write_text(app, encoding='utf-8')

print('PotPrep audio v2 installed successfully.')
print('Included 6 MP3s and distinct Play, Pause, Replay, Select, Closing hooks.')
print('Existing logo and styles.css preserved. Ready to commit to GitHub.')
