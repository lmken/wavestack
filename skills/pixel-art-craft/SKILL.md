---
name: pixel-art-craft
description: "Use this when you want to make, clean up, or animate pixel art (stills or looping videos), including turning an AI-generated image into true pixel art, so every frame sits on one clean pixel grid and survives upscaling and social-media compression."
license: MIT
metadata:
  category: visuals
  version: "0.1.0"
---
# Pixel art craft (stills and loops)

The one law: **everything lives on one native grid, and only gets bigger by whole numbers at the very end.** Most "AI pixel art" looks wrong because it breaks this: mixed pixel sizes, soft edges, half-pixel motion, smooth scaling.

Checker script: `pixel_check.py`, bundled next to this SKILL.md (needs python3, numpy, PIL, and ffmpeg/ffprobe). Run it from this skill's folder, or copy it into your work folder.
- `grid <img>`: finds the real pixel size of an image, or says it has fake/mixed pixels.
- `frame <img> <scale>`: proves an upscaled still is pure `scale x scale` blocks (0% impure).
- `video <mp4> <native_w> <native_h>`: checks the output is a whole-number multiple and sample frames are blocky (in-block deviation under ~2 is just codec noise).

## 1. Pick the native canvas first
- Choose one base resolution and never change it mid-project. 16:9 options: 160x90, 192x108, 256x144, 320x180, 384x216. Lower = chunkier.
- Every output size must be a whole multiple of it: 192x108 goes to 1920x1080 (x10) or 3840x2160 (x20). Never pick a canvas that only reaches the target by a fractional scale. For square or vertical posts, pick a native canvas with that aspect (e.g. 108x108, 108x192) instead of cropping or rescaling a 16:9 one.

## 2. Clean the source art (the step that matters most)
- Run `grid` on any incoming image (AI output, reference, sprite).
  - Clean grid: downscale by exactly that block size with NEAREST at the reported offset. Lossless.
  - Fake/mixed pixels (normal for AI images): downscale to your native canvas with BOX (area average), then quantize to a limited palette (16 to 48 colours; PIL `quantize` with no dither, or k-means). Then remove orphan single pixels and stray in-between colours by eye or with a small majority filter.
- Put every new asset next to an existing tile at 1x before using it. If its pixels are a different size, it doesn't go in.
- Keep one palette per scene. Write it to a `pal.png` and snap new colours to it.
- Characters you will move, relight, or animate should be separate layers or clean sprites. Lifting a character out of a flattened painting works for small shifts, but moving it far or re-posing it usually needs the sprite redrawn or regenerated on its own.

## 3. Build and animate at native resolution only
- Draw, composite, light, and animate on the native canvas. Never at the upscaled size.
- Every position is an integer pixel. Round per frame; for slow motion use whole-pixel steps on a timer instead of fractional drift.
- No runtime rotation or scaling of sprites. Use hand-drawn rotation frames, 90 degree steps, or flips. Every sprite, effect, particle, and UI element uses scale 1.
- Particles (leaves, snow, sparks, Zzz), glows, and lighting are drawn on the same grid. Soft gradients become stepped bands, with a 4x4 Bayer dither at the band edges if they need to feel soft.
- Text uses a pixel font at its native size with antialiasing off.
- Cap total colours per frame (aim under ~80). Blends that create hundreds of colours make it look painted.
- Night scenes: darken and cool the existing palette while keeping each hue, instead of a flat blue/purple wash, so lights still pop.

## 4. Lighting sprites (normal maps, Lambert, ambient cube)
- Normals: mask the sprite, build height from distance to the mask edge (capped ~5px, sqrt falloff, light blur), Sobel to normals. Cylinders for trunks/poles. Shift masks with any idle motion each frame, then light.
- Key light (Lambert): brightness = max(0, N dot L). Point lights (fires, lamps) take L from the light position, with distance falloff and looped flicker.
- Ambient cube (Valve style): six colours, one per axis direction (up = sky, down = ground bounce, toward/away from the key light, toward/away from viewer), weighted by the squared normal components. Keep it faint so the key light stays dominant.
- Never let lighting blend a sprite toward arbitrary palette colours; that causes beige haze and hue jumps (e.g. teal sky light turning skin green). Instead, give each sprite material (skin, hair, clothing, fur) its own 5-tone ramp (2 shadow tones shifted toward plum/blue, base, 2 warm lit tones) and pick the ramp step from the total light. This gives crisp bands and guaranteed on-hue colours. Keep shadow skin tones warm enough not to look grey.
- Give small creatures and key props a 1px dark outline so they read at native size.

## 5. Loops
- Pick a loop length (e.g. 12 s at 24 fps). Every motion (sway, breathing, flicker, particles, water) must complete whole cycles in it: period = loop / n.
- Check the seam: decode at native size and compare the difference between the last frame and frame 0 against typical neighbouring-frame differences. The seam should be within the normal range.

## 6. Export
- Upscale with NEAREST only (PIL `Image.NEAREST`, or ffmpeg `scale=iw*N:ih*N:flags=neighbor`).
- Stills: PNG. Never JPEG.
- Video: H.264 `-crf 12` or lower, `-pix_fmt yuv420p`, `-tune animation`. For X and phones, export at 4K (x20 for a 192x108 canvas) so re-compression has more pixels per art-pixel and edges stay crisp. A 1080p copy is fine for quick previews.
- GIF: upscale by a whole number with NEAREST and keep the palette.

## 7. Verify before handing over
1. `pixel_check.py frame <still> <scale>` gives 0% impure blocks.
2. `pixel_check.py video <mp4> <w> <h>` gives a whole-number scale and low in-block deviation.
3. The seam check passes (loops).
4. Look at a 1x crop and a zoomed crop of the characters yourself: no mixed pixel sizes, no smooth edges, no orphan colours, no off-hue pixels (e.g. green on skin), and every character still reads as what it is.

## In engines (if building a game)
- Godot: Default Texture Filter Nearest; Stretch Mode viewport with Scale Mode integer; Snap 2D Transforms and Vertices to Pixel on; import sprites Lossless, fonts with antialiasing None.
- Unity: sprites with Filter Mode Point, Compression None, mipmaps off, and the same Pixels Per Unit everywhere; a Pixel Perfect Camera at the base resolution; anti-aliasing off.
- Any engine: nearest filtering, no mipmaps, no lossy texture compression, integer scaling with black bars, camera and sprites snapped to whole pixels.
