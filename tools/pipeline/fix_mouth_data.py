# -*- coding: utf-8 -*-
"""把口型表里的 large/small 各自的 FrameOffsetY 与位置补进 clips.json（之前 large 用 small 的 offY 近似，会偏）"""
import json, re

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
MT = ROOT + r"\export\FemmeSoule\asset_map\mouth_table.json"
CL = ROOT + r"\app\assets\clips.json"

mt = json.load(open(MT, encoding="utf-8"))
man = json.load(open(CL, encoding="utf-8"))
st = man["stage"]
SX, SY, SW, SH = st["sx"], st["sy"], st["sw"], st["sh"]
clips = man["clips"]

def pt(s):
    m = re.findall(r"-?\d+", s)
    return int(m[0]), int(m[1])

def tex_key(d):
    return d["Texture"].split("/")[-1].split(".")[-1]

updated = 0
for c in mt["Clips"]:
    name = c["ClipName"]
    if name not in clips:
        continue
    out = {}
    for tag, key in (("small", "SmallOpen"), ("large", "LargeOpen")):
        mo = c[key]
        tx, ty = pt(mo["TexturePosition"])
        tw, th = pt(mo["TextureSize"])
        offy = mo.get("FrameOffsetY") or []
        out[tag] = {
            "img": tex_key(mo) + ".png",
            "x": round((tx / 3840 - SX) / SW, 5),
            "w": round((tw / 3840) / SW, 5),
            "h": round((th / 2160) / SH, 5),
            "offY": [round((v / 2160 - SY) / SH, 5) for v in offy],
        }
    clips[name]["mouth"] = out
    updated += 1

json.dump(man, open(CL, "w", encoding="utf-8"), ensure_ascii=False)
print("updated mouth data for", updated, "clips; sample:",
      json.dumps(clips["STANDBY_A_TYPEA_01"]["mouth"], ensure_ascii=False)[:400])
