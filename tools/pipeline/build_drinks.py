# -*- coding: utf-8 -*-
"""官方酒单数据：DA_Drink_* 的 DrinkID/Alcohol/Icon + 官方本地化名字 -> app/assets/drinks.json + 瓶图"""
import json, os, shutil
from PIL import Image

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
DD = os.path.join(ROOT, "export", "FemmeSoule", "drinkdata")
TEXT = os.path.join(ROOT, "export", "FemmeSoule", "text", "all_texts.json")
ART = os.path.join(ROOT, "export", "FemmeSoule", "art", "bar_props_art")
OUT = os.path.join(ROOT, "app", "assets")
UI = os.path.join(OUT, "ui")

texts = json.load(open(TEXT, encoding="utf-8"))
drink_text = {r["key"]: r for r in texts["Drink"]}

def trim(im):
    a = im.getchannel("A").point(lambda v: 255 if v > 8 else 0)
    bb = a.getbbox()
    return im.crop(bb) if bb else im

rows = []
for f in sorted(os.listdir(DD)):
    if not f.startswith("DA_Drink_") or not f.endswith(".json"):
        continue
    d = json.load(open(os.path.join(DD, f), encoding="utf-8-sig"))
    p = d["exports"][0]["props"]
    did = p.get("DrinkID")
    icon = (p.get("Icon") or "").split("/")[-1].split(".")[-1]
    key = "SYS_02BOT_%d_00" % did
    t = drink_text.get(key, {})
    ja = t.get("ja") or ""
    zh = t.get("zh-hans") or ""
    en = t.get("en") or ""
    img_rel = None
    src = os.path.join(ART, icon + ".png")
    if os.path.exists(src):
        im = trim(Image.open(src).convert("RGBA"))
        h = 240
        im = im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
        fname = "drink_%d.png" % did
        im.save(os.path.join(UI, fname))
        img_rel = fname
    rows.append({
        "id": did, "ja": ja, "zh": zh, "en": en,
        "alcohol": p.get("Alcohol", 0), "tp": p.get("TP"),
        "icon": icon, "img": img_rel,
    })

rows.sort(key=lambda r: r["id"])
json.dump(rows, open(os.path.join(OUT, "drinks.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("drinks:", len(rows))
for r in rows:
    print(f"{r['id']:4d} {r['zh']:12s} {r['ja']:18s} 度数={r['alcohol']:2d} TP={r['tp']} img={r['img']}")
