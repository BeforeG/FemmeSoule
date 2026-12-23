# -*- coding: utf-8 -*-
"""Build GIF contact sheets (0/25/50/75/100% frames, filename-labelled)."""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageSequence

GIF_DIR = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\GIF"
RHY = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\gif_rhythm.json"
OUT = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\contactsheets"
F_CN = r"C:\Windows\Fonts\Deng.ttf"
F_EN = r"C:\Windows\Fonts\arial.ttf"
F_ENB = r"C:\Windows\Fonts\arialbd.ttf"

TW, TH = 224, 126
LABEL_W = 300
ROW_H = TH + 24
PCT = [0, 0.25, 0.5, 0.75, 1.0]

def load_gif(path):
    im = Image.open(path)
    frames = []
    for fr in ImageSequence.Iterator(im):
        frames.append(fr.convert("RGB").copy())
    im.close()
    return frames

def draw_sheet(groups, out_name, title):
    rhythm = {it["file"]: it for it in json.load(open(RHY, encoding="utf-8"))["items"]}
    rows = []
    for gname, files in groups:
        rows.append(("H", gname, len(files)))
        for f in files:
            rows.append(("R", f, None))
    W = LABEL_W + int(TW * 1.0) * len(PCT) + 10
    H = 56 + sum(ROW_H if r[0] == "R" else 40 for r in rows) + 10
    sheet = Image.new("RGB", (W, H), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    f_title = ImageFont.truetype(F_CN, 26)
    f_grp = ImageFont.truetype(F_CN, 20)
    f_name = ImageFont.truetype(F_EN, 13)
    f_meta = ImageFont.truetype(F_EN, 12)
    f_tile = ImageFont.truetype(F_EN, 11)
    d.text((12, 12), title, font=f_title, fill=(255, 236, 160))
    y = 56
    for kind, val, n in rows:
        if kind == "H":
            d.rectangle([0, y, W, y + 38], fill=(48, 40, 66))
            d.text((12, y + 8), f"{val}  ({n} gifs)", font=f_grp, fill=(255, 220, 140))
            y += 40
            continue
        name = val
        path = os.path.join(GIF_DIR, name)
        frames = load_gif(path)
        nf = len(frames)
        rh = rhythm.get(name, {})
        # label block
        d.rectangle([0, y, LABEL_W - 4, y + ROW_H - 2], fill=(34, 34, 40))
        short = name.replace("FemmeSoule_", "FS_").replace(".gif", "")
        d.text((8, y + 6), short, font=f_name, fill=(230, 230, 240))
        meta = f"n={nf}  {rh.get('total_ms', 0)}ms  {rh.get('n_keys','?')}keys  eff {rh.get('eff_fps',0):.1f}fps"
        d.text((8, y + 26), meta, font=f_meta, fill=(150, 200, 160))
        loop = rh.get("loop_mad_first_last_frame")
        d.text((8, y + 44), f"loopMAD={loop}  trans={rh.get('n_keys')}", font=f_meta, fill=(160, 170, 190))
        holds = [k["dur_ms"] for k in rh.get("keys", [])][:8]
        if holds:
            d.text((8, y + 62), "hold:" + ",".join(str(h) for h in holds), font=f_meta, fill=(150, 150, 160))
        # tiles
        for j, p in enumerate(PCT):
            idx = int(round((nf - 1) * p))
            im = frames[idx].resize((TW, TH), Image.LANCZOS)
            x = LABEL_W + j * TW + 4
            sheet.paste(im, (x, y + 4))
            d.rectangle([x, y + 4, x + TW - 1, y + TH + 3], outline=(60, 60, 70))
            t = 0
            for k in range(idx + 1):
                t += 0
            # timestamp from rhythm keys
            tms = None
            for kk in rh.get("keys", []):
                if kk["start"] <= idx <= kk["end"]:
                    tms = kk["t_start_ms"] + (idx - kk["start"]) * 41.7
            lab = f"{int(p*100)}%  f{idx}" + (f"  {int(tms)}ms" if tms is not None else "")
            d.rectangle([x, y + 4, x + TW - 1, y + 17], fill=(0, 0, 0))
            d.text((x + 4, y + 5), lab, font=f_tile, fill=(255, 255, 120))
        y += ROW_H
    sheet.save(os.path.join(OUT, out_name), optimize=True)
    print("WROTE", out_name, sheet.size)

def split(lst, k):
    return [lst[i:i + k] for i in range(0, len(lst), k)]

def main():
    os.makedirs(OUT, exist_ok=True)
    allg = sorted([f for f in os.listdir(GIF_DIR) if f.startswith("FemmeSoule_") and f.endswith(".gif")])
    def pick(*prefixes):
        out = []
        for p in prefixes:
            out += [f for f in allg if f.replace("FemmeSoule_", "").startswith(p)]
        return sorted(set(out), key=lambda x: allg.index(x))
    standby = pick("Standby_")
    drink = pick("Drink_")
    cheers = pick("Cheers_")
    prop = pick("Proposal")
    result = pick("Result_")
    shuffle = pick("Shuffle_")
    bow = pick("Bow")
    puke = pick("Puke_")
    vict = pick("Victory_")

    # 1) standby (split into 2 pages for readability)
    st_pages = split(standby, 12)
    for i, page in enumerate(st_pages):
        draw_sheet([(f"待机 Standby（{i+1}/{len(st_pages)}）", page)],
                   f"gif_standby_{i+1}.png",
                   f"GIF 关键帧采样 · 待机组 Standby · 0/25/50/75/100% · {len(standby)} 个 GIF")
    # 2) drink + cheers
    draw_sheet([("喝酒 Drink", drink), ("干杯 Cheers", cheers)],
               "gif_drink_cheers.png",
               f"GIF 关键帧采样 · 喝酒/干杯组 · {len(drink)+len(cheers)} 个 GIF")
    # 3) story: proposal/result + others
    draw_sheet([("求婚 Proposal / ProposalAccepted", prop), ("结算 Result", result)],
               "gif_story_1.png",
               f"GIF 关键帧采样 · 剧情组 1/2 · 求婚/结算 · {len(prop)+len(result)} 个 GIF")
    draw_sheet([("洗牌 Shuffle / 鞠躬 Bow", shuffle + bow),
                ("呕吐 Puke", puke), ("胜利 Victory", vict)],
               "gif_story_2.png",
               f"GIF 关键帧采样 · 剧情组 2/2 · 洗牌/鞠躬/呕吐/胜利 · {len(shuffle)+len(bow)+len(puke)+len(vict)} 个 GIF")

if __name__ == "__main__":
    main()
