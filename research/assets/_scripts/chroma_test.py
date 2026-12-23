# -*- coding: utf-8 -*-
"""Green-screen chroma-key quality test on 2 Fam mp4 clips.
Output: research/assets/preview/chromakey_test.png (+ printed metrics)
"""
import json, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
FFMPEG = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
MOV = os.path.join(ROOT, "export", "FemmeSoule", "movies", "Content", "Bacchus", "Movie")
PREV = os.path.join(ROOT, "research", "assets", "preview")
WORK = os.path.join(ROOT, "research", "assets", "_work", "key")
F_EN = r"C:\Windows\Fonts\arial.ttf"
F_ENB = r"C:\Windows\Fonts\arialbd.ttf"

CASES = [
    ("STANDBY_A_TYPEA_20261014/T_FAM_STANDBY_A_TYPEA_01/T_FAM_STANDBY_A_TYPEA_01.mp4", 24, "standby (soft hair edges)"),
    ("T_FAM_DRINK_A_TYPEC_02.mp4", 60, "drink C2 (fast motion / glass)"),
    ("T_FAM_PUKE_A_06.mp4", 70, "puke 06 (spray effect)"),
]

def key_frame(path, fr, out):
    sim, blend = 0.12, 0.04
    cmd = [FFMPEG, "-v", "error", "-y", "-i", path,
           "-vf", f"select='eq(n\\,{fr})',chromakey=0x00FF00:{sim}:{blend},format=rgba",
           "-frames:v", "1", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0

def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(PREV, exist_ok=True)
    panels = []
    metrics = {}
    for rel, fr, label in CASES:
        p = os.path.join(MOV, "Fam", rel)
        base = os.path.basename(rel)[:-4]
        out = os.path.join(WORK, base + f"_f{fr}_key.png")
        ok = key_frame(p, fr, out)
        im = Image.open(out).convert("RGBA")
        a = np.asarray(im)
        alpha = a[:, :, 3]
        n = alpha.size
        zero = (alpha == 0).sum() / n
        full = (alpha == 255).sum() / n
        part = ((alpha > 0) & (alpha < 255)).sum() / n
        # green residue on soft edges: alpha>10 but G notably above R,B
        rgb = a[:, :, :3].astype(np.int16)
        soft = (alpha > 10) & (alpha < 245)
        greenish = (rgb[:, :, 1] - np.maximum(rgb[:, :, 0], rgb[:, :, 2])) > 25
        spill = (soft & greenish).sum() / max(soft.sum(), 1)
        metrics[base] = {"alpha0_pct": round(zero * 100, 2), "alpha255_pct": round(full * 100, 2),
                         "alpha_partial_pct": round(part * 100, 2), "soft_edge_green_spill_pct": round(spill * 100, 2)}
        print(base, metrics[base])
        # checkerboard 12px
        W, H = im.size
        cb = np.zeros((H, W, 3), dtype=np.uint8)
        yy, xx = np.mgrid[0:H, 0:W]
        checker = (((yy // 24) + (xx // 24)) % 2).astype(np.uint8)
        cb[checker == 0] = (205, 205, 205)
        cb[checker == 1] = (150, 150, 150)
        rgb_arr = np.asarray(im.convert("RGB"), dtype=np.uint8).astype(np.float32)
        al = (alpha.astype(np.float32) / 255.0)[:, :, None]
        comp = (rgb_arr * al + cb * (1 - al)).astype(np.uint8)
        panels.append((base, label, Image.fromarray(comp), im))
    # compose panel: for each case, full keyed+checker at 1280x720 downscaled to 640x360, plus hair-edge crop 3x
    PW = 640
    sheet = Image.new("RGB", (PW * 3 + 40, 120 + 3 * (360 + 70)), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(F_ENB, 18)
    f = ImageFont.truetype(F_EN, 13)
    d.text((12, 10), "chromakey 0x00FF00 (similarity 0.12 / blend 0.04) -> checkerboard composite", font=f_t, fill=(255, 240, 160))
    y = 48
    for n, (base, label, comp, im) in enumerate(panels):
        x = 12
        sheet.paste(comp.resize((PW, 360), Image.LANCZOS), (x, y))
        d.text((x, y - 18), f"{base}  ({label})", font=f, fill=(190, 220, 255))
        # alpha edge zoom: crop around hair (assume center-top hair) from keyed image
        W, H = im.size
        crop = im.crop((int(W * 0.30), int(H * 0.10), int(W * 0.55), int(H * 0.40)))
        # composite on magenta to expose fringe
        arr = np.asarray(crop)
        al = arr[:, :, 3:4].astype(np.float32) / 255.0
        mag = np.zeros_like(arr[:, :, :3], dtype=np.uint8); mag[:, :, 0] = 255; mag[:, :, 2] = 255
        zc = (arr[:, :, :3].astype(np.float32) * al + mag * (1 - al)).astype(np.uint8)
        z = Image.fromarray(zc).resize((PW, 360), Image.NEAREST)
        sheet.paste(z, (PW + 20, y))
        d.text((PW + 20, y - 18), "hair edge on magenta (fringe check)", font=f, fill=(190, 220, 255))
        # green residue map
        rgb = arr[:, :, :3].astype(np.int16)
        gres = np.clip((rgb[:, :, 1] - np.maximum(rgb[:, :, 0], rgb[:, :, 2])) * 4, 0, 255).astype(np.uint8)
        Image.fromarray(gres).resize((PW, 360), Image.NEAREST).save(os.path.join(WORK, base + "_greenresidue.png"))
        y += 360 + 70
    sheet.save(os.path.join(PREV, "chromakey_test.png"))
    print("WROTE", os.path.join(PREV, "chromakey_test.png"), sheet.size)
    json.dump(metrics, open(os.path.join(WORK, "chromakey_metrics.json"), "w"), indent=1)

if __name__ == "__main__":
    main()
