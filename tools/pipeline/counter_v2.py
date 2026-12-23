# -*- coding: utf-8 -*-
"""吧台 v2 迭代：更柔和的木纹+皮面，圆角，粉色唇边"""
import os
from PIL import Image, ImageDraw, ImageFilter

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
ART = os.path.join(ROOT, "export", "FemmeSoule", "art")
ILL = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\Illust"
OUT = os.path.join(ROOT, "app", "assets", "ui")

def load(p, rgba=False):
    return Image.open(p).convert("RGBA" if rgba else "RGB")

W, H = 2000, 200
R = 44
TOP_H = 36
RIM_H = 4

board = load(os.path.join(ART, "bar_env", "T_Board01_C.png"))
stone = board.crop((40, 20, 680, 380))
wood = board.crop((60, 620, 620, 980))
still = load(os.path.join(ILL, "Other", "Still_CounterFam.png"))
leather = still.crop((150, 1010, 1800, 1080))

img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

# 台面
top = stone.resize((W, TOP_H), Image.LANCZOS)
top = Image.eval(top, lambda v: int(v * 0.88 + 14))
g = Image.new("RGBA", (W, TOP_H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
for y in range(TOP_H):
    gd.line([(0, y), (W, y)], fill=(0, 0, 0, int(60 * (y / TOP_H))))
top = Image.alpha_composite(top.convert('RGBA'), g)
img.paste(top, (0, 0))

# 正面：木纹打底 + 皮面叠层，柔和立体
fh = H - TOP_H - 18
front = wood.resize((W, fh), Image.LANCZOS)
front = Image.eval(front, lambda v: int(v * 0.58 + 10))
leat = leather.resize((W, fh), Image.LANCZOS)
leat = Image.eval(leat, lambda v: int(v * 0.66 + 6))
front = Image.blend(front, leat, 0.62)
# 顶部提亮 + 底部压暗
g2 = Image.new("RGBA", (W, fh), (0, 0, 0, 0)); gd2 = ImageDraw.Draw(g2)
for y in range(fh):
    t = y / fh
    if t < 0.22:
        gd2.line([(0, y), (W, y)], fill=(255, 190, 180, int(26 * (1 - t / 0.22))))
    gd2.line([(0, y), (W, y)], fill=(0, 0, 0, int(90 * t)))
front = Image.alpha_composite(front.convert('RGBA'), g2)
img.paste(front, (0, TOP_H + RIM_H + 10))

# 台面前沿高光 + 粉色霓虹唇边
d = ImageDraw.Draw(img)
d.line([(0, TOP_H - 1), (W, TOP_H - 1)], fill=(150, 118, 110, 210), width=2)
rim = Image.new("RGBA", (W, 30), (0, 0, 0, 0))
rd = ImageDraw.Draw(rim)
rd.rectangle([0, 12, W, 12 + RIM_H], fill=(255, 122, 190, 235))
rim = rim.filter(ImageFilter.GaussianBlur(1.8))
glow = Image.new("RGBA", (W, 60), (0, 0, 0, 0))
gg = ImageDraw.Draw(glow)
gg.rectangle([0, 26, W, 32], fill=(255, 72, 156, 80))
glow = glow.filter(ImageFilter.GaussianBlur(16))
img.alpha_composite(glow, (0, TOP_H - 26))
img.alpha_composite(rim, (0, TOP_H - 12))

# 底部/两端柔和阴影
sh = Image.new("RGBA", (W, 24), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
for i in range(24):
    sd.line([(0, i), (W, i)], fill=(0, 0, 0, int(110 * (i / 23))))
img.alpha_composite(sh, (0, H - 24))
edge = Image.new("L", (W, 1), 255); ep = edge.load()
for x in range(W):
    e = min(x, W - 1 - x) / (W * 0.06)
    ep[x, 0] = int(255 * max(0.62, min(1.0, e)))
mask = edge.resize((W, H)).convert("L")
img = Image.composite(Image.alpha_composite(img, Image.new("RGBA", (W, H), (0, 0, 0, 45))), img, mask)

# 圆角
rnd = Image.new("L", (W, H), 0)
ImageDraw.Draw(rnd).rounded_rectangle([0, 0, W - 1, H - 1], radius=R, fill=255)
out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
out.paste(img, (0, 0), rnd)
out.save(os.path.join(OUT, "counter.png"))
print("counter saved", out.size)

# 预览（角色 + 吧台）
KEY = os.path.join(ROOT, "research", "_scratch", "keyed", "T_FAM_STANDBY_A_TYPEA_01.png")
PW, PH = 1200, 760
prev = Image.new("RGB", (PW, PH), (44, 45, 52))
d = ImageDraw.Draw(prev)
for y in range(0, PH, 30):
    for x in range(0, PW, 30):
        if (x // 30 + y // 30) % 2 == 0:
            d.rectangle([x, y, x + 29, y + 29], fill=(58, 59, 66))
pet = load(KEY, True)
pet_h = 430
pet = pet.resize((round(pet.width * pet_h / pet.height), pet_h), Image.LANCZOS)
bb = pet.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
pet = pet.crop(bb)
px = PW // 2 - pet.width // 2
cut_y = PH - 40
prev.paste(pet, (px, cut_y - pet.height), pet)
cw = int(pet.width * 1.10)
bar_h = 38
ctr = out.resize((cw, bar_h), Image.LANCZOS)
prev.paste(ctr, (PW // 2 - cw // 2, cut_y - bar_h + 8), ctr)
prev.save(os.path.join(ROOT, "research", "_scratch", "counter_v2_preview.png"))
print("preview saved")
