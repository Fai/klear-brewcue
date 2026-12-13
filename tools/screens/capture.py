"""Capture BrewCue's screens in the Ink web runtime, without the glasses.

Run from the repository root after `npm install`:

    pip install playwright        # once; uses an installed Chrome or `playwright install chromium`
    python3 tools/screens/capture.py [--out docs/screens] [--chrome /path/to/chrome]

It serves the repository locally, opens agent/ in @yodaos-pkg/ink at 480 x 352,
presses the same keys a temple tap or the up/down controls send, and saves one PNG per
state plus console.log. The web runtime has no camera, model or speech, so the sticker
flow goes through "No photo from the camera" → sample sticker.
"""
import argparse
import functools
import http.server
import json
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
AGENT = ROOT / 'agent'

# name: (page data passed as the spoken order, keys pressed in order, names for the shots)
FLOWS = {
    'sticker': (None, ['Enter', 'ArrowDown', 'Enter', 'Enter', 'ArrowUp', 'Enter', 'Enter', 'Enter', 'Enter']),
    'spoken': ({'drink': 'cappuccino', 'size': 'medium', 'milk': 'oat', 'extraShots': 1,
                'syrups': [{'flavor': 'hazelnut', 'pumps': 2}]}, ['Enter', 'Enter']),
    'long-name': ({'drink': 'caramel macchiato', 'size': 'large', 'temperature': 'iced',
                   'milk': 'almond', 'decaf': True}, ['Enter']),
    'not-on-menu': ({'drink': 'cappuccino', 'temperature': 'iced'}, []),
}


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=str(ROOT / 'docs' / 'screens'))
    parser.add_argument('--chrome', default=None, help='path to a Chrome/Chromium binary')
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    files = sorted(str(p.relative_to(AGENT)) for p in AGENT.rglob('*') if p.is_file() and not p.name.startswith('.'))
    (ROOT / 'tools' / 'screens' / 'files.json').write_text(json.dumps(files))

    server = serve()
    base = f'http://127.0.0.1:{server.server_address[1]}/tools/screens/index.html'
    logs = []
    with sync_playwright() as p:
        launch = {'headless': True, 'args': ['--no-proxy-server']}
        if args.chrome:
            launch['executable_path'] = args.chrome
        browser = p.chromium.launch(**launch)
        for name, (query, keys) in FLOWS.items():
            page = browser.new_page(viewport={'width': 480, 'height': 352})
            page.on('console', lambda m, n=name: logs.append(f'[{n}] {m.type}: {m.text}'))
            page.on('pageerror', lambda e, n=name: logs.append(f'[{n}] pageerror: {e}'))
            url = base + ('?query=' + json.dumps(query) if query else '')
            page.goto(url)
            page.wait_for_function('window.__ready === true', timeout=60000)
            time.sleep(2.0)
            canvas = page.locator('#c')
            canvas.screenshot(path=str(out / f'{name}-00.png'))
            for i, key in enumerate(keys, start=1):
                canvas.focus()
                page.keyboard.press(key)
                time.sleep(1.2)
                canvas.screenshot(path=str(out / f'{name}-{i:02d}-{key}.png'))
            page.close()
        browser.close()
    server.shutdown()
    (out / 'console.log').write_text('\n'.join(line for line in logs if '[BrewCue]' in line or 'error' in line.lower()))
    print(f'Saved screens to {out}')


if __name__ == '__main__':
    main()
