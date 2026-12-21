"""Record a captioned demo video of BrewCue running in Rokid's Ink web runtime.

Run from the repository root after `npm install` (needs Playwright with Chrome, Pillow and ffmpeg):

    python3 tools/video/demo.py                    # -> build/demo/brewcue-web-runtime-demo.mp4
    python3 tools/video/demo.py --chrome /path/to/chrome

It opens agent/ in @yodaos-pkg/ink at the glasses' 480 x 352 page size (rendered at 2x),
presses the keys a temple tap, nod or the Up/Down controls send, and screenshots the page
continuously while it holds each screen. The frames keep their real timing; captions and a
label saying it was NOT filmed on the glasses are added around the display.

The web runtime has no camera, vision model or speech. The spoken-order part needs none of
them; the sticker part shows the real "No photo" screen and then BrewCue's labeled sample.
Change END_CARD when the results on the glasses change.
"""
import argparse
import functools
import hashlib
import http.server
import json
import shutil
import subprocess
import textwrap
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
AGENT = ROOT / 'agent'
OUT_DIR = ROOT / 'build' / 'demo'
VIDEO = OUT_DIR / 'brewcue-web-runtime-demo.mp4'

W, H = 1920, 1080
BG = (10, 13, 10)
DISPLAY_XY = (480, 110)          # the 960 x 704 display, centered
BOLD = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
REGULAR = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
LABEL = "Screen recording from Rokid's Ink web runtime · not filmed on the glasses"

# Each part: page data (the spoken order, or None), then (seconds to hold, key pressed after
# the hold, caption line 1, caption line 2). The caption describes the screen being held.
PARTS = [
    ('1/3  Spoken order', {'drink': 'latte', 'size': 'large', 'temperature': 'iced', 'milk': 'oat', 'extraShots': 1}, [
        (7.0, 'Enter', 'Barista: "Hi Rokid, open BrewCue, large iced latte, oat milk, plus one shot"',
         'A spoken order skips the camera. BrewCue confirms it on the display and reads it aloud.'),
        (5.0, 'Enter', 'Tap the temple or nod to start',
         'One step at a time, read aloud, so both hands stay on the cup and the pitcher.'),
        (4.5, 'ArrowUp', 'Tap or nod: next step',
         "Quantities come from the shop's recipe table, so every barista makes it the same way."),
        (3.5, 'Enter', 'Up: back one step', 'A head shake repeats the step aloud.'),
        (2.5, 'Enter', 'Tap or nod: forward again', ''),
        (3.5, 'Enter', 'Last step', ''),
        (5.0, None, 'Done: the drink and the time it took', 'Tap for the next order.'),
    ]),
    ('2/3  Sticker route (sample)', None, [
        (4.5, 'Enter', 'Sticker route: look at the order sticker on the cup and tap',
         "On the glasses, the camera takes a photo and Rokid's vision model reads the sticker."),
        (5.0, 'ArrowDown', 'This web runtime has no camera, so the photo fails here',
         'BrewCue then offers its built-in sample sticker (Down).'),
        (5.5, 'Enter', 'Sample sticker T1: large iced latte, oat milk, +1 shot, 2 vanilla',
         'The screen says it was not read from a cup.'),
        (3.0, 'Enter', 'Tap or nod through the steps',
         'The model only reads the sticker. The steps always come from the recipe table.'),
        (3.0, 'Enter', 'Tap or nod through the steps', ''),
        (3.0, 'Enter', 'Tap or nod through the steps', ''),
        (3.0, 'Enter', 'Tap or nod through the steps', ''),
        (3.5, None, 'Done', ''),
    ]),
    ('3/3  Order the shop cannot make', {'drink': 'cappuccino', 'temperature': 'iced'}, [
        (5.5, None, 'Spoken order: "iced cappuccino"', 'BrewCue rejects it with a reason instead of guessing.'),
    ]),
]

TITLE_CARD = ('BrewCue', 'A hands-free recipe coach for baristas on Rokid Glasses',
              [LABEL, 'Ink web runtime @yodaos-pkg/ink 0.21.1, 480 x 352 page size, captions added'], 4.5)
END_CARD = ('Tested on Rokid Glasses (AIUI runtime 0.20.1)', None, [
    'Install over USB with Developer Mode: works',
    'Opening BrewCue by voice: works',
    'Spoken order "large iced latte, oat milk, plus one shot": works',
    'Camera reading a printed sticker: retest pending',
    '',
    'Source, test stickers and test steps: github.com/Fai/klear-brewcue',
], 8.0)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default(size)


def record(chrome):
    frames_dir = OUT_DIR / 'frames'
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True)
    files = sorted(str(p.relative_to(AGENT)) for p in AGENT.rglob('*') if p.is_file() and not p.name.startswith('.'))
    (ROOT / 'tools' / 'screens' / 'files.json').write_text(json.dumps(files))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(QuietHandler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_address[1]}/tools/screens/index.html?scale=2'
    timeline = []
    with sync_playwright() as p:
        launch = {'headless': True, 'args': ['--no-proxy-server']}
        if chrome:
            launch['executable_path'] = chrome
        browser = p.chromium.launch(**launch)
        for part_index, (part, query, actions) in enumerate(PARTS):
            page = browser.new_page(viewport={'width': 480, 'height': 352}, device_scale_factor=2)
            page.goto(base + ('&query=' + json.dumps(query) if query else ''))
            page.wait_for_function('window.__ready === true', timeout=60000)
            time.sleep(2.0)  # first paint and fonts
            canvas = page.locator('#c')
            start = time.monotonic()
            frames, captions = [], []
            n = 0
            for hold, key, line1, line2 in actions:
                t0 = time.monotonic() - start
                while time.monotonic() - start < t0 + hold:
                    path = frames_dir / f'p{part_index}-{n:05d}.png'
                    t = time.monotonic() - start
                    canvas.screenshot(path=str(path))
                    frames.append((t, str(path)))
                    n += 1
                captions.append((t0, t0 + hold, line1, line2))
                if key:
                    canvas.focus()
                    page.keyboard.press(key)
            timeline.append({'part': part, 'end': time.monotonic() - start, 'frames': frames, 'captions': captions})
            page.close()
        browser.close()
    server.shutdown()
    (OUT_DIR / 'timeline.json').write_text(json.dumps(timeline, indent=1))
    return timeline


def draw_centered(draw, y, text, fnt, fill):
    draw.text((W // 2, y), text, font=fnt, fill=fill, anchor='mm')


def card(title, subtitle, lines):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    y = 380 if subtitle else 300
    draw_centered(d, y, title, font(BOLD, 96 if subtitle else 60), (90, 255, 110))
    if subtitle:
        draw_centered(d, y + 100, subtitle, font(REGULAR, 44), (230, 236, 230))
        y += 230
    else:
        y += 110
    for line in lines:
        draw_centered(d, y, line, font(REGULAR, 36), (190, 200, 190))
        y += 58
    return img


def compose(display_png, part, line1, line2):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((48, 52), LABEL, font=font(REGULAR, 28), fill=(170, 180, 170), anchor='lm')
    d.text((W - 48, 52), part, font=font(BOLD, 28), fill=(90, 255, 110), anchor='rm')
    x, y = DISPLAY_XY
    d.rounded_rectangle((x - 14, y - 14, x + 960 + 13, y + 704 + 13), radius=18, outline=(52, 72, 52), width=3)
    img.paste(Image.open(display_png).convert('RGB').resize((960, 704)), (x, y))
    y = 880
    for text in textwrap.wrap(line1, 80):
        draw_centered(d, y, text, font(BOLD, 42), (245, 248, 245))
        y += 54
    for text in textwrap.wrap(line2, 96):
        draw_centered(d, y + 6, text, font(REGULAR, 34), (185, 195, 185))
        y += 46
    return img


def build(timeline):
    stills = OUT_DIR / 'stills'
    shutil.rmtree(stills, ignore_errors=True)
    stills.mkdir(parents=True)
    segments = []  # (png, seconds)

    def add_card(name, spec):
        path = stills / f'{name}.png'
        card(*spec[:3]).save(path)
        segments.append((path, spec[3]))

    add_card('title', TITLE_CARD)
    cache = {}
    chapters = []
    clock = TITLE_CARD[3]
    for part in timeline:
        chapters.append((clock, part['part']))
        frames = part['frames']
        for i, (t, path) in enumerate(frames):
            end = frames[i + 1][0] if i + 1 < len(frames) else part['end']
            caption = next(((a, b) for s, e, a, b in part['captions'] if s <= t < e), ('', ''))
            digest = hashlib.md5(Path(path).read_bytes()).hexdigest()
            key = (part['part'], digest, caption)
            if segments and segments[-1][0] == cache.get(key):
                segments[-1] = (segments[-1][0], segments[-1][1] + (end - t))  # same picture: extend
            else:
                if key not in cache:
                    out = stills / f'{len(cache):04d}.png'
                    compose(path, part['part'], *caption).save(out)
                    cache[key] = out
                segments.append((cache[key], end - t))
            clock += end - t
    chapters.append((clock, 'End card'))
    add_card('end', END_CARD)

    concat = OUT_DIR / 'concat.txt'
    lines = []
    for path, seconds in segments:
        lines += [f"file '{path}'", f'duration {seconds:.3f}']
    lines.append(f"file '{segments[-1][0]}'")  # the concat demuxer needs the last file twice
    concat.write_text('\n'.join(lines) + '\n')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat),
                    '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                    '-tune', 'stillimage', '-movflags', '+faststart', str(VIDEO)], check=True)
    total = sum(s for _, s in segments)
    (OUT_DIR / 'chapters.txt').write_text(
        '\n'.join(f'{int(t // 60)}:{int(t % 60):02d} {name}' for t, name in chapters) + '\n')
    print(f'Wrote {VIDEO} ({total:.1f} s)')
    print((OUT_DIR / 'chapters.txt').read_text())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--chrome', default=None, help='path to a Chrome/Chromium binary')
    parser.add_argument('--build-only', action='store_true', help='reuse build/demo/timeline.json')
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.build_only:
        timeline = json.loads((OUT_DIR / 'timeline.json').read_text())
        for part in timeline:  # JSON turns tuples into lists
            part['captions'] = [tuple(c) for c in part['captions']]
    else:
        timeline = record(args.chrome)
    build(timeline)


if __name__ == '__main__':
    main()
