# -*- coding: utf-8 -*-
"""把 Electron 截屏（带 alpha）合成为交付用的桌面示意 PNG，并出状态总览图"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
SCR = os.path.join(ROOT, "research", "_scratch")
OUT = os.path.join(ROOT, "docs", "images")
os.makedirs(OUT, exist_ok=True)

F = r"C:\Windows\Fonts\msyhbd.ttc"
F2 = r"C:\Windows\Fonts\msyh.ttc"

def checker(w, h, s=28, c1=(46, 47, 54), c2=(62, 63, 70)):
    im = Image.new("RGB", (w, h), c1); d = ImageDraw.Draw(im)
    for y in range(0, h, s):
        for x in range(0, w, s):
            if (x // s + y // s) % 2 == 0:
                d.rectangle([x, y, x + s - 1, y + s - 1], fill=c2)
    return im

def compose(name, out_name, title, note, bg="checker", bgfile=None):
    im = Image.open(os.path.join(SCR, f"app_capture_{name}.png")).convert("RGBA")
    if bg == "checker":
        base = checker(im.width, im.height)
    else:
        base = Image.open(bgfile).convert("RGB")
        base = base.resize((im.width, im.height))
    base = base.convert("RGBA")
    base.alpha_composite(im)
    base.convert("RGB").save(os.path.join(OUT, out_name), quality=95)
    print("saved", out_name, im.size)

compose("idle", "m1_idle.png", "待机", "")
compose("menu", "m1_menu.png", "右键菜单", "")
compose("meter", "m1_meter.png", "醉意值", "")
compose("settings", "m1_settings.png", "设置", "")
compose("size300", "m1_size300.png", "300px", "")

# 总览图
names = [("idle", "待机：官方动作 + 台词气泡"), ("menu", "右键角色：互动列表"),
         ("meter", "醉意 HUD：官方酒杯 / 数字 / 波浪线"), ("settings", "设置：大小 / 音量 / 位置"),
         ("size300", "尺寸可调（示意 300px）")]
cells = []
for n, label in names:
    p = os.path.join(SCR, f"app_capture_{n}.png")
    im = Image.open(p).convert("RGBA")
    base = checker(im.width, im.height).convert("RGBA")
    base.alpha_composite(im)
    w = 720; h = round(base.height * w / base.width)
    cells.append((label, base.resize((w, h), Image.LANCZOS)))
cols = 2
tw = max(c[1].width for c in cells); th = max(c[1].height for c in cells)
pad = 18
rows = (len(cells) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + 46 + pad) + pad + 40), (22, 21, 26))
d = ImageDraw.Draw(sheet)
font = ImageFont.truetype(F, 21)
font2 = ImageFont.truetype(F, 26)
d.text((pad, 10), "Femme Soule 桌宠 · M1 实机截图（棋盘格 = 透明区域）", font=font2, fill=(255, 150, 195))
for i, (label, im) in enumerate(cells):
    r, c = divmod(i, cols)
    x = pad + c * (tw + pad); y = 52 + r * (th + 46 + pad)
    d.text((x + 2, y), label, font=font, fill=(240, 230, 245))
    sheet.paste(im, (x, y + 32))
sheet.save(os.path.join(OUT, "M1_screens.png"))
print("sheet saved", sheet.size)
