# -*- coding: utf-8 -*-
"""Sprite (PaperFlipbook frame) analysis:
1. coverage: flipbook -> unique sprite refs -> local PNG present/missing
2. compositing test: flipbook frames (BACK+FRONT) vs official GIF frame (flattened white)
3. mouth overlay test: standby frame + mouth table coords
4. preview sheets
"""
import json, os, glob, collections
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageSequence

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
SPR = os.path.join(ROOT, "export", "FemmeSoule", "sprites")
AM = os.path.join(ROOT, "export", "FemmeSoule", "asset_map")
PREV = os.path.join(ROOT, "research", "assets", "preview")
GIF_DIR = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\GIF"
F_EN = r"C:\Windows\Fonts\arial.ttf"
F_ENB = r"C:\Windows\Fonts\arialbd.ttf"

def load_index():
    idx = {}
    for p in glob.glob(os.path.join(SPR, "Texture", "**", "*.png"), recursive=True):
        idx[os.path.basename(p)[:-4]] = p
    return idx

def norm(base):
    """'T_X_0001_Sprite' -> local stem 'T_X_0001'; handle 2K variant refs."""
    if base.endswith("_Sprite"):
        base = base[:-len("_Sprite")]
    return base

def main():
    os.makedirs(PREV, exist_ok=True)
    idx = load_index()
    fb = json.load(open(os.path.join(AM, "flipbooks.json"), encoding="utf-8"))
    report = {}
    for name, d in fb.items():
        refs = []
        for k in d["keys"]:
            base = norm(k["sprite"].split("/")[-1].split(".")[0])
            refs.append(base)
        uniq = list(dict.fromkeys(refs))
        present = [u for u in uniq if u in idx]
        missing = [u for u in uniq if u not in idx]
        sizes = collections.Counter()
        for u in present:
            with Image.open(idx[u]) as im:
                sizes[tuple(im.size)] += 1
        report[name] = {
            "fps": d["fps"], "total_frames": d["totalFrames"],
            "unique_sprites": len(uniq), "local_present": len(present),
            "missing": missing, "sizes": {"x".join(map(str, k)): v for k, v in sizes.items()},
            "hold_runs": [k["frameRun"] for k in d["keys"]],
        }
        print(f"{name:36s} frames={d['totalFrames']:3d} keys={len(uniq):2d} local={len(present):2d} miss={len(missing)} sizes={report[name]['sizes']}")
    # local PNGs not referenced by any flipbook?
    all_refs = set()
    for d in fb.values():
        for k in d["keys"]:
            all_refs.add(norm(k["sprite"].split("/")[-1].split(".")[0]))
    local_names = set(idx.keys())
    # note: 2K variants may be unreferenced
    unreferenced = sorted(local_names - all_refs)
    report["_unreferenced_local_png"] = unreferenced
    report["_summary"] = {
        "flipbooks": len(fb),
        "local_texture_png": len(local_names),
        "referenced_unique": len(all_refs),
        "unreferenced": len(unreferenced),
        "missing_total": sum(len(v["missing"]) for k, v in report.items() if isinstance(v, dict) and "missing" in v),
    }
    with open(os.path.join(ROOT, "research", "assets", "_scripts", "sprite_coverage.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("summary", report["_summary"])
    print("unreferenced", unreferenced[:10], "...")

    # ---------- compositing test: flipbook frames vs GIF ----------
    def flip_frames(name):
        d = fb[name]
        out = []
        for k in d["keys"]:
            base = norm(k["sprite"].split("/")[-1].split(".")[0])
            if base not in idx and (base + "_2K") in idx:
                base = base + "_2K"
            out.append(idx[base])
        return out

    def composite(back_flip, front_flip, i):
        paths = []
        if back_flip:
            paths.append(flip_frames(back_flip)[i])
        if front_flip:
            paths.append(flip_frames(front_flip)[i])
        base = None
        for p in paths:
            im = Image.open(p).convert("RGBA")
            if base is None:
                base = Image.new("RGBA", im.size, (0, 0, 0, 0))
            base.alpha_composite(im)
        return base

    def gif_frame(gif, i, size):
        im = Image.open(os.path.join(GIF_DIR, gif))
        for j, fr in enumerate(ImageSequence.Iterator(im)):
            if j == i:
                out = fr.convert("RGB").resize(size, Image.LANCZOS)
                im.close()
                return out
        im.close()
        return None

    tests = [
        ("Puke_01", "FemmeSoule_Puke_01.gif", "PF_FAM_PUKE_A_01_BACK", "PF_FAM_PUKE_A_01_FRONT", 33),
        ("Puke_02", "FemmeSoule_Puke_02.gif", "PF_FAM_PUKE_A_02_BACK", "PF_FAM_PUKE_A_02_FRONT", 37),
        ("Result_A1", "FemmeSoule_Result_A1.gif", "FP_FAM_RESULT_A_TYPEA_01_BACK", "FP_FAM_RESULT_A_TYPEA_01_FRONT", 20),
        ("Standby_C02", "FemmeSoule_Standby_C02.gif", "PF_FAM_STANDBY_A_TYPEC_02_BACK", "PF_FAM_STANDBY_A_TYPEC_02_FRONT", 6),
    ]
    tiles = []
    for label, gif, bf, ff, n in tests:
        # mp4-based GIFs are 1280x720; flipbook sprites 1920x1080
        for i in [0, n // 3, 2 * n // 3, n - 1]:
            comp = composite(bf, ff, i)
            gframe = gif_frame(gif, i, comp.size)
            if gframe is None:
                continue
            # flatten composite over white
            flat = Image.new("RGB", comp.size, (255, 255, 255))
            flat.paste(comp, (0, 0), comp)
            # compare on union of non-white
            a = np.asarray(flat, dtype=np.int16)
            b = np.asarray(gframe, dtype=np.int16)
            mad = float(np.abs(a - b).mean())
            # correlation of foreground silhouette
            fa = a.mean(axis=2) < 240
            fbb = b.mean(axis=2) < 240
            inter = (fa & fbb).sum(); union = (fa | fbb).sum()
            iou = inter / union if union else 0
            tiles.append((label, i, flat, gframe, mad, iou))
            print(f"composite {label} f{i}: MAD={mad:.2f} IoU={iou:.3f}")

    # preview grid: [composite | gif] pairs
    TW, TH = 384, 216
    rows = [t for t in tiles]
    W = TW * 2 * 2 + 60
    H = 60 + ((len(rows) + 1) // 2) * (TH + 46)
    sheet = Image.new("RGB", (W, H), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(F_EN, 14)
    fb2 = ImageFont.truetype(F_ENB, 18)
    d.text((12, 10), "PaperFlipbook sprite frames (BACK+FRONT, alpha) flattened on white  vs  official GIF frame", font=fb2, fill=(255, 240, 160))
    for n, (label, i, flat, gframe, mad, iou) in enumerate(rows):
        x = 12 + (n % 2) * (TW * 2 + 20)
        y = 60 + (n // 2) * (TH + 46)
        sheet.paste(flat.resize((TW, TH), Image.LANCZOS), (x, y))
        sheet.paste(gframe.resize((TW, TH), Image.LANCZOS), (x + TW, y))
        d.text((x, y + TH + 4), f"{label} f{i}  composite(MAD {mad:.1f}, IoU {iou:.2f})", font=f, fill=(180, 220, 255))
    sheet.save(os.path.join(PREV, "flipbook_vs_gif_composite.png"))
    print("WROTE flipbook_vs_gif_composite.png", sheet.size)

if __name__ == "__main__":
    main()
