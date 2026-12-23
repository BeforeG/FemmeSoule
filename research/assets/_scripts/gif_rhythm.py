# -*- coding: utf-8 -*-
"""Derive per-GIF animation rhythm from gif_scan_raw.json:
key poses (dedup runs), hold durations, transition timestamps, key-level motion,
loop feasibility (last->first vs consecutive), effective fps.
Output: research/assets/gif_rhythm.json
"""
import json, os
import numpy as np
from PIL import Image, ImageSequence

RAW = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\gif_scan_raw.json"
OUT = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\gif_rhythm.json"
GIF_DIR = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\GIF"

def load_frames(path):
    im = Image.open(path)
    arrs = []
    for fr in ImageSequence.Iterator(im):
        arrs.append(np.asarray(fr.convert("RGB"), dtype=np.uint8))
    im.close()
    return arrs

def mad(a, b):
    return float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())

def main():
    raw = json.load(open(RAW, encoding="utf-8"))
    out = {"items": []}
    for it in raw["items"]:
        if "error" in it:
            out["items"].append(it)
            continue
        name = it["file"]
        hashes = [f["hash"] for f in it["frames"]]
        delays = it["delays"]
        # key segmentation
        keys = []
        cur = {"key": 0, "hash": hashes[0], "start": 0, "end": 0, "dur_ms": delays[0]}
        for i in range(1, len(hashes)):
            if hashes[i] == cur["hash"]:
                cur["end"] = i
                cur["dur_ms"] += delays[i]
            else:
                cur["end"] = i - 1
                keys.append(cur)
                cur = {"key": len(keys), "hash": hashes[i], "start": i, "end": i, "dur_ms": delays[i]}
        keys.append(cur)
        # transition timestamps
        t = 0
        for k in keys:
            k["t_start_ms"] = t
            t += k["dur_ms"]
        # load frames for key-level diff
        arrs = load_frames(os.path.join(GIF_DIR, name))
        kdiffs = []
        for i in range(1, len(keys)):
            kdiffs.append(round(mad(arrs[keys[i - 1]["start"]], arrs[keys[i]["start"]]), 2))
        loop_mad = round(mad(arrs[keys[-1]["start"]], arrs[keys[0]["start"]]), 2)
        # consecutive-frame motion of every GIF frame (peak detection)
        consec = [round(np.abs(arrs[i].astype(np.int16) - arrs[i - 1].astype(np.int16)).mean(), 2)
                  for i in range(1, len(arrs))]
        total_ms = int(sum(delays))
        n = len(delays)
        # effective fps: n / total_ms
        eff_fps = round(n / total_ms * 1000, 2) if total_ms else None
        # "shot" structure: is it one continuous action (monotonic pose trajectory) or a loop?
        first_last = it["first_last_mad"][0] if it.get("first_last_mad") else None
        item = {
            "file": name,
            "size": it["size"],
            "n_frames": n,
            "total_ms": total_ms,
            "eff_fps": eff_fps,
            "n_keys": len(keys),
            "keys": [{k: v for k, v in kk.items() if k != "hash"} for kk in keys],
            "key_diffs": kdiffs,
            "loop_mad_first_last_frame": first_last,
            "loop_mad_lastkey_firstkey": loop_mad,
            "consec_mad": consec,
            "has_transparency": it["has_transparency"],
            "loop_flag": it.get("loop"),
        }
        out["items"].append(item)
        print(f"{name:42s} n={n:3d} {total_ms:5d}ms eff={eff_fps:5.2f}fps keys={len(keys):2d} "
              f"holds={[k['dur_ms'] for k in keys][:10]} loopmad={loop_mad:6.2f} fl={first_last}")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("WROTE", OUT)

if __name__ == "__main__":
    main()
