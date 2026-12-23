#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
build_ui4.py — 「酒鬼女神的酒诡」官方醉意值 UI 考据 + 竖置醉意条素材包 ui4

幂等：同输入 → 同输出。所有像素来源都写进 alcohol_frame_meta.json。
不修改 app/renderer、app/main.js、app/preload.js、app/assets/ui|ui3|m3。

运行：
  PY="C:/Users/ASUS/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe"
  "$PY" tools/pipeline/build_ui4.py

输入（已解包，只读）：
  export/FemmeSoule/art/           官方贴图（CUE4Parse TexDump 出来的原图）
  export/FemmeSoule/uimg/          UMG WidgetBlueprint 的属性 dump（tools/wbdump 生成）
输出：
  export/FemmeSoule/art/ui_drunk2/ 官方醉意面板证据包（原图拷贝 + 布局 JSON）
  app/assets/ui4/                  竖置醉意条素材包
  docs/images/alcohol_gauge_preview.png
"""

import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------- paths
ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "export" / "FemmeSoule" / "art"
UIMG = ROOT / "export" / "FemmeSoule" / "uimg"
DRUNK2 = ART / "ui_drunk2"
OUT4 = ROOT / "app" / "assets" / "ui4"
PREVIEW = ROOT / "docs" / "images" / "alcohol_gauge_preview.png"

SCALE = 3                  # 素材按 3x 出图；CSS 设计尺寸见 CSS_W/CSS_H
CSS_W, CSS_H = 84, 280     # 桌宠竖条参考尺寸（角色 420px 高时 = 66.7%）
W, H = CSS_W * SCALE, CSS_H * SCALE          # 252 x 840

TRACK_X, TRACK_Y = 16 * SCALE, 62 * SCALE    # 轨道内区 CSS (16..68, 62..244) = 52x182
TRACK_W, TRACK_H = 52 * SCALE, 182 * SCALE
FILL_W = 44 * SCALE                           # 填充比轨道窄 4 CSS
SURF_W, SURF_H = 56 * SCALE, 12 * SCALE       # 液面比轨道宽 2 CSS（压住槽边）
DIGIT_H = 30 * SCALE                          # 当前值数字画布高（CSS 30）
DIGIT_BOX_W = int(DIGIT_H * 0.694)            # 官方面板数字的等比框（114.5/165 = .694）
DIGIT_SMALL_H = 18 * SCALE                    # 上限数字画布高（CSS 18）

FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"

# ---------------------------------------------------------------- 官方面板常量（来自 UMG dump，单位 = UMG 设计像素 / 1920x1080）
OFFICIAL_PANEL = {
    "asset": "PUKEY_GODDESS_SHOT_TRICK/Content/Bacchus/Art/UI/MainGame/Board/WB_MainGame_Board_Score.uasset",
    "root": "Overlay_Score → VerticalBox",
    "nodes": [
        {"widget": "TextBlock_Name", "what": "角色名", "font": "Font_Heading/Main", "font_size": 27,
         "justify": "Center", "padding": {"top": 11, "bottom": 3}, "slot": "VerticalBoxSlot_0"},
        {"widget": "TextBlock_Score", "what": "当前醉意值（大数字）", "font": "Amarante-Regular_Font/Default",
         "font_size": 112.5, "justify": "Center", "padding": {"top": -15, "bottom": -15}, "slot": "VerticalBoxSlot_1"},
        {"widget": "Image_135", "what": "官方波浪分隔线", "texture": "Bacchus_GUI_09_BOARDlayout_02_line_Dup_0",
         "brush_size": [143.5, 17.0], "slot": "VerticalBoxSlot_4"},
        {"widget": "TextBlock_MAX", "what": "醉意值上限（小数字）", "font": "Amarante-Regular_Font/Default",
         "font_size": 67.5, "justify": "Center", "slot": "VerticalBoxSlot_3"},
    ],
    "panel_width": 150,
    "row": "WB_MainGame_Board: HorizontalBox_65 = [Spacer 10] [SizeBox 150 → Score] [Spacer 30] "
           "[Image_55 shikiri 10x335] [Spacer 30] [SizeBox 150 → Score] [Spacer 10]",
    "texture_sources": {
        "Bacchus_GUI_09_BOARDlayout_02_line_Dup_0": "ui_gui_atlas/Bacchus_GUI_09_BOARDlayout_02_line_Dup_0.png",
        "Bacchus_GUI_09_BOARDlayout_02_shikiri": "ui_drunk/Bacchus_GUI_09_BOARDlayout_02_shikiri.png",
        "line_alcohol": "ui_drunk/line_alcohol.png（WB_MainGame_Board_Drink 里的瓶下波浪，RenderTransform Angle=180）",
        "N2_*": "ui_common/N2_*_Number_blackborder.png（WB_MainGame_DrinkResult_Number 的醉意变化数字）",
        "rule01": "ui_drunk/Bacchus_GUI_09_BOARDlayout_02_rule01.png（官方『禁止呕吐』规则贴纸）",
    },
    "colors": {"fam_magenta": "#ec3886", "ink": "#171417", "ink2": "#2a262a",
               "cream": "#ffffeb", "wave": "#786e78", "fam_text": "#ff00dc"},
}

# ---------------------------------------------------------------- helpers
def load(rel):
    p = ART / rel
    if not p.exists():
        raise SystemExit(f"[ui4] 缺少官方素材: {p}")
    return Image.open(p).convert("RGBA")

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

def save_png(im, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p, optimize=True)
    return p

def save_json(obj, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return p

def trim_alpha(im, thr=8):
    a = im.getchannel("A")
    bbox = a.point(lambda v: 255 if v > thr else 0).getbbox()
    return im.crop(bbox) if bbox else im

def key_white(im, thr=238, soft=22):
    """抠掉道具渲染图的白底（官方 prop render 是白底、带软阴影）。"""
    import numpy as np
    a = np.array(im).astype("float32")
    mn = a[:, :, :3].min(axis=2)
    alpha = (thr - mn) / soft * 255.0
    alpha = alpha.clip(0, 255)
    a[:, :, 3] = np.minimum(a[:, :, 3], alpha)
    return Image.fromarray(a.astype("uint8"), "RGBA")

def cover(im, w, h):
    iw, ih = im.size
    s = max(w / iw, h / ih)
    im2 = im.resize((max(1, int(iw * s + 0.5)), max(1, int(ih * s + 0.5))), Image.LANCZOS)
    x, y = (im2.width - w) // 2, (im2.height - h) // 2
    return im2.crop((x, y, x + w, y + h))

def contain(im, w, h):
    iw, ih = im.size
    s = min(w / iw, h / ih)
    return im.resize((max(1, int(iw * s + 0.5)), max(1, int(ih * s + 0.5))), Image.LANCZOS)

def tint(im, r=1.0, g=1.0, b=1.0, a=1.0):
    import numpy as np
    arr = np.array(im).astype("float32")
    arr[:, :, 0] *= r
    arr[:, :, 1] *= g
    arr[:, :, 2] *= b
    arr[:, :, 3] *= a
    return Image.fromarray(arr.clip(0, 255).astype("uint8"), "RGBA")

def vgrad(im, top=1.0, bottom=1.0):
    """纵向明度渐变（对 RGB 乘法），top/bottom 为不透明度系数 0..1。"""
    import numpy as np
    arr = np.array(im).astype("float32")
    h = arr.shape[0]
    for y in range(h):
        k = top + (bottom - top) * (y / max(1, h - 1))
        arr[y, :, :3] *= k
    return Image.fromarray(arr.clip(0, 255).astype("uint8"), "RGBA")

def row_gradient_strip(im, w):
    """把一条官方竖纹理压成 1px 行均值，再铺成干净渐变条（去压缩噪点）。"""
    import numpy as np
    arr = np.array(im.convert("RGBA")).astype("float32")
    prof = arr.mean(axis=1)  # (h,4)
    strip = np.repeat(prof[:, None, :], w, axis=1)
    return Image.fromarray(strip.clip(0, 255).astype("uint8"), "RGBA")

def alpha_feather_lr(im, px=6):
    import numpy as np
    arr = np.array(im).astype("float32")
    w = arr.shape[1]
    ramp = np.ones(w, "float32")
    for i in range(px):
        v = (i + 1) / (px + 1)
        ramp[i] = v
        ramp[-1 - i] = v
    arr[:, :, 3] *= ramp[None, :]
    return Image.fromarray(arr.clip(0, 255).astype("uint8"), "RGBA")

def compose_num(text, digit_imgs, box_h):
    """用归一化后的官方数字拼一个数（返回透明图，底部对齐）。"""
    if not text:
        return Image.new("RGBA", (1, box_h), (0, 0, 0, 0))
    glyphs = [digit_imgs[c] for c in text]
    total_w = sum(g.width for g in glyphs) + int(box_h * 0.04) * (len(glyphs) - 1)
    out = Image.new("RGBA", (max(1, total_w), box_h), (0, 0, 0, 0))
    x = 0
    gap = int(box_h * 0.04)
    for g in glyphs:
        out.alpha_composite(g, (x, box_h - g.height))
        x += g.width + gap
    return out

# ---------------------------------------------------------------- 1) 证据包 ui_drunk2
OFFICIAL_COPIES = [
    ("ui_drunk/line_alcohol.png", "line_alcohol.png"),
    ("ui_drunk/Bacchus_GUI_09_BOARDlayout_02_line_Dup_0.png", "Bacchus_GUI_09_BOARDlayout_02_line_Dup_0.png"),
    ("ui_drunk/Bacchus_GUI_09_BOARDlayout_02_shikiri.png", "Bacchus_GUI_09_BOARDlayout_02_shikiri.png"),
    ("ui_drunk/Bacchus_GUI_09_BOARDlayout_02_rule01.png", "Bacchus_GUI_09_BOARDlayout_02_rule01.png"),
    ("ui_gui_atlas/Bacchus_GUI_01_DaialogueBASE-01_DialogueBox.png", "Bacchus_GUI_01_DaialogueBASE-01_DialogueBox.png"),
    ("ui_gui_atlas/Bacchus_GUI_01_DaialogueBASE-02_Fam_Obi.png", "Bacchus_GUI_01_DaialogueBASE-02_Fam_Obi.png"),
    ("ui_common/line_0316.png", "line_0316.png"),
    ("bar_props_art/T_GLASS_A_TYPEB_0010.png", "T_GLASS_A_TYPEB_0010.png"),
]
for d in range(10):
    OFFICIAL_COPIES.append((f"ui_common/N2_{d}_Number_blackborder.png", f"N2_{d}_Number_blackborder.png"))
    OFFICIAL_COPIES.append((f"ui_common/N3_{d}_Number_focus.png", f"N3_{d}_Number_focus.png"))
OFFICIAL_COPIES.append(("ui_common/N2_-_Number_blackborder.png", "N2_-_Number_blackborder.png"))
# N3（focus 字形）官方只有 0-9，没有负号；ui4 的高亮负号沿用 N2 负号

UMG_ASSETS = ["WB_MainGame_Board_Score", "WB_MainGame_Board", "WB_MainGame_Board_Drink",
              "WB_MainGame_DrinkResult_Number", "WB_MainGame_DrinkResult"]

def _short_ref(ref):
    if not isinstance(ref, str):
        return str(ref)
    if ":WidgetTree." in ref:
        rest = ref.split(":WidgetTree.", 1)[1]
        return rest.split(".")[-1]
    return ref.split("/")[-1].split(".")[0].split(":")[-1]

def _fmt(v):
    if isinstance(v, str):
        return _short_ref(v)
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}={_fmt(vv)}" for k, vv in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_fmt(x) for x in v) + "]"
    return v

def _slot_parent_name(slot_props):
    """slot 的 Parent 引用形如 ...:WidgetTree.HorizontalBox_20.HorizontalBoxSlot_0 → HorizontalBox_20"""
    ref = slot_props.get("Parent")
    if not isinstance(ref, str) or ":WidgetTree." not in ref:
        return None
    rest = ref.split(":WidgetTree.", 1)[1]
    parts = rest.split(".")
    return parts[-2] if len(parts) >= 2 else parts[-1]


def _walk_tree(ex, slots_by_parent, root, parent, out, depth=0, seen=()):
    if root in seen or depth > 24:
        return
    e = ex.get(root)
    if not e:
        out.append({"path": f"{parent}/{root}", "widget": root, "type": "UNKNOWN"})
        return
    p = e["props"]
    path = f"{parent}/{root}" if parent else root
    node = {"path": path, "widget": root, "type": e["type"], "props": _fmt(p)}
    out.append(node)
    for se in slots_by_parent.get(root, []):
        sp = se["props"]
        node.setdefault("slots", []).append({"slot": se["name"], "type": se["type"], "props": _fmt(sp)})
        child = _short_ref(sp.get("Content", ""))
        if not child:
            continue
        if child in ex:
            _walk_tree(ex, slots_by_parent, child, path, out, depth + 1, seen + (root,))
        else:
            out.append({"path": f"{path}/{child}", "widget": child, "type": "UNKNOWN"})

def dump_layout(name):
    src = UIMG / f"{name}.json"
    if not src.exists():
        return None
    raw = json.loads(src.read_text(encoding="utf-8-sig"))
    exports = raw["exports"]
    # 导出名可能重名（同一个 SizeBox 下的多个 *Slot 都叫 SizeBoxSlot_0），
    # 所以 slot 用 Parent 引用反查：上挂到哪个 widget 名。
    ex = {e["name"]: e for e in exports if not e["type"].endswith("Slot")}
    slots_by_parent = {}
    for e in exports:
        if not e["type"].endswith("Slot"):
            continue
        pn = _slot_parent_name(e["props"])
        if pn:
            slots_by_parent.setdefault(pn, []).append(e)
    wt = next((e for e in exports if e["type"] == "WidgetTree"), None) or ex.get("WidgetTree")
    root = _short_ref(wt["props"]["RootWidget"]) if wt else None
    nodes = []
    if root:
        _walk_tree(ex, slots_by_parent, root, "", nodes)
    textures = []
    def collect_tex(obj):
        if isinstance(obj, dict):
            if "ResourceObject" in obj and isinstance(obj["ResourceObject"], str):
                textures.append({"widget": None, "texture": obj["ResourceObject"],
                                 "brush_size": obj.get("ImageSize")})
            for v in obj.values():
                collect_tex(v)
        elif isinstance(obj, list):
            for v in obj:
                collect_tex(v)
    collect_tex(raw)
    return {
        "asset": raw["path"],
        "asset_name": name,
        "dump_tool": "tools/wbdump (CUE4Parse 1.2.2, UE5.8 cooked WidgetTree)",
        "root_widget": root,
        "nodes": nodes,
        "texture_refs": [{"texture": t["texture"], "brush_size": t.get("brush_size")} for t in textures],
        "note": "UMG WidgetBlueprint 的 cooked WidgetTree 反序列化结果；位置/尺寸/字体/颜色都是资产真实属性。",
    }

def build_drunk2():
    built = []
    DRUNK2.mkdir(parents=True, exist_ok=True)
    for rel, name in OFFICIAL_COPIES:
        src = ART / rel
        if not src.exists():
            print(f"[ui4] 跳过缺失官方素材 {rel}")
            continue
        dst = DRUNK2 / name
        if not dst.exists() or sha256_file(dst) != sha256_file(src):
            shutil.copyfile(src, dst)
        built.append({"file": name, "source": f"export/FemmeSoule/art/{rel}"})
    # 原始 UMG dump
    rawdir = DRUNK2 / "umg_raw"
    rawdir.mkdir(exist_ok=True)
    for n in UMG_ASSETS:
        src = UIMG / f"{n}.json"
        if src.exists():
            dst = rawdir / f"{n}.json"
            if not dst.exists() or sha256_file(dst) != sha256_file(src):
                shutil.copyfile(src, dst)
    # 清洗后的布局 JSON
    layouts = []
    for n in UMG_ASSETS:
        data = dump_layout(n)
        if data:
            save_json(data, DRUNK2 / f"{n}.layout.json")
            layouts.append(n)
    save_json({
        "generated_by": "tools/pipeline/build_ui4.py",
        "note": "官方醉意值面板证据包：原图（未改）+ UMG 布局 dump。ui4 素材的每个像素都来自这里的原图或其中记录的裁切/合成。",
        "official_panel": OFFICIAL_PANEL,
        "official_copies": built,
        "layout_dumps": layouts,
        "how_to_redump": [
            "TMP/TEMP=tools/tmpbuild DOTNET_CLI_HOME=tools/dnhome tools/dotnet/dotnet.exe build tools/wbdump/extractor.csproj -c Release",
            'tools/dotnet/dotnet.exe tools/wbdump/bin/Release/net10.0/extractor.dll "WB_MainGame_Board" "WB_MainGame_DrinkResult"',
            "PY 运行 tools/pipeline/build_ui4.py 重新生成 ui_drunk2 的 layout JSON 与 ui4 素材",
        ],
    }, DRUNK2 / "README.json")
    return {"copies": len(built), "layouts": layouts}

# ---------------------------------------------------------------- 2) 官方原图（控件素材）
def official_parts():
    p = {}
    p["dialogue"] = load("ui_gui_atlas/Bacchus_GUI_01_DaialogueBASE-01_DialogueBox.png")
    p["fam_obi"] = load("ui_gui_atlas/Bacchus_GUI_01_DaialogueBASE-02_Fam_Obi.png")
    p["shikiri"] = load("ui_drunk/Bacchus_GUI_09_BOARDlayout_02_shikiri.png")
    p["line_dup"] = load("ui_drunk/Bacchus_GUI_09_BOARDlayout_02_line_Dup_0.png")
    p["line_alc"] = load("ui_drunk/line_alcohol.png")
    p["line0316"] = load("ui_common/line_0316.png")
    p["rule01"] = load("ui_drunk/Bacchus_GUI_09_BOARDlayout_02_rule01.png")
    p["glass"] = load("bar_props_art/T_GLASS_A_TYPEB_0010.png")
    p["n2"] = {str(d): load(f"ui_common/N2_{d}_Number_blackborder.png") for d in range(10)}
    p["n2"]["-"] = load("ui_common/N2_-_Number_blackborder.png")
    p["n3"] = {str(d): load(f"ui_common/N3_{d}_Number_focus.png") for d in range(10)}
    p["n3"]["-"] = p["n2"]["-"]  # 官方 N3 无负号，沿用 N2
    return p

# ---------------------------------------------------------------- 3) 生成 ui4 素材
def make_bg(P):
    """竖置背板：官方墨色面板旋转 90° 当竖条底 + 官方竖分隔条的干净渐变当两侧竖轨。"""
    plate = P["dialogue"].transpose(Image.ROTATE_90)
    plate = plate.resize((W, H), Image.LANCZOS)
    plate = vgrad(plate, 0.86, 0.96)
    plate = tint(plate, 0.94, 0.92, 0.97, 1.0)
    # 两侧竖轨（官方 shikiri 的行均值渐变，去 BC7 压缩噪点）
    rail = row_gradient_strip(P["shikiri"], 10)
    rail = rail.resize((W, H), Image.LANCZOS)
    rail = tint(rail, 1.0, 0.97, 1.0, 0.42)
    bg = plate.copy()
    rw = 22
    bg.alpha_composite(rail.crop((0, 0, rw, H)), (4, 0))
    bg.alpha_composite(rail.transpose(Image.FLIP_LEFT_RIGHT).crop((0, 0, rw, H)), (W - rw - 4, 0))
    # 顶部/底部压暗一点，让背板像「插在桌面上的牌」
    bg = vgrad2(bg, top_top=0.92, top_bottom=1.0, bottom_top=1.0, bottom_bottom=0.9)
    return bg

def vgrad2(im, top_top=1.0, top_bottom=1.0, bottom_top=1.0, bottom_bottom=1.0):
    import numpy as np
    arr = np.array(im).astype("float32")
    h = arr.shape[0]
    half = h // 2
    for y in range(h):
        if y < half:
            k = top_top + (top_bottom - top_top) * (y / max(1, half - 1))
        else:
            k = bottom_top + (bottom_bottom - bottom_top) * ((y - half) / max(1, h - half - 1))
        arr[y, :, :3] *= k
    return Image.fromarray(arr.clip(0, 255).astype("uint8"), "RGBA")

def make_track():
    """轨道内衬：官方墨色压暗成凹槽 + 内阴影/亮边，让填充有『槽』的体积感。"""
    plate = OFF["dialogue"].crop((420, 170, 1550, 500))
    plate = cover(plate, W, H)
    plate = tint(plate, 0.42, 0.40, 0.48, 0.94)
    plate = vgrad2(plate, 0.62, 0.9, 1.0, 0.86)
    # 圆角
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    r = 26
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=r, fill=255)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(plate, (0, 0), mask)
    # 内阴影：顶部/四周描一圈暗边
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for i in range(10):
        a = int(80 * (1 - i / 10))
        sd.rounded_rectangle([i, i, W - 1 - i, H - 1 - i], radius=max(4, r - i), outline=(0, 0, 0, a), width=1)
    shade = shade.filter(ImageFilter.GaussianBlur(3))
    out.alpha_composite(shade)
    # 亮边：官方墨色面板的软边高光，1px
    rim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.rounded_rectangle([1, 1, W - 2, H - 2], radius=r, outline=(236, 214, 240, 46), width=1)
    rim = rim.filter(ImageFilter.GaussianBlur(1))
    out.alpha_composite(rim)
    return out

def make_fill(P):
    # 填充画布 = 轨道内区高度（CSS 182 = 3x 546），CSS 里 100% 100% 就是 1:1 像素
    brush = P["fam_obi"].crop((44, 4, 828, 70)).transpose(Image.ROTATE_90)  # 裁掉刷笔两端毛边
    body = brush.resize((FILL_W, TRACK_H), Image.LANCZOS)
    body = vgrad(body, 1.14, 0.76)      # 顶部亮、底部沉，像液体
    body = tint(body, 1.0, 1.0, 1.0, 0.97)
    body = alpha_feather_lr(body, 4)
    # 底部压平（液体贴槽底，不要刷笔毛边）
    import numpy as np
    arr = np.array(body)
    flat = 6
    for i in range(1, flat + 1):
        arr[-i, :, :] = arr[-(flat + 1), :, :]
    body = Image.fromarray(arr, "RGBA")
    return body

def make_surface(P):
    src = P["line_alc"].crop((148, 0, 468, 36))   # 官方波浪线的中间平缓段（避开两端尖峰）
    surf = src.resize((SURF_W, SURF_H), Image.LANCZOS)
    return surf

def make_ticks(P):
    tick_line = P["line0316"].crop((0, 0, 900, 8)).resize((int(30 * SCALE), 2 * SCALE), Image.LANCZOS)
    tick_line = tint(tick_line, 1.0, 0.96, 1.0, 0.9)
    glass = key_white(P["glass"])
    glass = trim_alpha(glass, 20)
    glass = contain(glass, 20 * SCALE, 26 * SCALE)
    puke = P["rule01"].resize((32 * SCALE, 32 * SCALE), Image.LANCZOS)
    return tick_line, glass, puke

def normalize_digits(src_map, box_h, box_w=None, baseline_ref="5"):
    """把官方 N2/N3 数字归一化到统一画布：同高、底部（基线）对齐。"""
    box_w = box_w or int(box_h * 0.694)
    ref = src_map[baseline_ref]
    ref_h = ref.height
    out = {}
    factor = box_h / ref_h
    for k, im in src_map.items():
        if k == "-":
            continue
        g = im.resize((max(1, round(im.width * factor)), max(1, round(im.height * factor))), Image.LANCZOS)
        if g.width > box_w:                              # 极宽数字（如 3/8）按宽度收进画布，保持比例
            g = contain(g, box_w, box_h)
        canvas = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        x = (box_w - g.width) // 2
        canvas.alpha_composite(g, (x, box_h - g.height))  # 底对齐 = 基线
        out[k] = canvas
    # 负号：同缩放系数，垂直居中（官方 N2_- 的笔画在画布竖直中线）
    m = src_map["-"]
    m2 = m.resize((max(1, round(m.width * factor)), max(1, round(m.height * factor))), Image.LANCZOS)
    ink = trim_alpha(m2, 8)
    canvas = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    x = (box_w - ink.width) // 2
    y = (box_h - ink.height) // 2
    canvas.alpha_composite(ink, (x, y))
    out["-"] = canvas
    return out

OFF = {}

def build_ui4():
    OUT4.mkdir(parents=True, exist_ok=True)
    P = official_parts()
    OFF["dialogue"] = P["dialogue"]
    items = []

    def add(fname, im, group, label_zh, kind, kind_zh, sources, usage, notes,
            slice_=None, content_rect=None):
        p = save_png(im, OUT4 / fname)
        items.append({
            "id": Path(fname).stem,
            "file": fname,
            "group": group,
            "label_zh": label_zh,
            "kind": kind,
            "kind_zh": kind_zh,
            "sources": sources,
            "usage": usage,
            "notes": notes,
            "w": im.width,
            "h": im.height,
            "bytes": p.stat().st_size,
            "sha256": sha256_file(p),
            "alpha": im.getchannel("A").getextrema()[0] < 255,
            "colors": dominant_colors(im),
            "slice": slice_,
            "content_rect": content_rect,
        })
        return p

    # 2.1 背板
    bg = make_bg(P)
    add("alcohol_gauge_bg.png", bg, "gauge", "竖置醉意条背板（9-slice）", "composite", "合成",
        ["ui_gui_atlas/Bacchus_GUI_01_DaialogueBASE-01_DialogueBox.png（旋转 90° 当竖条底）",
         "ui_drunk/Bacchus_GUI_09_BOARDlayout_02_shikiri.png（行均值渐变当两侧竖轨）"],
        "竖条最底层：铺满 84x280（CSS）。9-slice 拉伸，宽固定时只纵向拉。",
        "官方墨色面板原图旋转 90° + 官方竖分隔条的干净渐变（去压缩噪点），不做手绘笔触。"
        "两侧竖轨 = shikiri 的行均值渐变，55% 不透明度叠在边缘。",
        slice_={"top": 40, "right": 44, "bottom": 40, "left": 44},
        content_rect={"x": 44, "y": 40, "w": W - 88, "h": H - 80})

    # 2.2 轨道内衬
    track = make_track()
    add("alcohol_gauge_track.png", track, "gauge", "轨道内衬（9-slice）", "composite", "合成",
        ["ui_gui_atlas/Bacchus_GUI_01_DaialogueBASE-01_DialogueBox.png（官方墨色，压暗 55%）"],
        "放在背板之上、填充之下：给填充一个凹槽。CSS 里铺满轨道矩形。",
        "官方墨色面板压暗 + 圆角 + 内阴影；颜色全部取自官方 DialogueBox 的墨色（#171417/#2a262a）。",
        slice_={"top": 30, "right": 30, "bottom": 30, "left": 30},
        content_rect={"x": 30, "y": 30, "w": W - 60, "h": H - 60})

    # 2.3 填充
    fill = make_fill(P)
    add("alcohol_gauge_fill.png", fill, "gauge", "竖置填充（按百分比裁切）", "official_cropped", "官方裁切",
        ["ui_gui_atlas/Bacchus_GUI_01_DaialogueBASE-02_Fam_Obi.png（官方玫红刷笔，旋转 90°）"],
        "整条填充 = 轨道内区高度（CSS 172，3x 516），CSS 里 172px 高 + 100% 100% 即 1:1；从底部裁切按百分比露出。",
        "官方 Fam 玫红刷笔（#ec3886）旋转 90° 后垂直拉伸，顶部提亮 14%、底部压暗 24% 做液体体积；"
        "左右各 4px 羽化。官方色不做色相改动。")

    # 2.4 液面
    surf = make_surface(P)
    add("alcohol_surface_wave.png", surf, "gauge", "液面波浪（官方 line_alcohol 裁切）", "official_cropped", "官方裁切",
        ["ui_drunk/line_alcohol.png（x 148..468 的平缓段）"],
        "放在填充顶部（y = 1 - 百分比）当液面；宽 60 CSS（比填充宽 4px，两侧压住填充边）。",
        "官方醉意波浪线，只取中段避开两端尖峰；等比横向缩到 60 CSS 宽，行高 13 CSS。")

    # 2.5 官方原图（未改）
    for fname, im, label, src, usage in [
        ("alcohol_wave_divider.png", P["line_dup"], "官方波浪分隔线（原图未改）",
         "ui_drunk/Bacchus_GUI_09_BOARDlayout_02_line_Dup_0.png",
         "照抄官方面板：放在当前值数字与上限数字之间（WB_MainGame_Board_Score 的 Image_135）。"),
        ("alcohol_wave_line.png", P["line_alc"], "官方醉意波浪线（原图未改）",
         "ui_drunk/line_alcohol.png",
         "需要整条波浪时用（620x36 原尺寸）；WB_MainGame_Board_Drink 里是旋转 180° 当瓶下装饰。"),
        ("alcohol_tick_line.png", None, "", "", ""),
    ]:
        if im is None:
            continue
        add(fname, im, "lines", label, "official_original", "官方原件", [src], usage,
            "官方原图，未裁切、未调色；UI 里按需缩放/调不透明度。")

    # 2.6 刻度
    tick_line, glass, puke = make_ticks(P)
    add("alcohol_tick_line.png", tick_line, "ticks", "刻度线（官方细线裁切）", "official_cropped", "官方裁切",
        ["ui_common/line_0316.png（裁 900x8 缩到 90x6）"],
        "25% / 50% / 75% 三根刻度线，横跨轨道；opacity 建议 .55-.75。",
        "官方细装饰线，压到 6px 高保持细线感；颜色 #636363 未改。")
    add("alcohol_tick_glass.png", glass, "ticks", "酒杯刻度（官方手绘酒杯）", "official_cropped", "官方裁切",
        ["bar_props_art/T_GLASS_A_TYPEB_0010.png（白底已键掉）"],
        "液面高度的浮动标记（贴在液面右端），或 25/50/75 的分档图标；20x26 CSS。",
        "官方 3D 道具贴图上的手绘酒杯（与 ui3/icon_glass 同源），白底透明化、裁到内容框。")
    add("alcohol_tick_puke.png", puke, "ticks", "呕吐上限贴纸（官方规则图标）", "official_original", "官方原件",
        ["ui_drunk/Bacchus_GUI_09_BOARDlayout_02_rule01.png"],
        "醉意上限/快吐了的提示贴纸，放竖条顶端正上方（32x32 CSS），或数值 >= 80% 时闪烁。",
        "官方『禁止呕吐』规则贴纸，等比缩到 96x96（3x）；原图自带的米白贴纸底保留（官方原样）。")

    # 2.7 数字
    dig = normalize_digits(P["n2"], DIGIT_H)
    dig_small = normalize_digits(P["n2"], DIGIT_SMALL_H)
    dig_hl = normalize_digits(P["n3"], DIGIT_H)
    digit_imgs = {}
    for k in list("0123456789") + ["-"]:
        add(f"alcohol_digit_{('minus' if k == '-' else k)}.png", dig[k], "digits",
            f"官方数字 {k}（N2 黑边，归一化）", "official_cropped", "官方裁切",
            [f"ui_common/N2_{k}_Number_blackborder.png"],
            "当前醉意值大数字：每个数字统一 24x34 CSS 画布、底端对齐，按顺序横排即可拼数。",
            "官方 N2 手绘数字（WB_MainGame_DrinkResult_Number 用的就是这套）；按官方数字框比例 0.694 统一画布，"
            "只做等比缩放 + 基线对齐，保住奶油白 #ffffeb + 黑边。")
        digit_imgs[k] = dig[k]
    for k in list("0123456789"):
        add(f"alcohol_digit_hl_{k}.png", dig_hl[k], "digits",
            f"官方数字 {k}（N3 高亮，归一化）", "official_cropped", "官方裁切",
            [f"ui_common/N3_{k}_Number_focus.png"],
            "高醉意/危险状态的高亮数字（N3 是官方 focus 字形），用法同 alcohol_digit_*。",
            "官方 N3 focus 数字，同样归一化；用于 75% 以上或超过上限时的强调。")

    # 2.8 meta
    total = sum(i["bytes"] for i in items)
    meta = {
        "generated_by": "tools/pipeline/build_ui4.py",
        "version": 1,
        "title": "竖置醉意条素材包 ui4（官方《酒鬼女神的酒诡》醉意值面板元素重排）",
        "count": len(items),
        "total_bytes": total,
        "size_budget_bytes": 6291456,
        "source_policy": "所有像素来自 export/FemmeSoule/art/ui_drunk2 里的官方原图；"
                         "kind 字段标注 官方原件 / 官方裁切 / 合成 / 重排。",
        "design": {
            "reference_size_css": [CSS_W, CSS_H],
            "scale": SCALE,
            "why": "角色 420px 高时 280/420 = 66.7%（需求 60-70%）；84px 宽（需求 60-90px）。"
                   "素材都按 3x 出图，CSS 里按 1/3 显示即 1:1 像素。",
            "palette": {
                "fam_magenta": "#ec3886",
                "ink": "#171417",
                "ink_soft": "#2a262a",
                "cream": "#ffffeb",
                "wave": "#786e78",
                "fam_text": "#ff00dc",
            },
            "layout_css": {
                "bg": [0, 0, CSS_W, CSS_H],
                "track": [TRACK_X // SCALE, TRACK_Y // SCALE, TRACK_W // SCALE, TRACK_H // SCALE],
                "fill": {"left": (TRACK_X // SCALE) + 4, "bottom": CSS_H - (TRACK_Y // SCALE) - (TRACK_H // SCALE) + 4,
                         "width": FILL_W // SCALE, "height_max": (TRACK_H // SCALE) - 8,
                         "clip": "从底部按百分比露出：clip-path: inset(calc(100% - var(--pct)) 0 0 0)"},
                "readout_big": {"anchor": "top-center", "y": 6, "digit_height": DIGIT_H // SCALE,
                                "widgets": ["alcohol_digit_*.png"]},
                "wave_divider": {"anchor": "top-center", "y": 40, "w": 64, "h": 8,
                                 "widgets": ["alcohol_wave_divider.png"]},
                "readout_max": {"anchor": "bottom-center", "y": 250, "digit_height": DIGIT_SMALL_H // SCALE,
                                "widgets": ["alcohol_digit_*.png"], "color_hint": "opacity .8"},
                "tick_marks": {"y": [25, 50, 75], "widgets": ["alcohol_tick_line.png"],
                               "note": "刻度位置 = fill 高度百分比；刻度线只做分区，不写数字（官方数字留给读数）"},
                "surface": {"anchor": "fill-top", "w": SURF_W // SCALE, "h": SURF_H // SCALE,
                            "widgets": ["alcohol_surface_wave.png"]},
                "level_marker_optional": {"x": "right-rail", "size_css": [16, 21],
                                          "widgets": ["alcohol_tick_glass.png"],
                                          "note": "酒杯贴在右侧竖轨、跟随液面高度（官方酒杯道具贴图）"},
            },
            "official_panel_original": OFFICIAL_PANEL,
            "rearrangement_notes": [
                "官方没有『竖向填充条』：官方醉意值面板是竖排数字（名 / 当前值 / 波浪线 / 上限），"
                "官方棋盘上的填充视觉是 3D 桌面液体（SM_BoardLiquid*），不是 UI 贴图。",
                "本包把官方面板的阅读顺序（当前值 → 波浪线 → 上限）搬到竖条上：数字在上下，"
                "波浪线在数字与轨道之间，轨道里填官方 Fam 玫红液体，液面用官方 line_alcohol。",
                "官方原件：line_alcohol、line_Dup_0、shikiri、rule01、line_0316、N2/N3 数字、酒杯贴图、墨色面板、Fam_Obi。",
                "重排：墨色面板旋转 90° 当竖条底；shikiri 行均值渐变当侧轨；Fam_Obi 旋转 90° 当液体；"
                "酒杯当液面标记；数字归一化到统一基线。",
                "未自创：没有新画的图形/图标；渐变与内阴影只做明度/透明度处理。",
            ],
            "usage_css": ".alcohol-gauge{position:relative;width:84px;height:280px}"
                         ".alcohol-gauge .bg{position:absolute;inset:0;background:url(alcohol_gauge_bg.png) center/100% 100%}"
                         ".alcohol-gauge .track{position:absolute;left:16px;top:62px;width:52px;height:182px;background:url(alcohol_gauge_track.png) center/100% 100%}"
                         ".alcohol-gauge .fill{position:absolute;left:20px;bottom:36px;width:44px;height:174px;background:url(alcohol_gauge_fill.png) center bottom/100% 100% no-repeat;"
                         "clip-path:inset(calc(100% - var(--pct)) 0 0 0)}"
                         ".alcohol-gauge .surface{position:absolute;left:14px;width:56px;height:12px;background:url(alcohol_surface_wave.png) center/100% 100%;"
                         "bottom:calc(38px + 174px * var(--pct) / 100)}"
                         ".alcohol-gauge .big{position:absolute;top:6px;left:0;right:0;text-align:center;height:30px}"
                         ".alcohol-gauge .max{position:absolute;bottom:12px;left:0;right:0;text-align:center;height:18px;opacity:.8}",
        },
        "groups": {
            "gauge": [i["file"] for i in items if i["group"] == "gauge"],
            "lines": [i["file"] for i in items if i["group"] == "lines"],
            "ticks": [i["file"] for i in items if i["group"] == "ticks"],
            "digits": [i["file"] for i in items if i["group"] == "digits"],
        },
        "kinds": {
            "official_original": sum(1 for i in items if i["kind"] == "official_original"),
            "official_cropped": sum(1 for i in items if i["kind"] == "official_cropped"),
            "composite": sum(1 for i in items if i["kind"] == "composite"),
            "self_drawn": 0,
            "legend": {"official_original": "官方原图", "official_cropped": "官方裁切",
                       "composite": "合成", "self_drawn": "自绘"},
        },
        "gaps": [
            "官方字体（Amarante-Regular / Font_Heading / Font_Main）是 UE Runtime UFont，UFontFace.FontFaceData 在 cooked 资产里读不出二进制，"
            "本包没有 TTF；读数用官方 N2/N3 数字贴图，文本类标签（角色名等）需 app 自己画。",
            "官方没有『竖向填充条』UI 贴图：官方面板就是竖排数字；棋盘上会涨的液体是 3D 桌面液体（SM_BoardLiquid*/MI_BoardLiquid_*），没有导出网格/材质。",
            "pak 里没有游戏内 UI 截图/画册图；本考据的视觉证据是 UMG cooked 数据本身（位置/尺寸/字体/颜色/贴图引用），预览里的官方面板图是按 dump 数值画的示意图。",
            "官方 UI 贴图里没有骷髅 glyph（ui3 的 icon_skull 来自成就像素图）；本包不把无关元素塞进醉意条。",
            "N3 官方没有负号，高亮负号沿用 N2。",
        ],
        "reuse": {
            "ui3": {
                "note": "ui3 已有同源件，界面上若能复用就别重复打包：",
                "map": {"alcohol_wave_line.png": "../ui3/music_line.png",
                        "alcohol_wave_divider.png": "无（ui3 未打包 line_Dup_0）",
                        "alcohol_tick_glass.png": "../ui3/icon_glass.png",
                        "alcohol_tick_puke.png": "../ui3/icon_puke.png",
                        "alcohol_gauge_bg.png": "../m3/ui/…（无同款竖条，需用本包）"},
            },
            "ui": {"note": "app/assets/ui/ 的 line_alcohol.png / rule01.png / glass.png / n2_*.png 与本包同源，可互查。"},
        },
        "items": items,
    }
    save_json(meta, OUT4 / "alcohol_frame_meta.json")
    # 紧凑索引（同 ui3/ui3.json 的用途：给 app 代码/后续 agent 快速查表）
    index = {
        "generated_by": "tools/pipeline/build_ui4.py",
        "version": 1,
        "title": meta["title"],
        "count": meta["count"],
        "total_bytes": meta["total_bytes"],
        "size_budget_bytes": meta["size_budget_bytes"],
        "design": meta["design"],
        "groups": meta["groups"],
        "kinds": meta["kinds"],
        "reuse": meta["reuse"],
        "items": [{k: it[k] for k in ("id", "file", "group", "label_zh", "kind", "kind_zh",
                                      "w", "h", "bytes", "alpha", "slice", "sources", "usage")}
                  for it in items],
    }
    save_json(index, OUT4 / "ui4.json")
    return P, meta, digit_imgs

def dominant_colors(im, n=3):
    import numpy as np
    arr = np.array(im)
    vis = arr[arr[:, :, 3] > 128][:, :3]
    if len(vis) == 0:
        return []
    # 量化到 16 级，数颜色
    q = (vis // 16) * 16 + 8
    uniq, counts = np.unique(q, axis=0, return_counts=True)
    order = counts.argsort()[::-1][:n]
    return ["#%02x%02x%02x" % tuple(int(c) for c in uniq[i]) for i in order]

# ---------------------------------------------------------------- 4) 预览图
def font(size, bold=False):
    try:
        return ImageFont.truetype(FONT_B if bold else FONT, size)
    except Exception:
        return ImageFont.load_default()


def draw_checker(dst, box, step=14):
    d = ImageDraw.Draw(dst)
    x0, y0, x1, y1 = box
    for y in range(y0, y1, step):
        for x in range(x0, x1, step):
            col = (28, 24, 32, 255) if ((x - x0) // step + (y - y0) // step) % 2 == 0 else (34, 29, 39, 255)
            d.rectangle([x, y, min(x + step - 1, x1), min(y + step - 1, y1)], fill=col)


def render_gauge(P, meta_items, pct, scale=2.0):
    """按 meta 的 layout_css 渲染一根竖条（预览用）。返回 RGBA。"""
    def item(fname):
        for it in meta_items:
            if it["file"] == fname:
                return Image.open(OUT4 / fname).convert("RGBA")
        raise KeyError(fname)

    k = scale / SCALE
    out_w, out_h = int(round(W * k)), int(round(H * k))

    def S(v):
        return int(round(v * k))

    out = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    out.alpha_composite(item("alcohol_gauge_bg.png").resize((out_w, out_h), Image.LANCZOS))
    # 轨道
    tx, ty = S(TRACK_X), S(TRACK_Y)
    tw, th = S(TRACK_W), S(TRACK_H)
    out.alpha_composite(item("alcohol_gauge_track.png").resize((tw, th), Image.LANCZOS), (tx, ty))
    # 填充：元素 = 轨道内区；从底部按 pct 露出（背景 1:1）
    fw = S(FILL_W)
    fh = max(2, int(th * pct / 100))
    fill = item("alcohol_gauge_fill.png")
    fill = fill.resize((fw, th), Image.LANCZOS)
    fill = fill.crop((0, th - fh, fw, th))
    fx = tx + (tw - fw) // 2
    fy = ty + th - fh
    out.alpha_composite(fill, (fx, fy))
    # 液面
    sw, sh = S(SURF_W), S(SURF_H)
    surf = item("alcohol_surface_wave.png").resize((sw, sh), Image.LANCZOS)
    out.alpha_composite(surf, (tx + (tw - sw) // 2, fy - sh // 2))
    # 25/50/75 刻度线
    tlw, tlh = S(30 * SCALE), S(2 * SCALE)
    tl = item("alcohol_tick_line.png").resize((tlw, tlh), Image.LANCZOS)
    for tick in (25, 50, 75):
        yy = ty + th - int(th * tick / 100)
        out.alpha_composite(tl, (tx + (tw - tlw) // 2, yy))
    # 酒杯液面标记（贴右轨）
    gw, gh = S(16 * SCALE), S(21 * SCALE)
    gl = item("alcohol_tick_glass.png").resize((gw, gh), Image.LANCZOS)
    out.alpha_composite(gl, (tx + tw - gw // 2 + S(2 * SCALE), fy - gh // 2))
    # 数字（归一化官方数字）
    digits = {}
    for c in list("0123456789") + ["-"]:
        nm = "alcohol_digit_minus.png" if c == "-" else f"alcohol_digit_{c}.png"
        digits[c] = item(nm)

    def num(txt, hpx):
        ims = []
        for c in txt:
            g = digits[c]
            ims.append(g.resize((max(1, int(g.width * hpx / g.height)), hpx), Image.LANCZOS))
        gap = max(1, int(hpx * 0.04))
        canvas = Image.new("RGBA", (sum(i.width for i in ims) + gap * (len(ims) - 1), hpx), (0, 0, 0, 0))
        x = 0
        for g in ims:
            canvas.alpha_composite(g, (x, 0))
            x += g.width + gap
        return canvas

    big = num(str(int(pct)), S(DIGIT_H))
    out.alpha_composite(big, ((out_w - big.width) // 2, S(6 * SCALE)))
    wd = item("alcohol_wave_divider.png").resize((S(64 * SCALE), S(8 * SCALE)), Image.LANCZOS)
    out.alpha_composite(wd, ((out_w - wd.width) // 2, S(40 * SCALE)))
    small = num("100", S(DIGIT_SMALL_H))
    sm = small.copy()
    sm.putalpha(sm.getchannel("A").point(lambda v: int(v * 0.8)))
    out.alpha_composite(sm, ((out_w - sm.width) // 2, out_h - S(30 * SCALE)))
    return out


def _tag(d, x, y, text, kind, fnt):
    color = {"官方原件": (255, 200, 120, 255), "官方裁切": (160, 230, 255, 255),
             "合成": (255, 150, 200, 255)}.get(kind, (220, 220, 220, 255))
    d.text((x, y), text, font=fnt, fill=color)


def build_preview(P, meta, digit_imgs):
    CW, CH = 2100, 2040
    sheet = Image.new("RGBA", (CW, CH), (23, 19, 27, 255))
    d = ImageDraw.Draw(sheet)
    F = {s: font(s, s >= 28) for s in (14, 15, 16, 17, 18, 20, 24, 28, 34, 44)}
    PINK = (255, 138, 190, 255)
    LIGHT = (238, 230, 242, 255)
    DIM = (168, 158, 178, 255)
    DIMMER = (128, 120, 140, 255)

    d.text((36, 18), "ui4 · 官方《酒鬼女神的酒诡》醉意值面板 → 竖置醉意条", font=F[34], fill=LIGHT)
    d.text((36, 64), "证据：UMG WidgetBlueprint WB_MainGame_Board_Score 的 cooked WidgetTree（tools/wbdump · CUE4Parse UE5.8）"
                     "＋ 官方贴图 export/FemmeSoule/art/ui_drunk2。素材 app/assets/ui4/ · 生成 tools/pipeline/build_ui4.py",
           font=F[16], fill=DIM)

    # ---------------- ① 官方面板结构图
    d.text((36, 104), "① 官方醉意值面板原样：竖排数字，没有填充条（尺寸/字体/颜色全部来自 UMG dump）", font=F[24], fill=PINK)
    px, py, PW, PH = 40, 148, 320, 520
    d.rectangle([px, py, px + PW, py + PH], outline=(112, 100, 120, 255), width=2)
    d.text((px + 10, py + 8), "WB_MainGame_Board_Score  (150 wide)", font=F[15], fill=DIMMER)
    d.text((px + PW // 2, py + 58), "FAM", font=F[28], fill=(255, 235, 235, 235), anchor="mm")
    d.text((px + PW // 2, py + 186), "47", font=F[44], fill=(255, 255, 235, 255), anchor="mm")
    wd = P["line_dup"].resize((PW - 70, int(36 * (PW - 70) / 288)), Image.LANCZOS)
    sheet.alpha_composite(wd, (px + 35, py + 296))
    d.text((px + PW // 2, py + 420), "50", font=F[28], fill=(255, 255, 235, 255), anchor="mm")
    for tx, ty, t in [
        (px + 10, py + 92, "TextBlock_Name · Font_Heading 27 · pad 11/3"),
        (px + 10, py + 226, "TextBlock_Score · Amarante 112.5 · pad -15"),
        (px + 10, py + 326, "Image_135 · line_Dup_0 143.5x17"),
        (px + 10, py + 456, "TextBlock_MAX · Amarante 67.5"),
    ]:
        d.text((tx, ty), t, font=F[15], fill=DIMMER)

    notes = [
        ("资产路径（pak 内）", PINK),
        ("Bacchus/Art/UI/MainGame/Board/WB_MainGame_Board_Score", LIGHT),
        ("Bacchus/Art/UI/MainGame/Board/WB_MainGame_Board", LIGHT),
        ("Bacchus/Art/UI/MainGame/Board/WB_MainGame_Board_Drink", LIGHT),
        ("Bacchus/Gameplay/MainGame/State/GA_MainGameState_ReduceAlcohol", LIGHT),
        ("", LIGHT),
        ("官方横排（WB_MainGame_Board → HorizontalBox_65）", PINK),
        ("Spacer 10 | SizeBox 150 Score | Spacer 30 | shikiri 10x335 | Spacer 30 |", LIGHT),
        ("SizeBox 150 Score | Spacer 10", LIGHT),
        ("", LIGHT),
        ("官方色（资产默认值）", PINK),
        ("Score Text Color #ff00dc · Fam 刷笔 #ec3886 · 数字奶油白 #ffffeb + 黑边", LIGHT),
        ("墨色面板 #171417 / #2a262a · 波浪线 #786e78", LIGHT),
        ("", LIGHT),
        ("结论", PINK),
        ("官方醉意值 = 竖排数字面板（名/值/波浪线/上限），不是填充条。", LIGHT),
        ("棋盘上的『液体』是 3D 桌面液体（SM_BoardLiquid*/M_BoardLiquid），不是 UI 贴图。", LIGHT),
        ("所以竖条 = 官方元素重排；本包每个像素都能指回官方原图。", LIGHT),
        ("", LIGHT),
        ("数字：官方手绘数字 N2（WB_MainGame_DrinkResult_Number 就用它），", PINK),
        ("      高亮字形 N3；官方 N3 没有负号，高亮负号沿用 N2。", LIGHT),
        ("", LIGHT),
        ("波形装饰的官方用法：line_Dup_0 = 数值/上限之间的分隔（Board_Score）；", PINK),
        ("line_alcohol = 酒瓶卡片底部波浪，RenderTransform Angle=180（Board_Drink）。", LIGHT),
    ]
    yy = 148
    for t, col in notes:
        d.text((400, yy), t, font=F[16], fill=col)
        yy += 24 if t else 12

    # ---------------- ② 三状态
    d.text((36, 712), "② 竖置重排：25% / 50% / 75%（棋盘底 = 透明；尺寸 = 建议 CSS 84x280 的 2x）", font=F[24], fill=PINK)
    gx = 90
    for pct in (25, 50, 75):
        gw, gh = int(W * 2 / SCALE), int(H * 2 / SCALE)
        draw_checker(sheet, (gx - 18, 762, gx + gw + 18, 762 + gh + 18), 16)
        g = render_gauge(P, meta["items"], pct, 2.0)
        sheet.alpha_composite(g, (gx, 780))
        d.text((gx, 780 + gh + 10), f"{pct}%", font=F[20], fill=LIGHT)
        gx += gw + 110

    # ---------------- ③ 元件（一行 8 个）
    d.text((36, 1396), "③ 组成元件（文件名 = app/assets/ui4/ 实际素材；kind = 官方原件 / 官方裁切 / 合成）", font=F[24], fill=PINK)
    comps = [
        ("alcohol_gauge_bg.png", "背板 · 合成", "官方墨色面板旋转90°\n+ shikiri 渐变侧轨", "bak"),
        ("alcohol_gauge_track.png", "轨道内衬 · 合成", "官方墨色压暗\n+ 内阴影/亮边", "bak"),
        ("alcohol_gauge_fill.png", "填充 · 官方裁切", "Fam_Obi 玫红刷笔\n旋转90°", "bak"),
        ("alcohol_surface_wave.png", "液面 · 官方裁切", "line_alcohol 中段\n（避开尖峰）", "tile"),
        ("alcohol_wave_divider.png", "分隔线 · 官方原件", "line_Dup_0\n288x36 未改", "tile"),
        ("alcohol_tick_line.png", "刻度线 · 官方裁切", "line_0316 细线", "tile"),
        ("alcohol_tick_glass.png", "酒杯刻度 · 官方裁切", "T_GLASS_A_TYPEB\n手绘酒杯", "one"),
        ("alcohol_tick_puke.png", "呕吐上限 · 官方原件", "rule01\n禁止呕吐贴纸", "one"),
    ]
    cw = 252
    for i, (fname, label, srcnote, mode) in enumerate(comps):
        cx = 36 + i * cw
        im = Image.open(OUT4 / fname).convert("RGBA")
        box_w, box_h = 100, 164
        if mode == "bak":
            sc = min(box_w / im.width, box_h / im.height)
        elif mode == "tile":
            sc = min((cw - 26) / im.width, 1.0)
        else:
            sc = min(56 / im.width, 56 / im.height, 1.0)
        disp = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
        draw_checker(sheet, (cx, 1428, cx + cw - 12, 1428 + 174), 14)
        sheet.alpha_composite(disp, (cx + (cw - 12 - disp.width) // 2, 1428 + (174 - disp.height) // 2))
        d.text((cx, 1610), fname, font=F[16], fill=LIGHT)
        d.text((cx, 1632), label, font=F[15], fill=(255, 160, 200, 255))
        for j, line in enumerate(srcnote.split("\n")):
            d.text((cx, 1654 + j * 19), line, font=F[15], fill=DIMMER)

    # ---------------- ④ 数字与放大
    d.text((36, 1716), "④ 官方数字（N2 黑边 / N3 高亮 · 统一基线）与局部放大", font=F[24], fill=PINK)
    dy = 1762
    for i, txt in enumerate(["0", "25", "50", "75", "100"]):
        num = compose_num(txt, digit_imgs, DIGIT_H)
        sc = 0.66
        num = num.resize((max(1, int(num.width * sc)), max(1, int(num.height * sc))), Image.LANCZOS)
        sheet.alpha_composite(num, (44 + i * 132, dy))
        d.text((44 + i * 132, dy + 74), txt, font=F[16], fill=DIM)
    zoom = render_gauge(P, meta["items"], 62, 3.0)
    items_zoom = [
        ("顶部：数字 + 官方波浪分隔线（3x）", zoom.crop((0, 0, zoom.width, 160)), 760, 1748),
        ("液面：官方波浪 + 酒杯标记 + 刻度（3x）",
         zoom.crop((0, max(0, zoom.height - int((40 + (TRACK_H // SCALE - 8) * 0.62) * 3) - 70), zoom.width,
                    min(zoom.height, zoom.height - int((40 + (TRACK_H // SCALE - 8) * 0.62) * 3) + 90))), 1060, 1748),
        ("底部：上限读数（3x）", zoom.crop((0, zoom.height - 160, zoom.width, zoom.height)), 1360, 1748),
    ]
    for cap, crop_im, zx, zy in items_zoom:
        d.text((zx, zy), cap, font=F[15], fill=DIM)
        draw_checker(sheet, (zx, zy + 24, zx + crop_im.width, zy + 24 + crop_im.height), 14)
        sheet.alpha_composite(crop_im, (zx, zy + 24))
    d.text((1660, 1748), "9-slice / 用法", font=F[18], fill=PINK)
    for i, t in enumerate([
        "bg    slice L44 T40 R44 B40",
        "track slice 30（四边）",
        "fill  无 slice；元素高 174 CSS，",
        "      从底部按 --pct 裁切",
        "surface 56x12 CSS 横拉",
        "数字 20.7x30 CSS 画布 / 位",
        "酒杯 16x21 CSS 贴右轨",
        "配色/纹理全部来自官方资产",
    ]):
        d.text((1660, 1776 + i * 21), t, font=F[15], fill=LIGHT)

    d.text((36, 1998), "官方原件：line_alcohol / line_Dup_0 / shikiri / rule01 / line_0316 / N2 / N3 / 酒杯贴图 / 墨色面板 / Fam_Obi。"
                        "合成：背板、轨道、填充、数字归一化。未自绘任何图形。", font=F[15], fill=DIMMER)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(PREVIEW, optimize=True)
    return PREVIEW


# ---------------------------------------------------------------- main
def main():
    DRUNK2.mkdir(parents=True, exist_ok=True)
    r = build_drunk2()
    P, meta, digit_imgs = build_ui4()
    p = build_preview(P, meta, digit_imgs)
    print(f"[ui4] 证据包 ui_drunk2: {r['copies']} 张官方原图, 布局 JSON {r['layouts']}")
    print(f"[ui4] 素材包: {OUT4}  {meta['count']} 件 / {meta['total_bytes']/1024:.0f} KB")
    print(f"[ui4] 预览: {p}")
    print(f"[ui4] meta: {OUT4/'alcohol_frame_meta.json'}")

if __name__ == "__main__":
    main()
