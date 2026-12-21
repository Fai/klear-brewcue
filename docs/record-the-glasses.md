# Record what the glasses show

The demo video needs two things filmed at the same time: what the glasses display shows, and the barista's hands, cup and glasses from the side. A phone on a tripod films the side. The display needs one of the methods below.

## A. Laptop and USB cable (best quality)

Use the same cable and laptop as `npx aix install`. The free tool [scrcpy](https://github.com/Genymobile/scrcpy) shows the glasses display in a window on the laptop and saves it as a video file. Other Rokid Glasses developers record their demos this way ([GlassKit guide](https://glasskit.ai/docs/guides/record-rokid-demo-videos)).

1. Install scrcpy once. On a Mac: `brew install scrcpy`. On Windows: download the zip from the [scrcpy releases page](https://github.com/Genymobile/scrcpy/releases) and unzip it. On Ubuntu: `sudo apt install scrcpy`.
2. Connect the glasses with "Glasses ADB debugging" on in the Hi Rokid app. `adb devices` should list one device.
3. Start recording:

   ```bash
   scrcpy --no-audio --record brewcue-display.mp4
   ```

   A window shows the glasses display. Open BrewCue and make the drink.
4. Press Ctrl+C in the terminal to stop. The file `brewcue-display.mp4` is saved in the folder you ran the command from.

If the window stays black or shows the wrong screen, run `scrcpy --list-displays` and add `--display-id=<number>` to the command.

If scrcpy won't start, the plain Android recorder may work (3 minutes at most):

```bash
adb shell screenrecord /sdcard/brewcue.mp4     # Ctrl+C to stop
adb pull /sdcard/brewcue.mp4
```

## B. No laptop: the Hi Rokid app

The Hi Rokid app has an AR recording feature (added in app version G0.14.0) that saves the display together with the camera view. It needs the camera, so it may fail while BrewCue takes a sticker photo. A spoken order doesn't use the camera, so try that flow first: "Hi Rokid, open BrewCue, large iced latte, oat milk, plus one shot".

## C. Last resort: film through the lens

Hold the phone camera close behind the right lens, where your eye would be, and record. The picture is less sharp, but it is real footage from the glasses. Say so in the video caption.

## Filming tips

- Start the display recording and the phone video, then tap the temple once on camera. That moment lines the two videos up when editing.
- `--no-audio` leaves out the glasses' sound. The phone's microphone picks up BrewCue's voice if the phone is within about a metre.
- Film only what works on the glasses. If the sticker photo fails, use the spoken order for the video and say so.
- Keep the original files. Put them side by side afterwards, or send both to Claude to edit with `tools/video/`.

## Without the glasses

`npm run video` records BrewCue in Rokid's Ink web runtime and saves a captioned video to `build/demo/`. Every frame says it was not filmed on the glasses, so it can support the real-device video, not replace it.
