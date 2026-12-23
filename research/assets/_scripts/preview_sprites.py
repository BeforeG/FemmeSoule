# -*- coding: utf-8 -*-
"""Preview assets: local sprite overview, sprite slicing example, mouth overlay demo."""
import json, os, glob, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
SPR = os.path.join(ROOT, "export", "FemmeSoule", "sprites")
AM = os.path.join(ROOT, "export", "FemmeSoule", "asset_map")
PREV = os.path.join(ROOT, "research", "assets", "preview")
WORK = os.path.join(ROOT, "research", "assets", "_work")
FFMPEG = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
MOV = os.path.join(ROOT, "export", "FemmeSoule", "movies", "Content", "Bacchus", "Movie")
F_EN = r"C:\Windows\Fonts\arial.ttf"
F_ENB = r"C:\Windows\Fonts\arialbd.ttf"
F_CN = r"C:\Windows\Fonts\Deng.ttf"


def checker(w, h, s=16):
    yy, xx = np.mgrid[0:h, 0:w]
    c = (((yy // s) + (xx // s)) % 2)
    arr = np.zeros((h, w, 3), np.uint8)
    arr[c == 0] = (200, 200, 200)
    arr[c == 1] = (155, 155, 155)
    return Image.fromarray(arr)


def on_checker(im, maxw, maxh, s=16):
    im = im.convert("RGBA")
    ratio = min(maxw / im.width, maxh / im.height)
    im2 = im.resize((max(1, int(im.width * ratio)), max(1, int(im.height * ratio))), Image.LANCZOS)
    bg = checker(im2.width, im2.height, s)
    bg.paste(im2, (0, 0), im2)
    return bg


def main():
    os.makedirs(PREV, exist_ok=True)
    groups = []
    tex = os.path.join(SPR, "Texture")
    for folder in sorted(os.listdir(tex)):
        p = os.path.join(tex, folder)
        if not os.path.isdir(p):
            continue
        files = sorted(glob.glob(os.path.join(p, "**", "*.png"), recursive=True))
        if files:
            groups.append((folder, files))
    # ---------- sprite overview ----------
    TW, TH = 200, 132
    rows = []
    for name, files in groups:
        pick = files[:6]
        with Image.open(files[0]) as im0:
            size = im0.size
        rows.append((name, len(files), size, pick))
    W = 340 + 6 * TW + 12
    H = 60 + len(rows) * (TH + 26)
    sheet = Image.new("RGB", (W, H), (22, 22, 26))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(F_CN, 23)
    f = ImageFont.truetype(F_EN, 13)
    d.text((12, 12), "本地精灵素材 sprites\\Texture：11 组 / 160 张单帧 RGBA PNG（非 sprite sheet）", font=f_t, fill=(255, 236, 150))
    y = 60
    for name, n, size, files in rows:
        d.rectangle([0, y, 330, y + TH + 20], fill=(34, 34, 40))
        d.text((8, y + 8), name, font=f, fill=(235, 235, 245))
        d.text((8, y + 28), f"{n} 张 · {size[0]}x{size[1]} · RGBA", font=f, fill=(150, 205, 165))
        for j, fp in enumerate(files):
            im = Image.open(fp)
            th = on_checker(im, TW - 6, TH - 6, 10)
            sheet.paste(th, (340 + j * TW, y + 2))
            d.text((340 + j * TW + 3, y + 2), os.path.basename(fp).replace(".png", "")[-18:], font=f, fill=(255, 255, 120))
        y += TH + 26
    sheet.save(os.path.join(PREV, "sprites_overview.png"))
    print("WROTE sprites_overview.png", sheet.size)

    # ---------- slicing example ----------
    ex_rows = [
        ("单帧整张（不是图集）", os.path.join(tex, "T_FAM_RESULT_A_TYPEA_01", "BACK", "T_FAM_RESULT_A_TYPEA_01_BACK_0001.png")),
        ("BACK 层（身体）", os.path.join(tex, "T_FAM_RESULT_A_TYPEA_01", "BACK", "T_FAM_RESULT_A_TYPEA_01_BACK_0010.png")),
        ("FRONT 层（手臂/道具，叠在上层）", os.path.join(tex, "T_FAM_RESULT_A_TYPEA_01", "FRONT", "T_FAM_RESULT_A_TYPEA_01_FRONT_0010.png")),
    ]
    W2 = 900
    H2 = 60 + len(ex_rows) * 420
    sh = Image.new("RGB", (W2, H2), (22, 22, 26))
    dd = ImageDraw.Draw(sh)
    dd.text((12, 12), "精灵素材结构：每帧一张全画布 RGBA PNG；部分动作分 BACK + FRONT 两层叠放", font=ImageFont.truetype(F_CN, 22), fill=(255, 236, 150))
    y = 58
    for label, fp in ex_rows:
        im = Image.open(fp)
        th = on_checker(im, 760, 380, 20)
        sh.paste(th, (12, y))
        dd.text((12, y - 2), f"{label}   {os.path.basename(fp)}  {im.size}", font=f, fill=(210, 225, 255))
        y += 420
    sh.save(os.path.join(PREV, "sprite_slicing_example.png"))
    print("WROTE sprite_slicing_example.png", sh.size)

    # ---------- mouth overlay demo ----------
    # standby frame from mp4, chromakey, scaled to 1920x1080; mouth coords are on 3840x2160 -> /2
    mt = json.load(open(os.path.join(AM, "mouth_table.json"), encoding="utf-8"))
    clip = mt["Clips"][0]
    mp4 = os.path.join(MOV, "Fam", "STANDBY_A_TYPEA_20261014", "T_FAM_STANDBY_A_TYPEA_01", "T_FAM_STANDBY_A_TYPEA_01.mp4")
    out = os.path.join(WORK, "standby_key.png")
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", mp4,
                    "-vf", "select='eq(n\\,0)',chromakey=0x00FF00:0.12:0.04,scale=1920:1080:flags=area,format=rgba",
                    "-frames:v", "1", out], check=True)
    body = Image.open(out).convert("RGBA")
    mouthS = os.path.join(SPR, "Mouth", "T_FamMouth_STANDBY_A_TYPEA_01_A1.png")
    mouthL = os.path.join(SPR, "Mouth", "T_FamMouth_STANDBY_A_TYPEA_01_A2.png")
    panels = []
    for tag, mp, layer in [("no mouth", None, "SmallOpen"), ("A1 小张嘴", mouthS, "SmallOpen"), ("A2 大张嘴", mouthL, "LargeOpen")]:
        canvas = body.copy()
        info = clip[layer]
        # TexturePosition / TextureSize in 3840x2160 space -> /2 for 1920x1080
        tp = info["TexturePosition"]; ts = info["TextureSize"]
        tx = int(tp["X"].split(":")[1].strip()) if isinstance(tp, dict) else 0
        # parse the "X: 1864, Y: 846 (FIntPoint)" string
        def parse_xy(s):
            s = s.split("(")[0]
            parts = s.replace("X:", "").replace("Y:", "").split(",")
            return int(parts[0].strip()), int(parts[1].strip())
        tx, ty = parse_xy(tp)
        tw, th = parse_xy(ts)
        if mp:
            m = Image.open(mp).convert("RGBA")
            m = m.resize((max(1, tw // 2), max(1, th // 2)), Image.LANCZOS)
            canvas.alpha_composite(m, (tx // 2, ty // 2))
        # crop face area and enlarge
        crop = canvas.crop((760, 180, 1160, 580))
        bg = checker(crop.width, crop.height, 12)
        bg.paste(crop, (0, 0), crop)
        bg = bg.resize((bg.width, bg.height), Image.LANCZOS)
        panels.append((tag, bg))
    W3 = 40 + 3 * (400 + 20)
    H3 = 110 + 400 + 40
    sh3 = Image.new("RGB", (W3, H3), (22, 22, 26))
    d3 = ImageDraw.Draw(sh3)
    d3.text((12, 12), "口型叠加验证：Standby_A01 身体（mp4 绿幕抠像 1920x1080） + 本地 Mouth PNG（坐标按 3840 画布 /2）", font=ImageFont.truetype(F_CN, 15), fill=(255, 236, 150))
    x = 20
    for tag, im in panels:
        sh3.paste(im, (x, 70))
        d3.text((x, 74 + im.height), tag, font=f, fill=(220, 230, 255))
        x += im.width + 20
    sh3.save(os.path.join(PREV, "mouth_overlay_demo.png"))
    print("WROTE mouth_overlay_demo.png", sh3.size)

    # mouth coordinate table for docs/catalog
    coord = []
    for c in mt["Clips"]:
        def parse_xy(s):
            s = s.split("(")[0]
            parts = s.replace("X:", "").replace("Y:", "").split(",")
            return int(parts[0].strip()), int(parts[1].strip())
        s = c["SmallOpen"]; l = c["LargeOpen"]
        coord.append({
            "clip": c["ClipName"], "frames": c["FrameCount"], "fps": c["FrameRate"],
            "A1": parse_xy(s["TexturePosition"]), "A2": parse_xy(l["TexturePosition"]),
            "FrameOffsetY_A1": s["FrameOffsetY"][:3], "FrameOffsetY_A2": l["FrameOffsetY"][:3],
        })
    json.dump(coord, open(os.path.join(WORK, "mouth_coords.json"), "w"), ensure_ascii=False, indent=1)
    for c in coord:
        print(c)

    # mouth atlas preview (24 pngs on checkerboard)
    mouths = sorted(glob.glob(os.path.join(SPR, "Mouth", "*.png")))
    CW = 24
    cols = 8
    rows = (len(mouths) + cols - 1) // cols
    cell = 180
    sh4 = Image.new("RGB", (cols * cell + 20, rows * (cell + 30) + 50), (22, 22, 26))
    d4 = ImageDraw.Draw(sh4)
    d4.text((12, 10), "本地 Mouth 口型 PNG（24 张，小图、按 mouth_table 坐标贴到脸上）", font=ImageFont.truetype(F_CN, 18), fill=(255, 236, 150))
    for i, mp in enumerate(mouths):
        im = Image.open(mp)
        th = on_checker(im, cell - 10, cell - 10, 10)
        x = 10 + (i % cols) * cell
        y = 44 + (i // cols) * (cell + 30)
        sh4.paste(th, (x, y))
        d4.text((x + 2, y + th.height + 2), os.path.basename(mp).replace("T_FamMouth_", "").replace(".png", "")[:26], font=ImageFont.truetype(F_EN, 10), fill=(255, 255, 120))
    sh4.save(os.path.join(PREV, "mouth_atlas.png"))
    print("WROTE mouth_atlas.png", sh4.size)


if __name__ == "__main__":
    main()
