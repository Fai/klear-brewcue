# First session on the glasses

Everything that could be tested without the glasses already passes (unit tests, `aix check`, every screen in the Ink web runtime). This list covers only what needs the real device: the camera, the vision model, temple and head input, speech, and readability. Work top to bottom; stop and fix at the first failure that blocks the demo.

You need: the glasses, a USB development cable (or the Hi Rokid app for the wireless route), the printed [test stickers](test-stickers.pdf) on cups, and a laptop with this repository and `npm install` done.

## 1. Install and open

```bash
npx aix device                       # note Developer Mode, the runtime version and serial
npx aix device set-dev               # if Developer Mode says "disabled": debug agents only run in Developer Mode
npx aix install ./agent
npx aix launch-page ./agent pages/index/index
```

- [ ] `aix device` runtime version: ______ (BrewCue targets AIUI 0.19 features)
- [ ] `aix device` shows Developer Mode **enabled** and BrewCue in the installed agents list
- [ ] The Ready screen appears on the glasses, not only "launched" in the terminal
- [ ] "Hi Rokid, open BrewCue" opens the same screen (voice opening depends on the cloud indexing the agent, which `aix install` says it does not verify; if voice fails but `launch-page` works, the agent is installed and only the voice lookup is missing)

Keep a device log open while testing (`adb logcat`) and look for the `[BrewCue]` lines. If page console output doesn't appear there, ask in the hackathon Discord where AIUI page logs go on the glasses.

## 2. Input

- [ ] One temple tap = exactly one step forward. If one tap skips two steps, the device sends both `Enter` and `GlobalHook`: raise `DUPLICATE_PRESS_MS` in `index.ink` (now 300 ms) or ignore one of the two codes
- [ ] Up goes back one step; Down goes forward
- [ ] A nod goes forward; a shake repeats the step aloud (on Confirm it retakes the photo)
- [ ] Nods while walking or looking at the cup don't trigger by accident
- [ ] Back (Backspace) leaves BrewCue

## 3. Camera and model, with the stickers

For each sticker: aim, tap, wait for Confirm, and fill in the row. The log prints the photo size, model time and the parsed order.

| Sticker | Expected | Read correctly? | Model time (s) | Notes |
|---|---|---|---|---|
| T1 | Large iced latte · oat · +1 shot · 2 vanilla | | | |
| T2 | Medium cappuccino · oat · +1 shot · 2 hazelnut | | | |
| T3 | Small flat white · decaf | | | |
| T4 | Large iced caramel macchiato · almond · decaf | | | |
| T5 | Medium mocha (whole milk) | | | |
| T6 | Large iced americano · 2 classic | | | |
| T7 | Medium iced matcha latte · oat | | | |
| T8 | Small chai latte · soy | | | |
| T9 | Large cold brew · oat splash | | | |
| T10 | Rejected: "Unknown drink: espresso tonic" | | | |

- [ ] Photo MIME type and size from the log: ______ (the code keeps whatever type the camera returns)
- [ ] Typical model time: ______ s (the page gives up at 20 s: `MODEL_TIMEOUT_MS`)
- [ ] Distance and angle that work best: ______ (tell the barista in the Ready screen text if needed)
- [ ] Camera permission prompt appears once and is accepted
- [ ] Retake from Confirm (Up or shake) takes a new photo

If the camera fails on the device, "No photo from the camera" offers **Down: sample sticker**; use it only to keep testing the rest, never in the demo video without saying so.

## 4. Speech

- [ ] The confirm summary and each step are spoken in `English_radiant_girl`
- [ ] Tapping quickly through steps doesn't queue up old steps (speech uses `immediate` mode)
- [ ] Volume is audible over café noise (milk steaming)

## 5. Spoken order

- [ ] "Hi Rokid, open BrewCue, large iced oat latte with an extra shot and two pumps of vanilla" opens Confirm with all four details
- [ ] "…medium cappuccino" opens Confirm with no extras
- [ ] "…iced cappuccino" shows "Cappuccino is hot only"

## 6. Readability

- [ ] Step titles readable at a glance over a bright window, a dark counter and a busy background
- [ ] The progress bar is visible
- [ ] Nothing important sits at the edges of the view

## 7. Record for the video

- [ ] Record the display with scrcpy over the USB cable, or the Hi Rokid app's AR recording: see [record-the-glasses.md](record-the-glasses.md)
- [ ] One full run of T1 from Ready to Done, filmed from the barista's side with the display capture next to it
