# -*- coding: utf-8 -*-
"""Align each FemmeSoule GIF to the game's Fam mp4 clips using masked pixel MAD.
Backgrounds differ (GIF white, MP4 green) so compare only inside the MP4 character mask.
Output: research/assets/gif_mp4_match.json
"""
import json, os, subprocess, glob
import numpy as np
from PIL import Image, ImageSequence

FFMPEG = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
GIF_DIR = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\GIF"
MOV = r"C:\Users\ASUS\Desktop\FemmeSoule\export\FemmeSoule\movies\Content\Bacchus\Movie"
PROBE = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\_scripts\mp4_probe.json"
RHY = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\gif_rhythm.json"
OUT = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\gif_mp4_match.json"
W, H = 320, 180

def decode(path):
    cmd = [FFMPEG, "-v", "error", "-i", path, "-vf", f"scale={W}:{H}:flags=area",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        return None
    buf = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(buf) // (W * H * 3)
    return buf[:n * W * H * 3].reshape(n, H, W, 3).astype(np.int16)

def green_mask(frame):
    r, g, b = frame[:, :, 0].astype(np.int16), frame[:, :, 1].astype(np.int16), frame[:, :, 2].astype(np.int16)
    dist = np.sqrt((r - 0) ** 2 + (g - 255) ** 2 + (b - 0) ** 2)
    m = dist > 90
    # erode 2px (min of 4-neighbour shifts)
    m2 = m.copy()
    m2[1:, :] &= m[:-1, :]; m2[:-1, :] &= m[1:, :]
    m2[:, 1:] &= m[:, :-1]; m2[:, :-1] &= m[:, 1:]
    m2[1:, :] &= m[:-1, :]; m2[:-1, :] &= m[1:, :]
    m2[:, 1:] &= m[:, :-1]; m2[:, :-1] &= m[:, 1:]
    return m2

def gif_frames(path):
    im = Image.open(path)
    out = []
    for fr in ImageSequence.Iterator(im):
        out.append(np.asarray(fr.convert("RGB").resize((W, H), Image.BILINEAR), dtype=np.int16))
    im.close()
    return out

def masked_mad(a, b, mask):
    if mask.sum() < 200:
        return None
    d = np.abs(a[mask] - b[mask]).mean()
    return float(d)

def main():
    probe = json.load(open(PROBE, encoding="utf-8"))
    rhy = {it["file"]: it for it in json.load(open(RHY, encoding="utf-8"))["items"]}
    fam = {}
    for rel, info in probe.items():
        if "error" in info or not rel.startswith("Fam/"):
            continue
        arr = decode(info["path"])
        if arr is not None:
            fam[rel] = arr
    print("decoded", len(fam), "fam clips")
    results = {}
    gifs = sorted(f for f in os.listdir(GIF_DIR) if f.startswith("FemmeSoule_") and f.endswith(".gif"))
    for gname in gifs:
        r = rhy[gname]
        gframes = gif_frames(os.path.join(GIF_DIR, gname))
        gn = len(gframes)
        gms = r["total_ms"]
        cands = []
        for rel, arr in fam.items():
            mn = len(arr)
            dur = len(arr) * 1000.0 / 24.0
            if abs(mn - gn) <= max(8, int(0.3 * gn)) or abs(dur - gms) <= 500:
                cands.append(rel)
        scored = []
        n_sample = min(14, gn)
        idxs = sorted(set(int(round((gn - 1) * k / (n_sample - 1))) for k in range(n_sample)))
        for rel in cands:
            arr = fam[rel]
            mn = len(arr)
            scores = []
            for i in idxs:
                j = int(round(i * (mn - 1) / max(gn - 1, 1)))
                mask = green_mask(arr[j])
                mm = masked_mad(gframes[i], arr[j], mask)
                if mm is not None:
                    scores.append(mm)
            if scores:
                scored.append((round(float(np.mean(scores)), 2), rel, mn, round(float(np.std(scores)), 2)))
        scored.sort()
        results[gname] = {
            "gif_frames": gn, "gif_ms": gms, "gif_keys": r["n_keys"],
            "top_matches": [{"mp4": s[1].replace("Fam/", "").replace("STANDBY_A_TYPEA_20261014/", ""),
                             "mp4_frames": s[2], "mad": s[0], "mad_std": s[3]} for s in scored[:4]],
        }
        top = scored[0] if scored else None
        print(f"{gname:42s} n={gn:3d} -> {top}")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print("WROTE", OUT)

if __name__ == "__main__":
    main()
