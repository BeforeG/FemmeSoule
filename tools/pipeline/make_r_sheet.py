# -*- coding: utf-8 -*-
"""R 阶段验证图：音乐 / 舞蹈 / 新尺寸 / 贴边停靠 / 打断"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
SCR = os.path.join(ROOT, "research", "_scratch")
OUT = os.path.join(ROOT, "docs", "images")

def checker(w, h, s=24, c1=(44, 45, 52), c2=(60, 61, 68)):
    im = Image.new("RGB", (w, h), c1); d = ImageDraw.Draw(im)
    for y in range(0, h, s):
        for x in range(0, w, s):
            if (x // s + y // s) % 2 == 0:
                d.rectangle([x, y, x + s - 1, y + s - 1], fill=c2)
    return im.convert("RGBA")

def load(n):
    im = Image.open(os.path.join(SCR, f"app_capture_{n}.png")).convert("RGBA")
    base = checker(im.width, im.height)
    base.alpha_composite(im)
    return base.convert("RGB")

names = [
    ("music", "音乐列表：官方 OST 22 首"),
    ("dance", "音乐播放：角色律动 + 吧台进度条"),
    ("size180", "新尺寸下限 180px（吧台也变短）"),
    ("size520", "新尺寸上限 520px"),
    ("dockleft", "贴屏幕左边缘停靠"),
    ("dockright", "贴屏幕右边缘停靠"),
]
cells = []
for n, label in names:
    im = load(n)
    w = 760; h = round(im.height * w / im.width)
    cells.append((label, im.resize((w, h), Image.LANCZOS)))
cols = 2
pad = 16
tw = max(c[1].width for c in cells); th = max(c[1].height for c in cells)
rows = (len(cells) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + 40 + pad) + pad), (22, 21, 26))
d = ImageDraw.Draw(sheet)
f = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 18)
for i, (label, im) in enumerate(cells):
    r, c = divmod(i, cols)
    x = pad + c * (tw + pad); y = pad + r * (th + 40 + pad)
    d.text((x + 2, y), label, font=f, fill=(255, 150, 195))
    sheet.paste(im, (x, y + 28))
sheet.save(os.path.join(OUT, "R_music_dock.png"))
print("saved", sheet.size)
