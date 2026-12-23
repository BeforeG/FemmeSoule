# -*- coding: utf-8 -*-
"""Decode each Fam mp4 at low res; measure frame-to-frame motion, content keys,
and whether the clip is "smooth 24fps" or "keypose-held".
Also compare GIF key boundaries with mp4 content keys for name-matched pairs.
Output: research/assets/mp4_motion.json
"""
import json, os, subprocess, glob
import numpy as np

FFMPEG = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
MOV = r"C:\Users\ASUS\Desktop\FemmeSoule\export\FemmeSoule\movies\Content\Bacchus\Movie"
PROBE = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\_scripts\mp4_probe.json"
OUT = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\mp4_motion.json"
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

def main():
    probe = json.load(open(PROBE, encoding="utf-8"))
    out = {}
    for rel, info in probe.items():
        if "error" in info or not rel.startswith("Fam/"):
            continue
        arr = decode(info["path"])
        if arr is None:
            print("FAIL", rel); continue
        n = len(arr)
        # consecutive MAD
        consec = [round(float(np.abs(arr[i] - arr[i - 1]).mean()), 3) for i in range(1, n)]
        # motion per frame = diff to previous (0 for first)
        motion = [0.0] + consec
        # content keys: frame i starts new key if MAD to previous > 0.35 (empirical)
        keys = [0] + [i for i in range(1, n) if consec[i - 1] > 0.35]
        # also cluster by "static run"
        key_holds = []
        for a, b in zip(keys, keys[1:] + [n]):
            key_holds.append((a, b, b - a))
        out[rel] = {
            "frames": n, "fps": info["fps"], "duration_s": info["duration_s"],
            "consec_mad": consec,
            "mean_motion": round(float(np.mean(consec)) if consec else 0, 3),
            "max_motion": round(float(max(consec)) if consec else 0, 3),
            "n_content_keys": len(keys),
            "content_key_starts": keys,
            "key_holds": key_holds,
            "n_static_transitions": sum(1 for c in consec if c < 0.1),
            "n_strong_transitions": sum(1 for c in consec if c > 1.0),
        }
        print(f"{rel:52s} n={n:3d} keys={len(keys):3d} meanMAD={out[rel]['mean_motion']:6.3f} static={out[rel]['n_static_transitions']:3d} strong={out[rel]['n_strong_transitions']:3d}")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("WROTE", OUT, len(out))

if __name__ == "__main__":
    main()
