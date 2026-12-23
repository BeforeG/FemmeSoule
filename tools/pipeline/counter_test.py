# -*- coding: utf-8 -*-
"""counter 变体试验：输出对比图"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
ART = os.path.join(ROOT, "export", "FemmeSoule", "art")
ILL = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\Illust"
OUT = os.path.join(ROOT, "research", "_scratch")
os.makedirs(OUT, exist_ok=True)

def load(p, rgba=False):
    return Image.open(p).convert("RGBA" if rgba else "RGB")

board = load(os.path.join(ART, "bar_env", "T_Board01_C.png"))
stone = board.crop((40, 20, 680, 380))
wood = board.crop((60, 620, 620, 980))
still = load(os.path.join(ILL, "Other", "Still_CounterFam.png"))
front_src = still.crop((100, 1000, 1820, 1080))  # 官方吧台正面
front_src2 = still.crop((100, 940, 1820, 1080))

def make(top_src, front_img, W=2000, H=210, top_h=44, rim_h=8, seam=False, grain=0.0):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # 台面：石纹压暗
    top = top_src.resize((W, top_h), Image.LANCZOS)
    top = Image.eval(top, lambda v: int(v * 0.55))
    img.paste(top, (0, 0))
    d = ImageDraw.Draw(img)
    # 后沿亮线
    d.line([(0, 0), (W, 0)], fill=(150, 120, 105, 255), width=1)
    # 前沿小高光
    d.line([(0, top_h - 3), (W, top_h - 3)], fill=(120, 92, 85, 255), width=2)
    # 前面
    fh = H - top_h - rim_h
    f = front_img.resize((W, fh), Image.LANCZOS)
    f = Image.eval(f, lambda v: int(v * 0.95))
    img.paste(f, (0, top_h + rim_h))
    if grain > 0:
        g = wood.resize((W, fh), Image.LANCZOS)
        g = Image.eval(g, lambda v: int(v * grain))
        img.alpha_composite(g.convert("RGBA"), (0, top_h + rim_h))
    # 面板缝
    if seam:
        for x in range(400, W, 400):
            d.line([(x, top_h + rim_h), (x, H - 6)], fill=(0, 0, 0, 160), width=3)
            d.line([(x + 2, top_h + rim_h), (x + 2, H - 6)], fill=(60, 46, 56, 90), width=1)
    # 粉色霓虹唇线
    rim = Image.new("RGBA", (W, rim_h + 20), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.rectangle([0, 14, W, 14 + rim_h], fill=(255, 88, 168, 235))
    rim = rim.filter(ImageFilter.GaussianBlur(1.4))
    glow = Image.new("RGBA", (W, 44), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rectangle([0, 20, W, 24], fill=(255, 60, 150, 110))
    glow = glow.filter(ImageFilter.GaussianBlur(10))
    img.alpha_composite(glow, (0, top_h - 22))
    img.alpha_composite(rim, (0, top_h - 12))
    # 底部阴影
    sh = Image.new("RGBA", (W, 18), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    for i in range(18):
        sd.line([(0, i), (W, i)], fill=(0, 0, 0, int(170 * (i / 17))))
    img.alpha_composite(sh, (0, H - 18))
    # 左右渐暗
    grad = Image.new("L", (W, 1), 255)
    gp = grad.load()
    for x in range(W):
        e = min(x, W - 1 - x) / (W * 0.12)
        gp[x, 0] = int(255 * max(0.35, min(1.0, e)))
    mask = grad.resize((W, H)).convert("L")
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 90))
    img = Image.composite(Image.alpha_composite(img, dark), img, mask)
    return img

variants = [
    ("A_still", make(stone, front_src)),
    ("B_still_grain", make(stone, front_src, grain=0.10)),
    ("C_wide_grain_seam", make(stone, front_src2, grain=0.10, seam=True)),
    ("D_wood_front", make(stone, front_src, grain=0.22, seam=True)),
]
# 拼图
W2, H2 = 1600, 420
canvas = Image.new("RGB", (W2, H2), (40, 40, 46))
d = ImageDraw.Draw(canvas)
for i, (name, im) in enumerate(variants):
    # 显示尺寸 620x62
    disp = im.resize((1240, 130), Image.LANCZOS)
    y = 10 + i * 100
    # 背景棋盘
    for yy in range(y, y + 66, 22):
        for xx in range(10, 1250, 22):
            if ((xx - 10) // 22 + (yy - y) // 22) % 2 == 0:
                d.rectangle([xx, yy, xx + 21, yy + 21], fill=(70, 70, 76))
    canvas.paste(disp.resize((1240, 66), Image.LANCZOS), (10, y), disp.resize((1240, 66), Image.LANCZOS))
    d.text((1270, y + 20), name, fill=(240, 230, 245))
canvas.save(os.path.join(OUT, "counter_variants.png"))
# 单独导出 C
variants[2][1].save(os.path.join(OUT, "counter_C.png"))
print("ok")
