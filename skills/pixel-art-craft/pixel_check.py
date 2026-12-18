#!/usr/bin/env python3
"""Pixel-art integrity checks.
  grid  <img>           estimate the real pixel size of a source image (fake-pixel detector)
  frame <img> <scale>   verify an upscaled still is clean scale x scale blocks
  video <mp4> <w> <h>   verify output size is a whole-number multiple of native w x h, and sample frames
"""
import sys, subprocess, json
import numpy as np
from PIL import Image

def grid(path):
    full = np.asarray(Image.open(path).convert("RGB"))
    H, W = full.shape[:2]
    a = full[max(0,H//2-300):H//2+300, max(0,W//2-300):W//2+300].astype(np.float32)  # centre crop for speed
    best = []
    for s in range(1, 33):
        h, w = (a.shape[0]//s)*s, (a.shape[1]//s)*s
        if h < s*8 or w < s*8: break
        best_off = None
        for oy in range(s):
            for ox in range(s):
                b = a[oy:oy+((a.shape[0]-oy)//s)*s, ox:ox+((a.shape[1]-ox)//s)*s]
                blk = b.reshape(b.shape[0]//s, s, b.shape[1]//s, s, 3)
                err = np.abs(blk - blk.mean(axis=(1,3), keepdims=True)).mean()
                if best_off is None or err < best_off[0]: best_off = (err, ox, oy)
            if s > 8 or best_off[0] < 0.5: break
        best.append((s, *best_off))
        if s >= 24: break
    for s, err, ox, oy in best:
        print(f"block {s:2d}px  offset ({ox},{oy})  in-block error {err:6.2f}")
    print("unique colours:", len(np.unique(full.reshape(-1,3), axis=0)))
    clean = [b for b in best if b[1] < 0.5]
    if clean and clean[-1][0] > 1:
        s, _, ox, oy = clean[-1]
        print(f"VERDICT: clean pixel grid, true pixel = {s}px at offset ({ox},{oy}); native size ~ {W//s}x{H//s}")
    else:
        print("VERDICT: no clean grid (fake or mixed pixels). Pick the native size you want, downscale with BOX/area, then re-quantize to a palette.")

def frame(path, scale):
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    h, w = a.shape[:2]
    ok = h % scale == 0 and w % scale == 0
    blk = a[:h//scale*scale, :w//scale*scale].reshape(h//scale, scale, w//scale, scale, 3)
    bad = (np.abs(blk - blk[:, :1, :, :1]).max(axis=(1,3,4)) > 0).mean()
    native = blk[:, 0, :, 0].reshape(-1, 3)
    print(f"size {w}x{h} divisible by {scale}: {ok}; impure blocks: {bad*100:.2f}%; native colours: {len(np.unique(native, axis=0))}")
    return ok and bad == 0

def video(path, nw, nh):
    p = json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,nb_frames,r_frame_rate","-of","json",path]))["streams"][0]
    w, h = p["width"], p["height"]
    sx, sy = w/nw, h/nh
    print(f"video {w}x{h}, native {nw}x{nh}, scale {sx}x{sy}, frames {p.get('nb_frames')}, fps {p['r_frame_rate']}")
    if sx != sy or sx != int(sx): print("FAIL: not a whole-number scale"); return False
    s = int(sx)
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",path,"-vf","select='not(mod(n\\,47))'","-vsync","0","-f","rawvideo","-pix_fmt","rgb24","-"])
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(int)
    for i, f in enumerate(fr):
        blk = f.reshape(h//s, s, w//s, s, 3)
        dev = np.abs(blk - blk.mean(axis=(1,3), keepdims=True)).mean()
        print(f"sample {i}: mean in-block deviation {dev:.2f} (under ~2 is codec noise; higher means smoothing/subpixel art)")
    return True

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "grid": grid(sys.argv[2])
    elif c == "frame": sys.exit(0 if frame(sys.argv[2], int(sys.argv[3])) else 1)
    elif c == "video": video(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
