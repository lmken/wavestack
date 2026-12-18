---
name: hdr-video-glow
description: "Use this when you want an ordinary (SDR) video or still image, such as art or a profile picture, to glow brighter than the app UI on iPhones and X, as HLG HDR video or an Ultra HDR gain-map JPEG / PQ HEIC for images."
license: MIT
metadata:
  category: visuals
  version: "0.1.0"
---
# HDR glow (SDR → HDR for iPhone / X): videos and still images

Why it works: HDR-tagged media makes HDR phones drive highlights above UI white (up to the panel's HDR peak, ~1600 nits on recent iPhones). X's UI stays at normal white, so the media looks like it glows. Android and SDR screens just see a normal file, so HDR is a bonus on top of good art, never the point.

The rules that keep it from looking cheap:
- Do a real colour conversion (BT.709 → BT.2020 in linear light), not a tag swap.
- SDR diffuse white maps to HLG 75% (reference white, 203 nits), so skin and mid-tones keep their brightness.
- Push only naturally bright things (sky, clouds, sun, lamps) toward HLG 90–100%. Aim for 5–10% of pixels above 75%, never above 100%.
- Small saturation lift, slightly deeper shadows.
- Measure from the raw Y plane, never via a gray conversion (that stretches range).

## Video steps
1. Check the source: `ffprobe -v error -show_streams -of json in.mp4`. It should be SDR BT.709. If it's already HLG or PQ (phone HDR footage), stop: it's already HDR.
2. Save the `hdrify.py` source below as `hdrify.py` in your work folder, if it isn't there already. It needs python3, numpy, and ffmpeg/ffprobe with libx265 and libx264.
3. Run it: `python3 hdrify.py in.mp4 --out out_hdr.mp4`. Useful options:
   - `--strength 1.0` sets how far highlights are pushed (0 means a plain conversion, with white at 75%).
   - `--knee 0.8` is the SDR brightness where the push starts. Lower it to glow more of the frame.
   - `--max-area 10` sets the most of the frame (%) that can glow. The knee adapts per frame, so white UI or text never floods the screen.
   - `--sat 1.08` and `--shadows 0.05` set the grade.
   - `--crf 18` and `--preset medium` set encoder quality and speed. `--duration N` processes only the first N seconds, for quick tests.
4. Read the JSON report it prints:
   - `tags_ok` must be true: 10-bit, `arib-std-b67`, `bt2020`, `bt2020nc` and `hvc1`.
   - `pct_above_75` should be about 5–10. If it's lower, the clip may have no real highlights. Lowering the knee won't fake them, and you shouldn't try.
   - Look at `*_heatmap.png`: yellow is above 75%, orange is above 90%. Only sky, sun and lights should be coloured. Skin, faces and text must not be.
5. Deliver `out_hdr.mp4` with the `*_sdr.mp4` comparison copy and the heatmap. Say it hasn't been seen on an HDR screen until someone checks it on an iPhone. Upload from the iPhone X app without editing or trimming it in X.

## Still images (Ultra HDR gain-map JPEG)
An Ultra HDR JPEG is a normal SDR JPEG plus a hidden gain map that tells HDR screens how much to brighten each pixel. Build it with libultrahdr's `ultrahdr_app` from an SDR base and a gain-map image you paint yourself.

**Write BOTH metadata flavours, or iPhone shows nothing.** The JPEG must carry the Adobe/Google XMP `hdrgm` fields (hdrgm:Version 1.0, GainMapMax, HDRCapacityMax, plus the GContainer directory) AND the ISO 21496-1 APP2 block, with MPF pointing at the gain-map image. A file with only the ISO block decoded fine but showed no glow in iPhone Photos. libultrahdr builds may have XMP writing off by default: rebuild or flag it on, then verify with `exiftool -a -G1 file.jpg` that `hdrgm` fields appear in the primary image XMP and the ISO block is present. Sanity-check values: GainMapMax = log2(max boost) (3× → 1.585), HDRCapacityMax ≥ that, offsets 1/64, base rendition SDR.

**Also deliver a PQ fallback:** a 10-bit HEIC tagged BT.2020 primaries, PQ (smpte2084) transfer, BT.2020 matrix, with the same look (SDR white ≈ 203 nits, highlights up to the max boost). iPhone Photos reliably shows HDR HEIC. X needs the JPEG, though. AVIF works too, but check that the container (not just the AV1 bitstream) carries the colour tags; exiftool showing "Unspecified" means iOS may ignore it.

Painting the gain map:
- The gain is one luminance channel, so it can't shift hue. If skin looks brown or muddy on HDR, it's simultaneous contrast: the face sits near 1× while neighbours hit 3–4×. Keep faces and skin within ~70–80% of the strongest neighbouring gain (e.g. skin 2.3× next to hair 2.5× and a 3× max), or lower the neighbours.
- Glow the focal point the most (eyes, light sources, whites). Leave darks and black backgrounds at 1×.
- Pixel art: a hard per-cell map aligned to the pixel grid, upscaled nearest-neighbour, no blur. Painterly art or photos: a feathered map with a slight blur to avoid halos.
- Max boost around 3× is plenty for an avatar; 4–6× on large areas looks harsh.
- Check with a heatmap of the gain map and a simulated HDR preview (linear SDR × gain ÷ max gain, back to sRGB) before delivering.

Testing and delivery:
- In-app chat viewers and Messages may not show HDR or may strip the gain map. Test in iPhone Photos after moving the file with AirDrop or the Files app, with screen brightness not at minimum.
- On X, upload the JPEG from the iPhone app without cropping or editing in X's editor (that re-encodes and strips the glow). Per third-party reports, X shows gain-map HDR on iOS and web, not Android.

## Known limits
- Video is slow: about 15–20 s of processing per second of 1080p60 (single-threaded numpy). Use `--duration` for tests.
- x265 can overshoot slightly past code 940 at sharp edges, mostly on UI or text clips. If that matters, lower the CRF or reduce `--strength`.
- Untagged input is assumed to be BT.709 limited range.
- Audio is stream-copied, and the encode fails on codecs an MP4 can't hold. Transcode the audio to AAC first if it does.

## hdrify.py source
```python
#!/usr/bin/env python3
"""hdrify.py - SDR BT.709 video -> HLG HDR (HEVC 10-bit, BT.2020, hvc1) for iPhone/X.
Usage: python3 hdrify.py in.mp4 --out out_hdr.mp4 [--strength 1.0] [--knee 0.8] [--sat 1.08] [--shadows 0.05]
"""
import argparse, json, os, subprocess, sys, time
import numpy as np

A, B = 0.17883277, 0.28466892
C = 0.5 - A * np.log(4 * A)

def hlg_oetf(E):
    E = np.clip(E, 0, 1)
    return np.where(E <= 1 / 12, np.sqrt(3 * E), A * np.log(np.maximum(12 * E - B, 1e-9)) + C)

def hlg_inv(Ep):
    return (np.exp((Ep - C) / A) + B) / 12 if Ep > 0.5 else Ep * Ep / 3

E_REF = hlg_inv(0.75)  # scene-linear for HLG reference white
M709_2020 = np.array([[0.627404, 0.329283, 0.043313],
                      [0.069097, 0.919540, 0.011362],
                      [0.016391, 0.088013, 0.895595]], np.float32)
KR, KB = 0.2627, 0.0593; KG = 1 - KR - KB

def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)["streams"]

def process(rgb, a):
    V = rgb
    if a.shadows > 0:
        V = V * (1 - a.shadows * (1 - V) ** 3)
    luma = 0.2126 * V[..., 0] + 0.7152 * V[..., 1] + 0.0722 * V[..., 2]
    L = V ** 2.4
    L = L @ M709_2020.T
    if a.sat != 1:
        Y = (L @ np.array([KR, KG, KB], np.float32))[..., None]
        L = np.maximum(Y + a.sat * (L - Y), 0)
    E = L * E_REF
    if a.strength > 0:
        k = getattr(a, "_knee", a.knee)
        if k >= 0.995: k = None
        t = np.clip((luma - k) / (1 - k), 0, 1) if k is not None else np.zeros_like(luma)
        w = t * t * (3 - 2 * t)
        gain = 1 + (1 / E_REF - 1) * a.strength * w
        mx = np.maximum(E.max(-1), 1e-6)
        gain = np.minimum(gain, np.maximum(1.0, 1.0 / mx))
        E = E * gain[..., None]
    Ep = hlg_oetf(E).astype(np.float32)
    Yp = Ep @ np.array([KR, KG, KB], np.float32)
    Cb = (Ep[..., 2] - Yp) / (2 * (1 - KB)); Cr = (Ep[..., 0] - Yp) / (2 * (1 - KR))
    sub = lambda P: P.reshape(P.shape[0] // 2, 2, P.shape[1] // 2, 2).mean((1, 3))
    q = lambda x, lo, hi: np.clip(np.rint(x), lo, hi).astype("<u2")
    return q(64 + 876 * Yp, 64, 940), q(512 + 896 * sub(Cb), 64, 960), q(512 + 896 * sub(Cr), 64, 960)

def check(out, w, h, heat_png, step):
    s = [x for x in probe(out) if x["codec_type"] == "video"][0]
    tags = {k: s.get(k) for k in ("codec_name", "codec_tag_string", "pix_fmt", "color_transfer",
                                  "color_primaries", "color_space", "color_range")}
    ok = (s.get("pix_fmt") == "yuv420p10le" and s.get("color_transfer") == "arib-std-b67"
          and s.get("color_primaries") == "bt2020" and s.get("color_space") == "bt2020nc"
          and s.get("codec_tag_string") == "hvc1")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", out, "-f", "rawvideo", "-pix_fmt",
                          "yuv420p10le", "-"], stdout=subprocess.PIPE)
    fsz = w * h * 3 // 2 * 2; c75 = c90 = tot = 0; ymax = 0; best = (-1, None, -1); i = 0
    t75, t90 = 64 + 0.75 * 876, 64 + 0.90 * 876
    while True:
        buf = p.stdout.read(fsz)
        if len(buf) < fsz: break
        if i % step == 0:
            Y = np.frombuffer(buf, "<u2", w * h).reshape(h, w)
            a75 = int((Y > t75).sum()); c75 += a75; c90 += int((Y > t90).sum()); tot += Y.size
            ymax = max(ymax, int(Y.max()))
            if a75 > best[0]: best = (a75, Y.copy(), i)
        i += 1
    p.wait()
    Y = best[1]
    if Y is not None:
        g = np.clip((Y.astype(np.float32) - 64) / 876, 0, 1) * 160
        img = np.repeat(g[..., None], 3, -1)
        img[Y > t75] = (255, 230, 0); img[Y > t90] = (255, 120, 0)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                        f"{w}x{h}", "-i", "-", "-frames:v", "1", heat_png],
                       input=img.astype(np.uint8).tobytes(), check=True)
    return dict(tags=tags, tags_ok=ok, frames_checked=tot // (w * h),
                pct_above_75=100 * c75 / max(tot, 1), pct_above_90=100 * c90 / max(tot, 1),
                max_Y_code=ymax, max_signal=(ymax - 64) / 876, heatmap_frame=best[2])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input"); ap.add_argument("--out", required=True)
    ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--knee", type=float, default=0.8)
    ap.add_argument("--sat", type=float, default=1.08)
    ap.add_argument("--shadows", type=float, default=0.05)
    ap.add_argument("--max-area", type=float, default=10.0)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--no-sdr", action="store_true")
    ap.add_argument("--check-step", type=int, default=5)
    a = ap.parse_args()
    st = probe(a.input); v = [s for s in st if s["codec_type"] == "video"][0]
    has_audio = any(s["codec_type"] == "audio" for s in st)
    w, h = int(v["width"]) // 2 * 2, int(v["height"]) // 2 * 2
    fps = v.get("avg_frame_rate") or v["r_frame_rate"]
    rng = "pc" if v.get("color_range") == "pc" else "tv"
    if v.get("color_transfer") not in (None, "bt709", "unknown", "smpte170m", "iec61966-2-1"):
        print(f"WARNING: input transfer is {v.get('color_transfer')}, treating as BT.709 SDR", file=sys.stderr)
    dur = ["-t", str(a.duration)] if a.duration else []
    dec = subprocess.Popen(["ffmpeg", "-v", "error", *dur, "-i", a.input, "-map", "0:v:0", "-vf",
        f"crop={w}:{h}:0:0,scale=in_color_matrix=bt709:in_range={rng}:out_range=pc:flags=accurate_rnd+full_chroma_int",
        "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], stdout=subprocess.PIPE)
    x265 = "colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc:range=limited:hdr10=0:repeat-headers=1:log-level=error"
    enc_cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-s", f"{w}x{h}",
               "-r", fps, "-color_range", "tv", "-color_primaries", "bt2020", "-color_trc", "arib-std-b67",
               "-colorspace", "bt2020nc", "-i", "-", *dur, "-i", a.input, "-map", "0:v", "-map", "1:a:0?",
               "-c:v", "libx265", "-preset", a.preset, "-crf", str(a.crf), "-pix_fmt", "yuv420p10le",
               "-profile:v", "main10", "-x265-params", x265, "-tag:v", "hvc1",
               "-color_range", "tv", "-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc",
               "-c:a", "copy", "-movflags", "+faststart", "-shortest", a.out]
    enc = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE)
    fsz = w * h * 6; n = 0; t0 = time.time()
    while True:
        buf = dec.stdout.read(fsz)
        if len(buf) < fsz: break
        rgb = np.frombuffer(buf, "<u2").reshape(h, w, 3).astype(np.float32) / 65535
        if a.max_area > 0:
            lum = rgb[::4, ::4] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
            kf = max(a.knee, float(np.quantile(lum, 1 - a.max_area / 100)) + 0.01)
            a._knee = kf if n == 0 else 0.9 * a._knee + 0.1 * kf
        for pl in process(rgb, a): enc.stdin.write(pl.tobytes())
        n += 1
    enc.stdin.close(); dec.wait(); rc = enc.wait()
    if rc and has_audio:
        sys.exit("encode failed (if audio copy fails, transcode audio to AAC first)")
    el = time.time() - t0
    base = os.path.splitext(a.out)[0]
    if not a.no_sdr:
        subprocess.run(["ffmpeg", "-v", "error", "-y", *dur, "-i", a.input, "-vf", f"crop={w}:{h}:0:0",
                        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                        "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-movflags", "+faststart",
                        base + "_sdr.mp4"], check=True)
    r = check(a.out, w, h, base + "_heatmap.png", a.check_step)
    fnum, fden = map(float, fps.split("/"))
    r.update(frames=n, video_seconds=n * fden / fnum, process_seconds=round(el, 1),
             sec_per_video_sec=round(el / max(n * fden / fnum, 1e-9), 2), E_ref=float(E_REF),
             out=a.out, heatmap=base + "_heatmap.png", sdr=None if a.no_sdr else base + "_sdr.mp4")
    print(json.dumps(r, indent=2))
    if not r["tags_ok"]: sys.exit("TAG CHECK FAILED")
    if not (5 <= r["pct_above_75"] <= 10):
        print(f"NOTE: {r['pct_above_75']:.1f}% above 75% (target 5-10). Adjust --knee/--strength.", file=sys.stderr)

if __name__ == "__main__":
    main()
```
