# -*- coding: utf-8 -*-
"""Side-by-side compare: GIF sampled frame vs mp4 sampled frame (green bg)."""
import os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageSequence

GIF_DIR = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\GIF"
MF = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\_work\mp4frames"
OUT = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\_work\cmp"
os.makedirs(OUT, exist_ok=True)
F_EN = r"C:\Windows\Fonts\arial.ttf"
rhy = {it["file"]: it for it in json.load(open(r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\gif_rhythm.json", encoding="utf-8"))["items"]}

PAIRS = [
    ("FemmeSoule_Standby_A01.gif", "Fam/T_FAM_STANDBY_A_TYPEA_01", "p00 p25 p50 p75 p100"),
    ("FemmeSoule_Drink_A2.gif", "Fam/T_FAM_DRINK_A_TYPEA_02", "p00 p25 p50 p75 p100"),
    ("FemmeSoule_Cheers_A.gif", "Fam/T_FAM_CHEERS_A_TYPEA", "p00 p25 p50 p75 p100"),
    ("FemmeSoule_Puke_04.gif", "Fam/T_FAM_PUKE_A_04", "p00 p25 p50 p75 p100"),
    ("FemmeSoule_Bow.gif", "Fam/T_FAM_BOW_A", "p00 p25 p50 p75 p100"),
    ("FemmeSoule_Result_A2.gif", "Fam/T_FAM_RESULT_A_TYPEA_02", "p00 p25 p50 p75 p100"),
]

def gif_frames(path):
    im = Image.open(path)
    fr = [f.convert("RGB").copy() for f in ImageSequence.Iterator(im)]
    im.close()
    return fr

def main():
    TW, TH = 320, 180
    rows = []
    for gname, mdir, _ in PAIRS:
        gframes = gif_frames(os.path.join(GIF_DIR, gname))
        n = len(gframes)
        poss = [0, 0.25, 0.5, 0.75, 1.0]
        mp4names = ["p00", "p25", "p50", "p75", "p100"]
        row = []
        for p, mn in zip(poss, mp4names):
            gi = int(round((n - 1) * p))
            row.append(gframes[gi].resize((TW, TH), Image.LANCZOS))
            mp = os.path.join(MF, mdir, mn + ".png")
            if os.path.exists(mp):
                row.append(Image.open(mp).convert("RGB").resize((TW, TH), Image.LANCZOS))
            else:
                row.append(Image.new("RGB", (TW, TH), (40, 0, 0)))
        rows.append((gname, mdir, row))
    W = TW * 2 * 5 + 40
    H = 50 + len(rows) * (TH + 40)
    sheet = Image.new("RGB", (W, H), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(F_EN, 15)
    fb = ImageFont.truetype(F_EN, 17)
    d.text((10, 8), "GIF(1280x720, white bg) vs MP4(2560x1440, green bg) sampled 0/25/50/75/100%", font=fb, fill=(255, 240, 160))
    y = 50
    for gname, mdir, row in rows:
        d.text((10, y), f"{gname}   <->   {mdir}", font=f, fill=(200, 220, 255))
        for j, im in enumerate(row):
            x = 10 + j * TW
            sheet.paste(im, (x, y + 22))
            d.text((x + 4, y + 24), "GIF" if j % 2 == 0 else "MP4", font=f, fill=(255, 120, 120) if j % 2 == 0 else (120, 255, 120))
        y += TH + 40
    sheet.save(os.path.join(OUT, "gif_vs_mp4_grid.png"))
    print("WROTE", sheet.size)

if __name__ == "__main__":
    main()
