# -*- coding: utf-8 -*-
"""B 阶段验证图：设置面板 / 不同尺寸下的 UI 缩放"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
SCR = os.path.join(ROOT, "research", "_scratch")
OUT = os.path.join(ROOT, "docs", "images")

def checker(w, h, s=26, c1=(44, 45, 52), c2=(60, 61, 68)):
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

names = [("settings", "设置（420px，含不抢焦点 / 全屏隐藏 / 屏幕切换）"),
         ("size300", "300px：角色与 UI 一起缩小"),
         ("size600", "600px：角色与 UI 一起放大")]
cells = []
for n, label in names:
    im = load(n)
    w = 860; h = round(im.height * w / im.width)
    cells.append((label, im.resize((w, h), Image.LANCZOS)))
pad = 18
tw = max(c[1].width for c in cells); th = max(c[1].height for c in cells)
sheet = Image.new("RGB", (tw + pad * 2, (th + 44) * len(cells) + pad), (22, 21, 26))
d = ImageDraw.Draw(sheet)
f = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 19)
y = pad
for label, im in cells:
    d.text((pad, y), label, font=f, fill=(255, 150, 195))
    sheet.paste(im, (pad, y + 30))
    y += th + 44
sheet.save(os.path.join(OUT, "B_scaling.png"))
print("saved", sheet.size)
