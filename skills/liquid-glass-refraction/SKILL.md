---
name: liquid-glass-refraction
description: "Use this when you want a website to have real liquid-glass cards or pills: frosted glass whose rim bends what is behind it (background, text, other cards), in Chromium and with a fallback for Safari, iOS, and Firefox."
license: MIT
metadata:
  category: frontend
  version: "0.1.0"
---
# Liquid glass refraction for the web

The goal is a glass panel that looks liquid. The middle is softly frosted so the writing on it reads, and a rim about 20 to 30px wide bends whatever sits behind the panel toward the center, with a faint color fringe. That includes the background, other cards and their text. This recipe uses plain code with no library: one TypeScript module for Chromium and one WebGL fallback for everything else.

## 1. Markup and the lens layer
- Give every glass element an empty child, `<span class="x__lens" aria-hidden="true">`, as its first child. Set it to `position:absolute; inset:0; border-radius:inherit; overflow:hidden; pointer-events:none; z-index:0`. Lift the content above it with `position:relative; z-index:1`.
- The parent keeps a plain frosted look by default, `backdrop-filter: blur(9px) saturate(1.45) brightness(.78)`, with a thin border and inset highlight shadows. This is the fallback when nothing else runs.
- When refraction is on (an `html.has-refract` or `html.has-sky-lens` class), the parent drops its own `backdrop-filter` and its background is cut to about 12% surface color. The lens then does all the work. One backdrop per element is a hard rule, because a nested backdrop-filter or a `mix-blend-mode` child cuts the lens off from what's behind it, so any sheen pseudo-element switches to `mix-blend-mode: normal` at low opacity.

## 2. Feature detection (run inline in the head, so there's no flash)
Turn on `has-refract` only when all three are true: the browser is not iOS (iPadOS reports MacIntel with touch points), `'chrome' in window`, and `CSS.supports('backdrop-filter','url(#x)')`. Safari and Firefox accept that syntax but don't render SVG filters in a backdrop, so they get the fallback in step 4. Re-apply the class after view-transition swaps.

## 3. Chromium path: an SVG filter per lens shape
For each lens, measure its width and height (rounded to even numbers), its corner radius from computed style, and its bezel width. Build an SVG `<filter>` (userSpaceOnUse, sRGB) and cache it by shape key, keeping no more than about 48. Set `lens.style.backdropFilter = url(#id)`.
- **Displacement map:** draw it on a canvas, per pixel, from the signed distance to the rounded rect and the outward normal `n`. Let `t = clamp(-sd/bezel)`, so it's 0 at the edge and 1 inside. Let `k = (1-t)^2 * (1 - 0.35t)`, which is steep at the rim and flat in the middle. Then R = 128 - 127·nx·k, G = 128 - 127·ny·k, and B = 128. Here 128 means no shift.
- **Rim mask:** a second canvas whose alpha is about 1 at the rim and fades to 0 inward. Draw it with a slightly rounder radius so its inner edge never reads as a box.
- **Filter chain:**
  1. `feImage` loads the map and the rim mask.
  2. A 0.4 `feGaussianBlur` softens the source.
  3. Three `feDisplacementMap` taps run at scale ×1, ×0.92 and ×0.84 for R, G and B. Each is isolated with `feColorMatrix` and added back with `feComposite operator=arithmetic k2=1 k3=1`, because `feBlend screen` comes out too dark.
  4. Saturate 1.2, then a linear lift via `feComponentTransfer` (slope = dim × lift).
  5. Composite `in` the rim mask.
  6. Put that `over` a frosted middle: a blur of `frost` px, dimmed by `dim`.
- **Good starting values:** for cards, bezel 26, scale 44, frost 4, dim 0.72, lift 1.1. For a pill, bezel h/2, scale 30, frost 1.2, dim 1, lift 1.04.
- Use a ResizeObserver on each lens and a MutationObserver for new lenses, batch repaints in requestAnimationFrame, and skip a repaint when the shape key hasn't changed.

## 4. Fallback path for Safari, iOS and Firefox: a sampled lens in WebGL
These browsers can't bend the backdrop, so you fake it. This works when the page background is your own canvas, such as an animated sky.
- On every background frame, copy the background canvas into a texture.
- Build a second overlay texture with a 2D canvas painting of what's behind each lens. Draw the other cards' boxes and their text runs, measured with Range client rects, one rect per line box, using the real fonts. Wait for `document.fonts`. Rebuild it only when a layout key changes (scroll, size, each source's rect, z-order, opacity), and give it a light blur so folded text reads as a glass fringe, not upside-down type.
- Give each lens its own small canvas. A fragment shader there uses the same rounded-rect SDF and normal, maps lens-local pixels to screen through the lens's three transformed corners (so it follows CSS transforms and rotation), and samples the background at `zoomed - n·k·scale` with R, G and B at ×1, ×0.97 and ×0.94. It samples the overlay with one tap so type doesn't rainbow, at about 42% on the rim fading to about 12% under the writing. It then applies the dim veil in the middle and the lift at the rim. Use a shallower k with `smoothstep(0,7,-sd)` at the outline so samples don't streak.
- Cap DPR at about 1.5, paint only lenses that are in view (IntersectionObserver), and skip everything for `prefers-reduced-motion`. In that case the plain frost from step 1 remains.

## 5. Stacks of glass (decks, overlapping cards)
To let the front card refract the card behind it, hide the lens on every card except the front one (`:not([data-front=true]) .x__lens { display:none }`). The back cards then render as plain frost and text, which the front lens can bend. In the fallback, add the back cards to the overlay sources and skip the one that hosts the lens.

## Lessons
- Moving the glass, or adding wandering glows or sheens to show it off, can read as a different design. Ship the refraction alone and let the content and background provide the motion, unless the design calls for more.
- Test in real Chromium and real Safari or iOS, because headless screenshots only exercise the Chromium path. Check the rim where the back card's text crosses it, since that's where stretching shows first.
