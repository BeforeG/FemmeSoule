# -*- coding: utf-8 -*-
"""Scan all 73 official GIFs: frame delays, total duration, size, transparency,
first/last pixel diff, loop extension, duplicate-frame / hold structure."""
import json, os, sys, glob, hashlib
from PIL import Image, ImageSequence
import numpy as np

GIF_DIR = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\GIF"
OUT = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\gif_scan_raw.json"

def frame_rgba(im):
    return np.asarray(im.convert("RGBA"), dtype=np.int16)

def scan(path):
    im = Image.open(path)
    d = {}
    d["file"] = os.path.basename(path)
    d["bytes"] = os.path.getsize(path)
    d["size"] = list(im.size)
    d["n_frames"] = getattr(im, "n_frames", 1)
    info = im.info or {}
    d["loop"] = info.get("loop", None)  # 0 = infinite
    d["bg_index"] = info.get("background", None)
    d["mode"] = im.mode
    d["transparency"] = info.get("transparency", None)
    d["palette_transparent_ratio"] = None
    frames = []
    delays = []
    hashes = []
    arrays = []
    for i, fr in enumerate(ImageSequence.Iterator(im)):
        dur = fr.info.get("duration", im.info.get("duration", 0)) or 0
        delays.append(int(dur))
        a = np.asarray(fr.convert("RGBA"), dtype=np.uint8)
        arrays.append(a)
        h = hashlib.md5(a.tobytes()).hexdigest()[:12]
        hashes.append(h)
        # alpha stats on the composited frame
        alpha = a[:, :, 3]
        n_trans = int((alpha < 8).sum())
        # bounding box of non-transparent content
        ys, xs = np.where(alpha >= 8)
        bbox = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None
        frames.append({"i": i, "delay_ms": int(dur), "hash": h,
                       "transparent_px": n_trans,
                       "content_bbox": bbox,
                       "mean_rgb": [round(float(v), 2) for v in a[:, :, :3].reshape(-1, 3).mean(axis=0)]})
    d["frames"] = frames
    d["unique_delays"] = sorted(set(delays))
    d["delays"] = delays
    d["total_ms"] = int(sum(delays))
    d["n_unique_frames"] = len(set(hashes))
    d["dup_free"] = (len(set(hashes)) == len(hashes))
    # longest run of identical consecutive frames
    runs = []
    if hashes:
        cur = 1
        for i in range(1, len(hashes)):
            if hashes[i] == hashes[i - 1]:
                cur += 1
            else:
                runs.append(cur); cur = 1
        runs.append(cur)
    d["hold_runs"] = runs
    d["max_hold"] = max(runs) if runs else 0
    # pixel diffs between consecutive and first-last
    def mad(a, b):
        if a.shape != b.shape:
            return None
        diff = np.abs(a.astype(np.int16) - b.astype(np.int16))
        return round(float(diff[:, :, :3].mean()), 3), round(float(diff[:, :, 3].mean()), 3)
    d["consec_mad"] = [mad(arrays[i - 1], arrays[i]) for i in range(1, len(arrays))]
    d["first_last_mad"] = mad(arrays[0], arrays[-1]) if arrays else None
    d["first_last_identical"] = (hashes[0] == hashes[-1]) if hashes else None
    # transparency presence over whole gif
    any_alpha = any((fr["transparent_px"] > 0) for fr in frames)
    d["has_transparency"] = bool(any_alpha)
    if frames:
        d["content_bbox_union"] = [
            min(f["content_bbox"][0] for f in frames if f["content_bbox"]),
            min(f["content_bbox"][1] for f in frames if f["content_bbox"]),
            max(f["content_bbox"][2] for f in frames if f["content_bbox"]),
            max(f["content_bbox"][3] for f in frames if f["content_bbox"]),
        ]
    # fps derived from median positive delay
    pos = [x for x in delays if x > 0]
    if pos:
        med = sorted(pos)[len(pos) // 2]
        d["median_delay_ms"] = med
        d["fps"] = round(1000.0 / med, 3)
    else:
        d["median_delay_ms"] = 0
        d["fps"] = None
    im.close()
    return d

def main():
    files = sorted(glob.glob(os.path.join(GIF_DIR, "*.gif")))
    out = {"gif_dir": GIF_DIR, "n": len(files), "items": []}
    for p in files:
        try:
            out["items"].append(scan(p))
            print("OK", os.path.basename(p))
        except Exception as e:
            print("FAIL", os.path.basename(p), repr(e))
            out["items"].append({"file": os.path.basename(p), "error": repr(e)})
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("WROTE", OUT, len(out["items"]))

if __name__ == "__main__":
    main()
