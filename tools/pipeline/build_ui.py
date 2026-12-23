# -*- coding: utf-8 -*-
"""
M0 · 素材管线 3/3：整理官方 UI 素材成桌宠可用件（气泡/菜单/吧台/醉意值/道具），并出预览图。
输出：app/assets/ui/*.png, app/assets/ui/ui.json, docs/images/ui_kit_preview.png
"""
import json, os, shutil, math
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
ART = os.path.join(ROOT, "export", "FemmeSoule", "art")
ILL = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\Illust"
OUT = os.path.join(ROOT, "app", "assets", "ui")
os.makedirs(OUT, exist_ok=True)

def load(p, rgba=True):
    im = Image.open(p)
    return im.convert("RGBA") if rgba else im.convert("RGB")

def trim_alpha(im, thr=8):
    a = im.getchannel("A").point(lambda v: 255 if v > thr else 0)
    bb = a.getbbox()
    return im.crop(bb) if bb else im

def save(im, name, h=None):
    if h:
        w = max(1, round(im.width * h / im.height))
        im = im.resize((w, h), Image.LANCZOS)
    im.save(os.path.join(OUT, name))
    return im

# ---------- 1. 对话气泡 / 菜单底（官方对话框贴图） ----------
bubble = load(os.path.join(ART, "ui_gui_atlas", "Bacchus_GUI_01_DaialogueBASE-01_DialogueBox.png"))
bubble.save(os.path.join(OUT, "bubble.png"))

# ---------- 2. MessageObi 黑带（菜单标题条） ----------
obi = load(os.path.join(ART, "ui_gui_atlas", "Bacchus_GUI_28_MessageObi.png"))
# 找黑色带的垂直范围
g = obi.convert("L")
px = g.load()
rows = [y for y in range(obi.height) if sum(px[x, y] for x in range(0, obi.width, 8)) / (obi.width // 8) < 80]
if rows:
    y0, y1 = min(rows), max(rows)
    obi_c = obi.crop((0, max(0, y0 - 6), obi.width, min(obi.height, y1 + 6)))
else:
    obi_c = obi.crop((0, 440, obi.width, 640))
save(obi_c, "obi.png")

# ---------- 3. 分隔线 / 醉意波浪线 ----------
line = load(os.path.join(ART, "ui_drunk", "line_0316.png"))
line.save(os.path.join(OUT, "divider.png"))
alcohol = load(os.path.join(ART, "ui_drunk", "line_alcohol.png"))
alcohol.save(os.path.join(OUT, "line_alcohol.png"))

# ---------- 4. 数字（官方 N2 黑边） ----------
for i in range(10):
    p = os.path.join(ART, "ui_common", f"N2_{i}_Number_blackborder.png")
    im = trim_alpha(load(p))
    save(im, f"n2_{i}.png", h=64)

# ---------- 5. 酒杯 / 酒瓶 / 硬币 ----------
glass = trim_alpha(load(os.path.join(ART, "bar_props_art", "T_GLASS_A_TYPEA_LOOP_0001.png")))
save(glass, "glass.png", h=140)
bottles = {}
for key, fn, h in [
    ("astarquila", "T_BOTTLE_I_01_Astarquila_120.png", 220),
    ("water", "T_BOTTLE_I_01_Water_030.png", 220),
    ("hellmouth", "T_BOTTLE_I_00_Hellmouth_010.png", 220),
]:
    im = trim_alpha(load(os.path.join(ART, "bar_props_art", fn)))
    bottles[key] = save(im, f"bottle_{key}.png", h=h).size
coin = trim_alpha(load(os.path.join(ART, "bar_props_art", "T_COINFLIP_A_0001.png")))
save(coin, "coin.png", h=56)
rule = trim_alpha(load(os.path.join(ART, "ui_drunk", "Bacchus_GUI_09_BOARDlayout_02_rule01.png")))
save(rule, "rule01.png", h=72)

# ---------- 6. 吧台：官方材质合成 ----------
W, H = 2000, 210
TOP_H, RIM_H, FRONT_H, SH_H = 46, 3, 145, 16
board = load(os.path.join(ART, "bar_env", "T_Board01_C.png"), rgba=False)
stone = board.crop((40, 20, 680, 380))
still = load(os.path.join(ILL, "Other", "Still_CounterFam.png"), rgba=False)
front_src = still.crop((80, 990, 1840, 1080))   # 吧台正面（官方插画）

counter = Image.new("RGBA", (W, H), (0, 0, 0, 0))
# 台面
top = stone.resize((W, TOP_H), Image.LANCZOS)
top = ImageOps.autocontrast(top, cutoff=1)
top = Image.eval(top, lambda v: int(v * 1.35))
counter.paste(top, (0, 0))
# 台面前沿高光
d = ImageDraw.Draw(counter)
d.line([(0, TOP_H - 2), (W, TOP_H - 2)], fill=(196, 150, 120, 255), width=1)
# 粉色霓虹边（取自官方插画的粉光）
rim = Image.new("RGBA", (W, RIM_H + 10), (0, 0, 0, 0))
rd = ImageDraw.Draw(rim)
rd.rectangle([0, 8, W, 8 + RIM_H], fill=(255, 86, 166, 235))
rim = rim.filter(ImageFilter.GaussianBlur(1.2))
glow = Image.new("RGBA", (W, 26), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.rectangle([0, 10, W, 14], fill=(255, 60, 150, 120))
glow = glow.filter(ImageFilter.GaussianBlur(7))
counter.alpha_composite(glow, (0, TOP_H - 12))
counter.alpha_composite(rim, (0, TOP_H - 5))
# 正面
front = front_src.resize((W, FRONT_H), Image.LANCZOS)
front = Image.eval(front, lambda v: int(v * 0.85))
counter.paste(front, (0, TOP_H + RIM_H))
# 正面叠一点官方石纹，做细微质感
noise = stone.resize((W, FRONT_H), Image.LANCZOS)
noise = Image.eval(noise, lambda v: int(v * 0.10))
counter.alpha_composite(noise.convert("RGBA"), (0, TOP_H + RIM_H))
# 底部阴影
sh = Image.new("RGBA", (W, SH_H), (0, 0, 0, 0))
sd = ImageDraw.Draw(sh)
for i in range(SH_H):
    sd.line([(0, i), (W, i)], fill=(0, 0, 0, int(150 * (i / (SH_H - 1)))))
counter.alpha_composite(sh, (0, H - SH_H))
# 左右渐暗，避免拉伸感
lr = Image.new("L", (W, 1), 0)
lrd = ImageDraw.Draw(lr)
for x in range(W):
    edge = min(x, W - 1 - x) / (W * 0.18)
    lrd.point((x, 0), fill=int(255 * max(0.0, 1 - edge)))
lr = lr.resize((W, H))
dark = Image.new("RGBA", (W, H), (0, 0, 0, 120))
counter = Image.composite(counter, Image.alpha_composite(counter, dark), ImageOps.invert(lr).point(lambda v: 255 - v))
counter.save(os.path.join(OUT, "counter.png"))

# ---------- 7. UI 清单 ----------
ui = {
    "bubble": {"file": "bubble.png", "w": bubble.width, "h": bubble.height,
               "slice": {"top": 36, "right": 46, "bottom": 40, "left": 46}},
    "obi": {"file": "obi.png", "w": obi_c.width, "h": obi_c.height},
    "divider": {"file": "divider.png"},
    "line_alcohol": {"file": "line_alcohol.png"},
    "glass": {"file": "glass.png", "size": [140 * glass.width // glass.height, 140]},
    "n2": {str(i): f"n2_{i}.png" for i in range(10)},
    "bottles": {k: f"bottle_{k}.png" for k in bottles},
    "coin": "coin.png", "rule": "rule01.png",
    "counter": {"file": "counter.png", "w": W, "h": H},
    "colors": {"ink": "#0b0910", "pink": "#ff56a6", "bone": "#f2e9f4", "grey": "#9b8fa3"},
}
json.dump(ui, open(os.path.join(OUT, "ui.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------- 8. 预览图 ----------
KEYED = os.path.join(ROOT, "research", "_scratch", "keyed", "T_FAM_STANDBY_A_TYPEA_01.png")
PREV = os.path.join(ROOT, "docs", "images")
os.makedirs(PREV, exist_ok=True)
PW, PH = 1600, 900
img = Image.new("RGB", (PW, PH), (32, 33, 38))
d = ImageDraw.Draw(img)
for y in range(0, PH, 40):
    for x in range(0, PW, 40):
        if (x // 40 + y // 40) % 2 == 0:
            d.rectangle([x, y, x + 39, y + 39], fill=(44, 45, 52))
# 任务栏
d.rectangle([0, PH - 52, PW, PH], fill=(12, 11, 16))
d.line([(0, PH - 52), (PW, PH - 52)], fill=(255, 86, 166, 90), width=1)
# 角色
pet = Image.open(KEYED).convert("RGBA")
pet_h = 430
pet = pet.resize((round(pet.width * pet_h / pet.height), pet_h), Image.LANCZOS)
# 用舞台裁切近似：裁掉左右与顶部多余
bb = pet.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
pet = pet.crop(bb)
px = PW // 2 - pet.width // 2
py = PH - 52 - pet.height + 6
img.paste(pet, (px, py), pet)
# 吧台
ch = 62
cw = int(pet.width * 1.45)
cx = PW // 2 - cw // 2
cy = PH - 52 - ch
ctr = counter.resize((cw, ch), Image.LANCZOS)
img.paste(ctr, (cx, cy), ctr)
# 道具
g2 = Image.open(os.path.join(OUT, "glass.png")).convert("RGBA")
g2 = g2.resize((g2.width * 100 // g2.height, 100), Image.LANCZOS)
img.paste(g2, (cx + cw - 150, cy - g2.height + 16), g2)
b2 = Image.open(os.path.join(OUT, "bottle_astarquila.png")).convert("RGBA")
b2 = b2.resize((b2.width * 170 // b2.height, 170), Image.LANCZOS)
img.paste(b2, (cx + 40, cy - b2.height + 14), b2)
# 气泡
bub = bubble.resize((620, 208), Image.LANCZOS)
img.paste(bub, (PW // 2 + 160, 80), bub)
try:
    f = ImageFont.truetype(r"C:\Windows\Fonts\STZHONGS.TTF", 30)
    f2 = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 17)
except Exception:
    f = ImageFont.load_default(); f2 = f
d.text((PW // 2 + 160 + 46, 80 + 62), "亲爱的，今天也来一杯吗？", font=f, fill=(242, 233, 244))
d.text((PW // 2 + 160 + 48, 80 + 116), "「陪我喝一杯」开始 → 她凑近了", font=f2, fill=(190, 150, 178))
# 菜单
menu_w, menu_h = 330, 420
mx, my = 120, 130
mb = bubble.resize((menu_w, menu_h), Image.LANCZOS)
img.paste(mb, (mx, my), mb)
d.text((mx + 40, my + 34), "对 你 说", font=f, fill=(242, 233, 244))
d.line([(mx + 40, my + 92), (mx + menu_w - 40, my + 92)], fill=(255, 86, 166, 120), width=1)
items = ["说说话", "陪我喝一杯", "干杯", "摸摸头", "让她休息", "位置 / 大小", "设置"]
for i, it in enumerate(items):
    d.text((mx + 48, my + 112 + i * 42), it, font=f2, fill=(228, 220, 232))
# 醉意值
gy = PH - 52 - 110
gx = PW // 2 + 330
glass_ico = g2.resize((g2.width * 44 // g2.height, 44), Image.LANCZOS)
img.paste(glass_ico, (gx, gy), glass_ico)
for k in range(10):
    xx = gx + 54 + k * 23
    v = 255 - k * 18
    d.rectangle([xx, gy + 14, xx + 15, gy + 44], fill=(v, 40 + k * 2, 90 + k * 6))
al = Image.open(os.path.join(OUT, "line_alcohol.png")).convert("RGBA").resize((330, 18), Image.LANCZOS)
img.paste(al, (gx, gy + 52), al)
# 数字
n2 = Image.open(os.path.join(OUT, "n2_6.png")).convert("RGBA")
n2 = n2.resize((n2.width * 40 // n2.height, 40), Image.LANCZOS)
img.paste(n2, (gx + 350, gy + 8), n2)
img.save(os.path.join(PREV, "ui_kit_preview.png"))
print("ui built. counter", counter.size)
