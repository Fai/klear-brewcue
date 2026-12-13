"""Print a sheet of cup order stickers for camera tests and the demo video.

    python3 tools/stickers/make_stickers.py      # writes docs/test-stickers.pdf and test/fixtures/test-stickers.json

Ten stickers on one A4 page, 85 x 50 mm each. Print at 100% (no "fit to page").
T1 matches the sample sticker used in the simulator, so the demo video can use it.
The expected reading of each sticker is in STICKERS and in docs/device-test.md.
"""
import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs' / 'test-stickers.pdf'
FIXTURE = ROOT / 'test' / 'fixtures' / 'test-stickers.json'

# id, printed lines (first line is the drink), name, time, expected order (None = should be rejected)
STICKERS = [
    ('T1', ['LG ICED LATTE', 'OAT MILK', '+1 SHOT', '2 VANILLA'], 'ALEX', '09:12',
     {'drink': 'latte', 'size': 'large', 'temperature': 'iced', 'milk': 'oat', 'extraShots': 1, 'syrups': [['vanilla', 2]]}),
    ('T2', ['MED CAPPUCCINO', 'OAT MILK', 'EXTRA SHOT', '2 HAZELNUT'], 'SAM', '09:14',
     {'drink': 'cappuccino', 'size': 'medium', 'temperature': 'hot', 'milk': 'oat', 'extraShots': 1, 'syrups': [['hazelnut', 2]]}),
    ('T3', ['SM FLAT WHITE', 'DECAF'], 'JO', '09:15',
     {'drink': 'flat-white', 'size': 'small', 'temperature': 'hot', 'decaf': True}),
    ('T4', ['LG ICED CARAMEL MACCHIATO', 'ALMOND MILK', 'DECAF'], 'RIN', '09:17',
     {'drink': 'caramel-macchiato', 'size': 'large', 'temperature': 'iced', 'milk': 'almond', 'decaf': True}),
    ('T5', ['MED MOCHA', 'WHOLE MILK'], 'KAI', '09:18',
     {'drink': 'mocha', 'size': 'medium', 'temperature': 'hot', 'milk': 'whole'}),
    ('T6', ['LG ICED AMERICANO', '2 CLASSIC'], 'MAY', '09:20',
     {'drink': 'americano', 'size': 'large', 'temperature': 'iced', 'syrups': [['classic', 2]]}),
    ('T7', ['Medium iced matcha latte', 'oat milk'], 'Ben', '09:21',
     {'drink': 'matcha-latte', 'size': 'medium', 'temperature': 'iced', 'milk': 'oat'}),
    ('T8', ['Small chai latte', 'soy milk'], 'Lee', '09:23',
     {'drink': 'chai-latte', 'size': 'small', 'temperature': 'hot', 'milk': 'soy'}),
    ('T9', ['LG COLD BREW', 'SPLASH OAT'], 'NOA', '09:24',
     {'drink': 'cold-brew', 'size': 'large', 'temperature': 'iced', 'milk': 'oat'}),
    ('T10', ['MED ESPRESSO TONIC'], 'TIM', '09:26', None),
]

W, H = 85 * mm, 50 * mm
MARGIN_X, MARGIN_Y, GAP = 15 * mm, 14 * mm, 6 * mm


def draw_sticker(c, x, y, sid, lines, name, time):
    c.setDash(2, 2)
    c.setLineWidth(0.4)
    c.roundRect(x, y, W, H, 3 * mm)
    c.setDash()
    left = x + 5 * mm
    top = y + H - 8 * mm
    c.setFont('Helvetica', 8)
    c.drawString(left, top, f'#{sid}')
    c.drawRightString(x + W - 5 * mm, top, time)
    c.setFont('Courier-Bold', 15 if len(lines[0]) <= 18 else 12)
    c.drawString(left, top - 9 * mm, lines[0])
    c.setFont('Courier-Bold', 12)
    for i, line in enumerate(lines[1:]):
        c.drawString(left, top - 15 * mm - i * 5.5 * mm, line)
    c.setFont('Helvetica', 8)
    c.drawString(left, y + 5 * mm, f'Name: {name}')


def main():
    c = canvas.Canvas(str(OUT), pagesize=A4)
    c.setTitle('BrewCue test stickers')
    page_w, page_h = A4
    c.setFont('Helvetica', 8)
    c.drawString(MARGIN_X, page_h - 8 * mm, 'BrewCue test stickers. Print at 100%, cut along the dashed lines, stick on cups.')
    for i, (sid, lines, name, time, _) in enumerate(STICKERS):
        col, row = i % 2, i // 2
        x = MARGIN_X + col * (W + GAP)
        y = page_h - MARGIN_Y - (row + 1) * H - row * GAP
        draw_sticker(c, x, y, sid, lines, name, time)
    c.showPage()
    c.save()
    fixtures = []
    for sid, lines, _, _, expected in STICKERS:
        if expected and 'syrups' in expected:
            expected = {**expected, 'syrups': [{'flavor': f, 'pumps': n} for f, n in expected['syrups']]}
        fixtures.append({'id': sid, 'printed': lines, 'expected': expected})
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps(fixtures, indent=2) + '\n')
    print(f'Wrote {OUT} and {FIXTURE}')


if __name__ == '__main__':
    main()
