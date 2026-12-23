# -*- coding: utf-8 -*-
"""Frame-exact 2x5 comparison: GIF frame i vs MP4 frame i (same index)."""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageSequence

FFMPEG = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
GIF_DIR = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\GIF"
MOV = r"C:\Users\ASUS\Desktop\FemmeSoule\export\FemmeSoule\movies\Content\Bacchus\Movie"
OUT = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\_work\cmp"
os.makedirs(OUT, exist_ok=True)
F_EN = r"C:\Windows\Fonts\arial.ttf"

CASES = [
    ("FemmeSoule_Drink_A2.gif", "Fam/T_FAM_DRINK_A_TYPEA_02.mp4", [0, 21, 42, 64, 85]),
    ("FemmeSoule_Standby_A01.gif", "Fam/STANDBY_A_TYPEA_20261014/T_FAM_STANDBY_A_TYPEA_01/T_FAM_STANDBY_A_TYPEA_01.mp4", [0, 12, 24, 35, 47]),
    ("FemmeSoule_Puke_04.gif", "Fam/T_FAM_PUKE_A_04.mp4", [0, 30, 59, 89, 118]),
]

def gif_at(path, idxs):
    im = Image.open(path)
    out = {}
    for i, fr in enumerate(ImageSequence.Iterator(im)):
        if i in idxs:
            out[i] = fr.convert("RGB").copy()
    im.close()
    return out

def mp4_at(path, idxs):
    idxs = sorted(idxs)
    sel = "+".join(f"eq(n\\,{i})" for i in idxs)
    tmp = os.path.join(OUT, "_tmp_%d_%%02d.png")
    for f in os.listdir(OUT):
        if f.startswith("_tmp_"):
            os.remove(os.path.join(OUT, f))
    cmd = [FFMPEG, "-v", "error", "-y", "-i", path, "-vf", f"select='{sel}',scale=1280:720:flags=area",
           "-fps_mode", "passthrough", tmp]
    subprocess.run(cmd, check=True)
    files = sorted(f for f in os.listdir(OUT) if f.startswith("_tmp_"))
    out = {}
    for i, fn in zip(idxs, files):
        out[i] = Image.open(os.path.join(OUT, fn)).convert("RGB").copy()
        os.remove(os.path.join(OUT, fn))
    return out

def main():
    TW, TH = 360, 202
    rows = []
    for gname, mname, idxs in CASES:
        g = gif_at(os.path.join(GIF_DIR, gname), idxs)
        m = mp4_at(os.path.join(MOV, mname), idxs)
        rows.append((gname, mname, idxs, g, m))
    W = TW * 2 * len(CASES[0][2]) + 60
    H = 50 + len(rows) * (TH * 2 + 60)
    sheet = Image.new("RGB", (W, H), (18, 18, 22))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(F_EN, 15)
    fb = ImageFont.truetype(F_EN, 18)
    d.text((10, 8), "same frame index: GIF (top) vs MP4 (bottom), frame-exact", font=fb, fill=(255, 240, 160))
    y = 50
    for gname, mname, idxs, g, m in rows:
        d.text((10, y), f"{gname}  vs  {mname}", font=f, fill=(200, 220, 255))
        for j, i in enumerate(idxs):
            x = 10 + j * TW
            if i in g:
                sheet.paste(g[i].resize((TW, TH), Image.LANCZOS), (x, y + 22))
            if i in m:
                sheet.paste(m[i].resize((TW, TH), Image.LANCZOS), (x, y + 22 + TH + 4))
            d.text((x + 4, y + 24), f"GIF f{i}", font=f, fill=(255, 130, 130))
            d.text((x + 4, y + 24 + TH + 6), f"MP4 f{i}", font=f, fill=(130, 255, 130))
        y += TH * 2 + 60
    sheet.save(os.path.join(OUT, "frame_exact_compare.png"))
    print("WROTE", sheet.size)

if __name__ == "__main__":
    main()
