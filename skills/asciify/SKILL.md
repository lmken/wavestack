---
name: asciify
description: "Use this when you want to turn an existing photo, painting, or video into an ASCII-art look (colored glyphs, edge-aware characters, optional seamless loop) as a PNG or MP4, not when you want a still animated into a new video."
license: MIT
metadata:
  category: visuals
  version: "0.1.0"
---
# Asciify a photo or video

Renderer: `asciify`, a Remotion + three.js shader renderer driven by a command-line script, `asciify.mjs`. Run it from the renderer's project folder (the one holding `asciify.mjs` and its installed npm dependencies).

If you don't have the renderer, this skill still tells you what an ASCII-art result should look like and how to check it, but you'll need an equivalent renderer that supports the flags below.

## Steps
1. Put the source in its own work folder and never modify or delete the original.
2. Run `node asciify.mjs <input> <output.png|output.mp4> [flags]`.
   - Size: `--width`/`--height` (even numbers; default keeps input aspect, long side 1920; both set = cover-crop).
   - Look: `--cell 12` (smaller = more detail, use 6-8 for small figures), `--edge 0.7` (Sobel threshold for `/ \ | —`), `--color vivid|source|mono|green`, `--fg '#hex'` (mono), `--bg '#hex'` (default auto), `--sparse on|off`, `--bloom 0.6`.
   - Motion: `--wobble N` (default 0 on stills, 2.5 on video; loops exactly), `--seconds N` (animate a still or cap a video), `--frames N`, `--fps N`.
   - Loop: `--loop --loop-xfade 48` makes a seamless eased cross-fade loop with the cut at the calmest frame.
   - Audio is dropped unless `--keep-audio`. Quality: `--crf 16`.
3. For a long video, first render a single still (`.png` output) with the same flags and look at it before the full render.
4. Verify: `ffprobe` the result for size, fps, frame count, and pix_fmt yuv420p; pull a few frames with ffmpeg and look at them; for loops, compare first/last frames (PSNR) rather than trusting a reviewer's impression.

## Notes
- Rendering needs Node.js, the renderer's npm dependencies, Chrome or Chromium (for example at `/usr/bin/google-chrome`) with `--gl=angle` and concurrency 1; ffmpeg/ffprobe must be on PATH.
- Speed: about 4 s per still, about 9 s of wall time per second of 1080x1920 24 fps video.
- Vivid mode's red and ice-white boosts suit dark, red/white palettes; use `source` for other palettes.
- Bloom is coarse and can halo bright shapes; lower `--bloom` if thin bright shapes (like a crescent) go blobby.
