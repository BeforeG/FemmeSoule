# -*- coding: utf-8 -*-
"""ledge 变体 + 合成预览"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
ART = os.path.join(ROOT, "export", "FemmeSoule", "art")
ILL = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\Illust"
OUT = os.path.join(ROOT, "research", "_scratch", "art_probe")
os.makedirs(OUT, exist_ok=True)

def load(p, rgba=False):
    return Image.open(p).convert("RGBA" if rgba else "RGB")

board = load(os.path.join(ART, "bar_env", "T_Board01_C.png"))
stone = board.crop((40, 20, 680, 380))
still = load(os.path.join(ILL, "Other", "Still_CounterFam.png"))
front = still.crop((100, 1000, 1820, 1080))

def make_ledge(W=1800, H=64):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    top_h = 22
    # 台面（石纹，压暗，带前亮）
    t = stone.resize((W, top_h), Image.LANCZOS)
    t = Image.eval(t, lambda v: int(v * 0.8))
    img.paste(t, (0, 0))
    d.line([(0, 0), (W, 0)], fill=(150, 118, 112, 255), width=1)
    d.line([(0, top_h - 2), (W, top_h - 2)], fill=(110, 82, 80, 255), width=2)
    # 前脸（官方吧台正面）
    fh = H - top_h
    f = front.resize((W, fh), Image.LANCZOS)
    f = Image.eval(f, lambda v: int(v * 0.9))
    img.paste(f, (0, top_h))
    # 粉色霓虹唇边
    rim = Image.new("RGBA", (W, 30), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.rectangle([0, 12, W, 16], fill=(255, 92, 172, 240))
    rim = rim.filter(ImageFilter.GaussianBlur(1.5))
    glow = Image.new("RGBA", (W, 60), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rectangle([0, 26, W, 32], fill=(255, 64, 152, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(12))
    img.alpha_composite(glow, (0, top_h - 24))
    img.alpha_composite(rim, (0, top_h - 13))
    # 底部阴影
    sh = Image.new("RGBA", (W, 16), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    for i in range(16):
        sd.line([(0, i), (W, i)], fill=(0, 0, 0, int(160 * (i / 15))))
    img.alpha_composite(sh, (0, H - 16))
    # 左右渐暗
    grad = Image.new("L", (W, 1), 255)
    gp = grad.load()
    for x in range(W):
        e = min(x, W - 1 - x) / (W * 0.10)
        gp[x, 0] = int(255 * max(0.45, min(1.0, e)))
    mask = grad.resize((W, H)).convert("L")
    img = Image.composite(Image.alpha_composite(img, Image.new("RGBA", (W, H), (0, 0, 0, 60))), img, mask)
    return img

ledge = make_ledge()
ledge.save(os.path.join(OUT, "ledge.png"))

# 合成预览
KEY = os.path.join(ROOT, "research", "_scratch", "keyed", "T_FAM_STANDBY_A_TYPEA_01.png")
PW, PH = 1400, 760
img = Image.new("RGB", (PW, PH), (34, 35, 40))
d = ImageDraw.Draw(img)
for y in range(0, PH, 36):
    for x in range(0, PW, 36):
        if (x // 36 + y // 36) % 2 == 0:
            d.rectangle([x, y, x + 35, y + 35], fill=(46, 47, 54))
d.rectangle([0, PH - 44, PW, PH], fill=(12, 11, 16))
pet = Image.open(KEY).convert("RGBA")
pet_h = 440
pet = pet.resize((round(pet.width * pet_h / pet.height), pet_h), Image.LANCZOS)
bb = pet.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
pet = pet.crop(bb)
px = PW // 2 - pet.width // 2
cut_y = PH - 44 - 4           # 裁切线（她的底边）
img.paste(pet, (px, cut_y - pet.height), pet)
# ledge
lw = int(pet.width * 1.45)
lx = PW // 2 - lw // 2
lhh = 40
lg = ledge.resize((lw, lhh), Image.LANCZOS)
img.paste(lg, (lx, cut_y - 12), lg)
# props
glass = Image.open(os.path.join(ART, "bar_props_art", "T_GLASS_A_TYPEA_LOOP_0001.png")).convert("RGBA")
gb = glass.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
glass = glass.crop(gb)
glass = glass.resize((glass.width * 56 // glass.height, 56), Image.LANCZOS)
img.paste(glass, (lx + lw - 110, cut_y - 6 - glass.height + 4), glass)
bottle = Image.open(os.path.join(ART, "bar_props_art", "T_BOTTLE_I_01_Astarquila_120.png")).convert("RGBA")
bb2 = bottle.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
bottle = bottle.crop(bb2)
bottle = bottle.resize((bottle.width * 96 // bottle.height, 96), Image.LANCZOS)
img.paste(bottle, (lx + 26, cut_y - 6 - bottle.height + 4), bottle)
# 醉意 HUD
line = Image.open(os.path.join(ROOT, "app", "assets", "ui", "line_alcohol.png")).convert("RGBA")
hx, hy = PW // 2 + 320, PH - 44 - 96
for k in range(8):
    g2 = glass.resize((glass.width * 30 // glass.height, 30), Image.LANCZOS)
    img.paste(g2, (hx + k * 26, hy), g2)
img.paste(line.resize((240, 14), Image.LANCZOS), (hx, hy + 36), line.resize((240, 14), Image.LANCZOS))
img.save(os.path.join(OUT, "ledge_composite.png"))
print("ok")
