# -*- coding: utf-8 -*-
"""Per-clip framing analysis of Fam mp4 (chroma-key derived bbox):
Is the camera stable (fixed shot) or does it cut/zoom? How big is the character?
Output: research/assets/mp4_framing.json
"""
import json, os, subprocess
import numpy as np

FFMPEG = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
PROBE = os.path.join(ROOT, "research", "assets", "_scripts", "mp4_probe.json")
OUT = os.path.join(ROOT, "research", "assets", "mp4_framing.json")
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
            continue
        boxes = []
        for f in arr:
            r, g, b = f[:, :, 0], f[:, :, 1], f[:, :, 2]
            dist = np.sqrt((r) ** 2 + (g - 255.0) ** 2 + b ** 2)
            m = dist > 100
            ys, xs = np.where(m)
            if len(xs) < 50:
                boxes.append(None)
                continue
            boxes.append([xs.min(), ys.min(), xs.max(), ys.max()])
        valid = [b for b in boxes if b]
        if not valid:
            continue
        arrb = np.array(valid, dtype=float)
        cx = (arrb[:, 0] + arrb[:, 2]) / 2 / W
        cy = (arrb[:, 1] + arrb[:, 3]) / 2 / H
        w = (arrb[:, 2] - arrb[:, 0]) / W
        h = (arrb[:, 3] - arrb[:, 1]) / H
        # jumps = frames where bbox center moves > 0.03 or size changes > 0.08
        jumps = 0
        for i in range(1, len(valid)):
            if (abs(cx[i] - cx[i - 1]) > 0.03 or abs(cy[i] - cy[i - 1]) > 0.03
                    or abs(w[i] - w[i - 1]) > 0.08 or abs(h[i] - h[i - 1]) > 0.08):
                jumps += 1
        out[rel.replace("Fam/", "").replace("STANDBY_A_TYPEA_20261014/", "")] = {
            "frames": len(arr),
            "bbox_center_x_mean": round(float(cx.mean()), 3),
            "bbox_center_y_mean": round(float(cy.mean()), 3),
            "bbox_w_mean": round(float(w.mean()), 3),
            "bbox_h_mean": round(float(h.mean()), 3),
            "bbox_w_min": round(float(w.min()), 3),
            "bbox_w_max": round(float(w.max()), 3),
            "bbox_h_min": round(float(h.min()), 3),
            "bbox_h_max": round(float(h.max()), 3),
            "center_x_std": round(float(cx.std()), 4),
            "size_std": round(float((w * h).std()), 4),
            "cuts": jumps,
        }
        o = out[rel.replace("Fam/", "").replace("STANDBY_A_TYPEA_20261014/", "")]
        print(f"{list(out)[-1]:48s} {o['frames']:4d}f  cx={o['bbox_center_x_mean']:.2f} cy={o['bbox_center_y_mean']:.2f} "
              f"w={o['bbox_w_mean']:.2f} h={o['bbox_h_mean']:.2f} rangeW=[{o['bbox_w_min']:.2f},{o['bbox_w_max']:.2f}] cuts={o['cuts']}")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("WROTE", OUT, len(out))

if __name__ == "__main__":
    main()
