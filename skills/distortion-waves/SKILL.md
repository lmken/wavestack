---
name: distortion-waves
description: "Use this when you want a website to use the libraries.dev Distortion Waves transition, a colorful WebGL wave that carries one view into another from the button that started it, especially on small or glassy elements like a pill, button, or card."
license: MIT
metadata:
  category: frontend
  version: "0.1.0"
---
# Distortion waves (libraries.dev)

A colourful WebGL2 wave that opens from the element that triggered it and carries one view into the next. React 18+ (and a SwiftUI kit). MIT. Docs: https://libraries.dev/waves. Source: https://github.com/Jakubantalik/Libraries.dev (packages/distortion-waves).

## 1. Install
- Try `npm install distortion-waves` first. As of Nov 2026 the package was NOT on the npm registry yet.
- If it isn't there, vendor it. Clone the repo, build `packages/distortion-waves`, and copy `dist/`, `package.json` and `LICENSE` into `vendor/distortion-waves/`. Add a `SOURCE.txt` noting the commit, then depend on it with `"distortion-waves": "file:vendor/distortion-waves"`.
- Cost: roughly 28 kB gzip added to the island that uses it. Load it only in that island.

## 2. Pick the type from where the action starts
- `vertical` (the default): up from a button at the bottom of a screen-sized view.
- `horizontal`: across from a side or edge. This also suits wide, short pills, opening from the tap point.
- `center`: a ring out from an icon or button inside a card or dialog. It's good for a success state.

## 3. Core wiring (React)
```tsx
import { DistortionWave, type DistortionWaveHandle, type Palette } from "distortion-waves";
<DistortionWave
  type="horizontal"
  revealed={open}                 // true sends it out, false collapses it back into the source
  source={sourceRectOrRef}        // where it opens from
  focus={tapPoint}                // what it leans toward (local px)
  revealedContent={<OpenView />}
  palette={BRAND_PALETTE}
  waveStyle={TUNING}
  capture={false} live={false}    // see step 4
  scrub={debugProgress ?? null}   // freeze a frame for screenshots
  style={{ width: OPEN_WIDTH }}
>
  <ClosedView />
</DistortionWave>
```
- Nest a second `DistortionWave type="center"` inside `revealedContent` for a follow-up state, such as form to success message, with `source` set to the submit button.
- For a source at the tap point, store the click's local x/y as `focus` and pass a small rect (24x24 around it) as `source`.

## 4. Glass, translucent, or over a WebGL background
By default the wave bends a DOM snapshot, and both views need opaque backgrounds. Over a see-through or glass element, that snapshot comes out as a dark opaque box.
- Use `capture={false}` and `live={false}`. The wave then draws only colour, rim, hairline and particles over the live element, and the glass and sky behind stay real.
- Don't resize the wave's canvas mid-animation. If the host springs its width, give the `DistortionWave` a fixed width (the open width), and put it inside a clipping wrapper (`overflow:hidden`, same border-radius) that grows with the host. Resizing mid-spring can kill the WebGL context and cut the wave short.
- Keep live controls (the trigger button, inputs) inside the views or `overlay` so they stay clickable and focusable.

## 5. Brand palette
Replace the default rainbow with the site's tokens:
```ts
const BRAND_PALETTE: Palette = {
  colors: [[r,g,b], ...],   // 5–7 brand colours, accents and deep tones mixed
  ahead: [r,g,b],           // the light colour that leads
  behind: [r,g,b],          // the deep colour left on the edges
};
```
Other built-in palettes are `"colorful"`, `"ocean"`, `"sunset"`, `"green"`, `"mono"`, or a single hex colour.

## 6. Tuning for small elements
The defaults are tuned for a 393x852 phone screen, so a pill needs a shorter, lighter wave. A good starting point:
`{ travel: 1.2, anticipation: 0.18, linger: 0.2, rimFade: 1.6, particleCount: 48, particleLife: 1.6, hairlineLinger: 0.4, hairlineFade: 1.2, strength: 1, rimStrength: 1, returnSpeed: 1.6 }`.
For a center success ring, go slightly softer: `strength` and `rimStrength` around 0.9, and `particleCount` around 56.

## 7. Accessibility and motion
- Without WebGL2, or under Reduce Motion, it becomes a crossfade. Check that focus moves correctly and nothing overlaps badly in that mode.
- Delay focusing the newly revealed input by about 400 ms so the wave reads first.
- Keep status text in an `aria-live` region outside the wave, and mark the visual copy of it `aria-hidden`.

## 8. Verify
- Add debug query params that set `scrub`, like `?wave=0.32` and `?ring=0.35`, so you can screenshot a frozen mid-wave frame.
- For headless Chromium, run Playwright with `--use-gl=swiftshader --enable-webgl --ignore-gpu-blocklist`.
- Take screenshots at 390 and 1440 wide: mid-wave, settled, and success. Mock any form POST with `page.route` instead of submitting real data.
- Check that there are no new console errors, that reduced motion works, and how much the bundle grew.
