# BrewCue

A hands-free recipe coach for baristas on Rokid Glasses, built as an AIUI agent for the Rokid Glasses Hackathon (CES 2027). The barista looks at the order sticker on the cup, BrewCue reads it with the camera and the built-in vision model, and the display walks through the drink one step at a time. Temple taps and nods move forward, and each step is read aloud.

## Layout

```text
brewcue/
├── agent/                 ← AIUI project: import THIS folder into AIUI Studio
│   ├── AGENTS.md          agent identity and how spoken orders reach the page
│   ├── app.json           one page, CAMERA permission
│   ├── app.js
│   ├── lib/recipes.js     recipe table and step builder (edit quantities here)
│   ├── lib/order.js       model prompt, order validation, photo → Data URL
│   └── pages/index/index.ink   states, input, layout
├── test/brewcue.test.mjs  Node tests for the recipe and order logic
└── package.json
```

Tests and tooling stay outside `agent/` so Studio imports only the agent.

## Run the tests

```bash
npm test
```

## Try it in AIUI Studio

1. Open [AIUI Studio Global](https://aiui-global.rokid.com/) and sign in.
2. Local import: select the `agent` folder. GitHub import: repository `https://github.com/Fai/klear-brewcue`, branch `main`, project directory `agent`.
3. **Simulator → Preview**. The simulator has no camera, so BrewCue shows a labeled sample sticker (large iced latte, oat milk, extra shot, 2 vanilla). Click the hint line or use the temple control to step through.

## Run it on the glasses

With a development cable (Node.js 20+, ADB):

```bash
npm install -g @yodaos-pkg/aix-cli
adb devices
aix device                      # also shows the glasses' runtime version
aix install ./agent
aix launch-page ./agent pages/index/index
```

Without a cable: Studio **Device Debug → Package and Save**, then in the Hi Rokid app **Settings → Developer Options → AIUI → Update glasses resource**, then say "Hi Rokid, open BrewCue".

## How it works

| State | What the barista sees | Tap or nod | Up key | Head shake |
|---|---|---|---|---|
| Ready | "Look at the cup sticker" | Take the photo | — | — |
| Reading | "Reading the order…" | — | — | — |
| Confirm | Drink and changes, spoken once | Start the steps | Retake | Retake |
| Step | One step, counter, progress bar | Next step (last one finishes) | Previous step | Repeat the step aloud |
| Done | Drink and total time | Next order | — | — |
| Try again | Short reason | Retake the photo | — | — |

- Every step is read aloud by default (`voiceOn: true` in the page data, voice `English_radiant_girl`).
- The model only reads the sticker into JSON; the steps always come from `lib/recipes.js`.
- No photo means no model call. A late result after a retry is ignored.
- A spoken order ("Hi Rokid, open BrewCue, large iced oat latte with an extra shot") arrives as structured fields and skips the camera.

## Verification status

| Check | Result |
|---|---|
| Recipe and order unit tests (`npm test`) | PASS, 8 tests |
| Structural validation, `validate_aiui_project.py --strict --target-version 0.19.0` (BreezeLife/rokid-aiui-agent-skill) | PASS, no diagnostics |
| AIUI Studio simulator | Not run yet |
| On the glasses: camera, model, temple/nod input, speech | Not run yet |

To check on the device: the real key sequence for one temple touch (Enter, GlobalHook or both), photo MIME type and size, model latency, and readability over bright and dark backgrounds.
