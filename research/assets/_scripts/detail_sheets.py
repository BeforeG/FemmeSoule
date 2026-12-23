# -*- coding: utf-8 -*-
"""Fine detail strips (10 samples) for drink/cheers/standby-C groups."""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageSequence

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
GIF_DIR = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\GIF"
OUT = os.path.join(ROOT, "research", "assets", "contactsheets")
RHY = json.load(open(os.path.join(ROOT, "research", "assets", "gif_rhythm.json"), encoding="utf-8"))
RHYM = {it["file"]: it for it in RHY["items"]}
F_CN = r"C:\Windows\Fonts\Deng.ttf"
F_EN = r"C:\Windows\Fonts\arial.ttf"
F_ENB = r"C:\Windows\Fonts\arialbd.ttf"


def frames(path):
    im = Image.open(path)
    out = [f.convert("RGB").copy() for f in ImageSequence.Iterator(im)]
    im.close()
    return out


def sheet(gifs, title, fname, ncols=10, tw=210, th=118):
    W = 320 + ncols * tw + 10
    H = 58 + len(gifs) * (th + 30) + 10
    im = Image.new("RGB", (W, H), (22, 22, 26))
    d = ImageDraw.Draw(im)
    d.text((12, 10), title, font=ImageFont.truetype(F_CN, 22), fill=(255, 236, 150))
    f = ImageFont.truetype(F_EN, 12)
    fb = ImageFont.truetype(F_ENB, 14)
    y = 58
    for g in gifs:
        fr = frames(os.path.join(GIF_DIR, g))
        n = len(fr)
        rh = RHYM[g]
        d.rectangle([0, y, 314, y + th + 24], fill=(34, 34, 40))
        d.text((8, y + 4), g.replace("FemmeSoule_", "FS_").replace(".gif", ""), font=fb, fill=(235, 235, 245))
        d.text((8, y + 24), f"{n}f {rh['total_ms']}ms keys={rh['n_keys']}", font=f, fill=(150, 205, 165))
        holds = [k["dur_ms"] for k in rh["keys"]]
        d.text((8, y + 40), "holds " + ",".join(map(str, holds))[:40], font=f, fill=(150, 150, 165))
        d.text((8, y + 56), "keys " + ",".join(str(k["start"]) for k in rh["keys"])[:40], font=f, fill=(150, 150, 165))
        for j in range(ncols):
            p = j / (ncols - 1)
            idx = int(round((n - 1) * p))
            tile = fr[idx].resize((tw - 4, th - 4), Image.LANCZOS)
            x = 320 + j * tw
            im.paste(tile, (x, y + 2))
            d.rectangle([x, y + 2, x + tw - 5, y + th - 3], outline=(60, 60, 70))
            d.rectangle([x, y + 2, x + tw - 5, y + 15], fill=(0, 0, 0))
            d.text((x + 3, y + 3), f"f{idx} {int(round(p*100))}%", font=f, fill=(255, 255, 120))
        y += th + 30
    im.save(os.path.join(OUT, fname), optimize=True)
    print("WROTE", fname, im.size)


def main():
    drink = ["FemmeSoule_Drink_A1.gif", "FemmeSoule_Drink_A2.gif", "FemmeSoule_Drink_A_Base.gif",
             "FemmeSoule_Drink_B1.gif", "FemmeSoule_Drink_B2.gif", "FemmeSoule_Drink_C1.gif",
             "FemmeSoule_Drink_C2.gif"]
    cheers = ["FemmeSoule_Cheers_A.gif", "FemmeSoule_Cheers_B.gif", "FemmeSoule_Cheers_C1.gif",
              "FemmeSoule_Cheers_C2.gif"]
    standbyc = ["FemmeSoule_Standby_B01.gif", "FemmeSoule_Standby_B02.gif", "FemmeSoule_Standby_C01.gif",
                "FemmeSoule_Standby_C02.gif", "FemmeSoule_Standby_C03.gif", "FemmeSoule_Standby_C05.gif",
                "FemmeSoule_Standby_C06.gif", "FemmeSoule_Standby_C07.gif"]
    sheet(drink, "喝酒 Drink 组 · 均匀 10 帧逐帧（帧号/百分比见左上角）", "gif_detail_drink.png")
    sheet(cheers, "干杯 Cheers 组 · 均匀 10 帧逐帧", "gif_detail_cheers.png")
    sheet(standbyc, "待机 B/C 变体 · 均匀 10 帧逐帧", "gif_detail_standbyBC.png")


if __name__ == "__main__":
    main()
