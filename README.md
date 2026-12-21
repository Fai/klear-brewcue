# BrewCue

A hands-free recipe coach for baristas on Rokid Glasses, built as an AIUI agent for the Rokid Glasses Hackathon (CES 2027). The barista looks at the order sticker on the cup, BrewCue reads it with the camera and the built-in vision model, and the display walks through the drink one step at a time. Temple taps and nods move forward, and each step is read aloud.

| Confirm | Step | Done |
|---|---|---|
| ![Confirm screen](docs/screens/spoken-00.png) | ![Step screen](docs/screens/spoken-02-Enter.png) | ![Done screen](docs/screens/sticker-09-Enter.png) |

Screens captured from the Ink web runtime at the glasses' 480 × 352 page size (`npm run screens`).

## Layout

```text
klear-brewcue/
├── agent/                   ← AIUI project: import THIS folder into AIUI Studio
│   ├── AGENTS.md            agent identity and how spoken orders reach the page
│   ├── app.json             one page, CAMERA permission
│   ├── app.js
│   ├── lib/recipes.js       recipe table and step builder (edit quantities here)
│   ├── lib/order.js         model prompt, order validation, photo → Data URL
│   └── pages/index/index.ink   states, input, layout
├── test/brewcue.test.mjs    Node tests for the recipe and order logic
├── tools/screens/           screenshot every state in the Ink web runtime
├── tools/video/             captioned demo video from the Ink web runtime
├── tools/stickers/          generates the test stickers and their expected readings
├── docs/                    device test plan, recording guide, test stickers, captured screens
└── package.json
```

Tests and tooling stay outside `agent/` so Studio imports only the agent.

## Work without the glasses

```bash
npm install          # AIX CLI 0.13.0 and the Ink web runtime 0.21.1, pinned
npm test             # recipe and order logic
npm run check        # official static checks: app.json, pages, JS syntax, permissions, page schema
npm run preview      # local preview server at 480 × 352 with Enter / Up / Down / Back buttons
npm run screens      # PNG of every state into docs/screens (needs `pip install playwright` and Chrome)
npm run video        # captioned demo video into build/demo (Playwright, Pillow, ffmpeg)
python3 tools/stickers/make_stickers.py   # test stickers as PDF and PNG + expected readings (needs reportlab and Pillow)
```

The web runtime has the page renderer, layout and key input but no camera, model or speech, so the sticker flow there goes "No photo from the camera" → **Down** → labeled sample sticker. Everything after the sticker is read (confirm, steps, back, done, next order) behaves as on the glasses.

## Test stickers

Ten cup order stickers with known contents, for testing the camera and filming the demo. T1 is the demo drink and matches the sample sticker; T10 is an off-menu drink that BrewCue should reject.

![The ten test stickers](docs/stickers/all-stickers.png)

- Print [docs/test-stickers.pdf](docs/test-stickers.pdf) at 100% on A4, cut along the dashed lines and stick them on cups (85 × 50 mm each).
- No printer: open one of [docs/stickers/](docs/stickers/) (`T1.png` … `T10.png`) full-screen on a phone or tablet at full brightness. Paper reads better, because a screen can reflect light into the camera.
- What each sticker should read as: the table in [docs/device-test.md](docs/device-test.md#3-camera-and-model-with-the-stickers), and [test/fixtures/test-stickers.json](test/fixtures/test-stickers.json), which `npm test` checks against the menu.

## Record a demo

[docs/record-the-glasses.md](docs/record-the-glasses.md) explains how to record the glasses display: scrcpy over the USB cable, the Hi Rokid app's AR recording, or the phone through the lens.

## Try it in AIUI Studio

1. Open [AIUI Studio Global](https://aiui-global.rokid.com/) and sign in.
2. Local import: select the `agent` folder. GitHub import: repository `https://github.com/Fai/klear-brewcue`, branch `main`, project directory `agent`.
3. **Simulator → Preview**. If the simulator cannot take a photo, press **Down** on the "No photo from the camera" screen to use the labeled sample sticker (large iced latte, oat milk, extra shot, 2 vanilla).

## Run it on the glasses

With a development cable (Node.js 20+, ADB):

```bash
npx aix device                  # shows Developer Mode, the runtime version and installed agents
npx aix device set-dev          # debug agents only run with Developer Mode on
npx aix install ./agent
npx aix launch-page ./agent pages/index/index
```

Without a cable: Studio **Device Debug → Package and Save**, then in the Hi Rokid app **Settings → Developer Options → AIUI → Update glasses resource**, then say "Hi Rokid, open BrewCue". The first session on the glasses follows [docs/device-test.md](docs/device-test.md).

## How it works

| State | What the barista sees | Tap or nod | Up key | Down key | Head shake |
|---|---|---|---|---|---|
| Ready | "Look at the cup sticker" | Take the photo | — | — | — |
| Reading | "Reading the order…" | — | — | — | — |
| Confirm | Drink and changes, spoken once | Start the steps | Retake | — | Retake |
| Step | One step, counter, progress bar | Next step (last one finishes) | Previous step | Next step | Repeat the step aloud |
| Done | Drink and total time | Next order | — | — | — |
| Try again | Short reason | Retake the photo | — | Sample sticker (after a camera failure only) | — |

- Every step is read aloud by default (`voiceOn: true` in the page data, voice `English_radiant_girl`).
- The model only reads the sticker into JSON; the steps always come from `lib/recipes.js`.
- No photo means no model call. A late result after a retry is ignored.
- A spoken order ("Hi Rokid, open BrewCue, large iced oat latte with an extra shot") arrives as structured page data and skips the camera. It is applied in `onReady`, because in the web runtime a `setData` during `onLoad` updated only part of the screen.
- The console logs `[BrewCue]` lines for the photo (MIME type, bytes), model latency and failures; read them with the device log during testing.

## Verification status

| Check | Result |
|---|---|
| Recipe, order and test-sticker unit tests (`npm test`) | PASS, 11 tests |
| Official static checks (`npm run check`, AIX CLI 0.13.0) | PASS, 0 diagnostics |
| Every state rendered in the Ink web runtime 0.21.1 (`npm run screens`) | PASS: sticker (via sample), spoken order, long drink name, off-menu order |
| AIUI Studio simulator | Not run yet |
| On the glasses: install over USB with Developer Mode on | PASS |
| On the glasses: "Hi Rokid, open BrewCue" by voice | PASS |
| On the glasses: spoken order ("large iced latte, oat milk, plus one shot") | PASS: confirm screen showed exactly those details, nothing added |
| On the glasses: camera reading a printed sticker | First try returned no photo; camera fallbacks added, retest pending |
| On the glasses: temple/nod input, speech | Not run yet; see [docs/device-test.md](docs/device-test.md) |
