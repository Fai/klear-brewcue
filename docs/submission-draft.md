# Rokid Glasses Hackathon — Final Submission (draft answers)

Copy each answer into the form. Fill the [brackets] yourself. Where a line starts with **If**, keep only the version that matches what you actually tested.

---

**Team name:** [your team name from the original application]

**Your full name:** [your name]

**Your email address:** [the email from your original application]

**Project title:** BrewCue

**Describe your project in one sentence.**
BrewCue is a hands-free recipe coach for baristas on Rokid Glasses: it reads the order sticker on the cup (or a spoken order) and walks through the drink one step at a time on the display and aloud, so the barista never stops to look at a recipe card or screen.

**Final team members and contributions**
[Full name] — [email] — Product idea, design, AIUI agent development, recipe content, testing on Rokid Glasses.
[Add any other members.]

---

## Project description

**Who is your project for, and what problem does it solve?**
Baristas in busy cafés, especially new staff and seasonal hires. A modern menu has dozens of drinks, each in several sizes, hot or iced, with milk swaps, extra shots and syrups. New baristas keep checking recipe cards or a wall chart with wet or full hands, which slows the line and causes mistakes (wrong number of shots or pumps, wrong milk). Shops also struggle to keep every barista making the same drink the same way. BrewCue puts the exact recipe for this specific cup in the barista's view, one step at a time, without touching anything.

**How are Rokid Glasses used?**
1. The barista says "Hi Rokid, open BrewCue" (or opens it and looks at the cup).
2. Sticker route: the barista looks at the printed order sticker on the cup and taps the temple. The glasses' camera takes a photo and the built-in AIUI vision model reads the sticker into a structured order (drink, size, hot/iced, milk, extra shots, decaf, syrups). The order is checked against the shop's menu; unknown drinks or impossible combinations (e.g. an iced cappuccino) are rejected with a clear reason.
3. Voice route: the barista can instead say the order ("…large iced oat latte with an extra shot"). The Rokid assistant passes it to BrewCue as structured data and the camera is skipped.
4. The display shows the drink and its changes for confirmation, and reads it aloud. Tap or nod to start; Up or a head shake retakes the photo.
5. Each step (e.g. "2 pumps vanilla — into the cup", "Pull 3 shots") is shown with a step counter and progress bar and spoken aloud. Tap or nod for the next step, Up for the previous one, shake the head to hear the step again.
6. The Done screen shows the drink and total time; a tap starts the next order.

Rokid features used: camera, built-in vision/language model, temple touch input, head gestures (nod/shake), text-to-speech, voice assistant launch with structured page data, the 480 × 352 display.
Why glasses: a barista's hands are busy, wet or holding a milk jug, and their eyes need to stay on the cup. Glasses show the step where they are already looking and take input by tap, nod or voice.
Where things run: the app (AIUI page, recipe table, order validation) runs on the glasses. The sticker is read by Rokid's built-in AIUI model service. The phone (Hi Rokid app) is only used to connect and install. No other server, account or paid API.

**What did you build during this hackathon?**
Everything was built during the hackathon:
- An AIUI agent (Ink page + JavaScript) with the full state flow: ready → camera → reading → confirm → steps → done, plus error and retry states.
- A recipe table for 10 drinks (latte, cappuccino, flat white, americano, mocha, caramel macchiato, cold brew, matcha latte, chai latte, hot chocolate) in 3 sizes, hot/iced, that generates the steps for any valid combination of milk, extra shots, decaf and syrups. Quantities always come from this table, never from the model, so every barista follows the same recipe.
- Order reading: a model prompt that turns a sticker photo into JSON, strict validation against the menu, and clear rejection messages.
- Spoken orders passed from the Rokid assistant as structured page data.
- Input handling for temple tap, Up/Down, nod and shake, with protection against double presses; every step spoken aloud.
- A camera fallback chain (telephoto → default → no system preview) that shows the device's own error text on screen for debugging.
- Tooling: 11 unit tests, Rokid's official static checks (aix check, 0 diagnostics), screenshots of every state in the Ink web runtime, and 10 printable test stickers with expected readings.

**What works today, and what are the limitations?**
Tested on Rokid Glasses (AIUI runtime v0.20.1):
- Installing the agent from a laptop over USB with AIUI Developer Mode on: works.
- Opening BrewCue by voice ("Hi Rokid, open BrewCue"): works.
- Spoken order: "large iced latte, oat milk, plus one shot" opened the confirm screen with exactly those details and nothing added: works.
- Camera reading a printed sticker: not working yet on the glasses. On the first try the camera returned no photo; a fallback to plainer camera settings was added and has not been retested.
  **If the retest works**, write instead: "Camera reading a printed sticker: works ([n] of the 10 test stickers read correctly, about [n] s per reading)."
- Temple tap, nod and head shake through the steps, and speech: not yet tested on the glasses. The same key events were tested in Rokid's Ink web runtime.
  **If you tested them**, write: "Temple tap, nod and shake through the steps, and each step read aloud: works."
Tested without the glasses: unit tests (11 passing), official aix check (0 diagnostics), every screen rendered in the Ink web runtime, and a continuous captioned recording of the full flow in that runtime.
Limitations: if the camera cannot take a photo, the app offers a clearly labeled sample sticker ("Sample sticker, not read from a cup") so the rest of the flow can still be shown; it is never presented as a real reading. Voice opening of a debug build requires Developer Mode on the glasses. The menu is a fixed demo menu of 10 drinks; a real shop would edit `agent/lib/recipes.js`. Reading accuracy depends on distance, angle and lighting.

**What additional dependencies does your project have?**
Rokid Glasses with the Hi Rokid phone app and an internet connection (the built-in AIUI vision model reads the sticker). No other cloud services, accounts or paid APIs. For installing the test build: AIUI Studio, or a computer with Node.js 20+, ADB and the AIX CLI 0.13.0 (`npm install` in the repository), with AIUI Developer Mode enabled on the glasses (`npx aix device set-dev`).

---

## Presentation materials

**Real-device demo video link (1–3 minutes):** [link]
- **If you recorded on the glasses** (see docs/record-the-glasses.md): the link to that video.
- **If not:** upload `brewcue-web-runtime-demo.mp4` (1:20) and paste its link. It is recorded in Rokid's Ink web runtime, not on the glasses, and every frame says so. Then choose "Downloadable test build" below, so judges can run BrewCue on their own glasses.
Upload to YouTube as Unlisted, or to Google Drive with sharing set to "Anyone with the link". Open the link in a private browser window to check it plays.

**Presentation deck link:** [link]

**Recorded project pitch link:** [link]

---

## Testing and verification

**How can judges verify your project?** (choose one)
- **If your demo video was filmed on the glasses:** "Recorded real-device demo with supporting documentation."
- **If you use the web-runtime video:** "Downloadable test build." This needs the repository to be public.

**Test build or access link**
https://github.com/Fai/klear-brewcue (the `agent` folder installs on the glasses with the steps below, or imports into AIUI Studio: GitHub import, branch `main`, project directory `agent`).

**Setup and testing instructions**
Setup (with a USB cable):
1. Turn on "Glasses ADB debugging" in the Hi Rokid app (Settings → Developer Options) and connect the glasses to a computer with Node.js 20+ and ADB.
2. In the repository: `npm install`, then `npx aix device set-dev` (debug agents only run in Developer Mode).
3. `npx aix install ./agent`, then `npx aix launch-page ./agent pages/index/index` (or say "Hi Rokid, open BrewCue").
Without a cable: import the `agent` folder into AIUI Studio, Device Debug → Package and Save, then Hi Rokid app → Developer Options → AIUI → Update glasses resources.

Test the core workflow:
1. Voice: say "Hi Rokid, open BrewCue, large iced oat latte with an extra shot". Expected: confirm screen labeled SPOKEN ORDER, "Large iced latte · oat milk · +1 shot".
2. Sticker: print docs/test-stickers.pdf at 100% (or show docs/stickers/T3.png full-screen on a phone), open BrewCue without an order, look at sticker T3 from 20–30 cm and tap the temple. Expected: confirm screen labeled ORDER, "Small flat white · decaf".
3. Tap or nod to start; each tap shows the next step and reads it aloud; Up goes back; a head shake repeats the step; the last tap shows Done with the total time.
4. Sticker T10 (espresso tonic) should be rejected: "Unknown drink: espresso tonic".
Known limitations: see "What works today". If the camera returns no photo, press Down for the labeled sample sticker to see the rest of the flow.
**If you use the web-runtime video**, add its chapters: 0:00 title · 0:04 spoken order: confirm, steps, back, done · 0:35 sticker route with the labeled sample (the web runtime has no camera) · 1:06 off-menu order rejected · 1:12 what was tested on the glasses.

**Source code or supporting materials**
https://github.com/Fai/klear-brewcue
The README explains the architecture and how to run it; docs/device-test.md is the device test plan; docs/test-stickers.pdf and docs/stickers/ have the test stickers; docs/record-the-glasses.md explains how the display was recorded; tools/video/ rebuilds the web-runtime video.
(The repository must be public before you submit: GitHub → Settings → General → Danger Zone → Change visibility → Public.)

---

## Final checks

Tick the three confirmations and the Event Participation Terms only after reading the terms yourself:
https://docs.google.com/document/d/1-Jy0oDCRRZUW6LiT33gHoui_IBueEucF2nl73l8tcAo/edit

**Public showcase materials:** The demo video and presentation deck above may be used for announcements and the CES showcase. Credit: [your preferred credit, e.g. "BrewCue by Klear"].
