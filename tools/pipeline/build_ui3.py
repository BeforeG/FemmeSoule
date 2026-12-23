# -*- coding: utf-8 -*-
"""
M3「酒桌对决」官方 UI 素材包（ui3）构建脚本
==========================================

从「已解包官方纹理 + 已整理的 m3 素材」里挑出/裁切/合成一套可直接给 CSS/JS 用的
UI 素材，输出到 app/assets/ui3/，并生成清单、预览图与报告：

  app/assets/ui3/
    shelf_frame.png          酒架外框（9-slice 可拉伸，880x520）
    shelf_frame_meta.json    酒架的 9-slice / 内容区 / 瓶底基线
    shelf_bottles_row.png    官方瓶排背景板（去白底，可当装饰层）
    result_frame.png         结算框（官方撕纸框，中心透明，9-slice）
    result_heading.png       官方标题框（heading band，9-slice 横向拉伸）
    btn_normal/hover/press   官方主按钮三态（统一 400x70）
    music_prev/play/pause/next.png  音乐控制小图标（64x64，自绘，基于官方笔画）
    icon_glass/skull/drop/flame/puke.png  酒精/度数提示小图标（≤128）
    badge_*.png              官方规则卡缩小版（提示徽章，128 宽）
    coin_front/back/icon/flip.png        硬币（复用 m3/coin 处理）
    music_line.png / divider_v.png       醉意波浪线 / 竖分隔条
    ui3.json                 全量清单（来源 / 用途 / 9-slice / 颜色 / alpha）

  docs/images/M3_uikit_preview.png   分组预览图（带名字 + 尺寸）
  research/assets/08_M3官方UI素材包.md 清单 + 来源 + 缩放建议 + 缺口

输入（全部只读，不联网）：
  export/FemmeSoule/art/**        官方解包纹理（_textures_manifest.csv 可查分辨率）
  app/assets/m3/ui/**             已整理的 m3 UI 件（玻璃杯 / 硬币 / 标题框 / 按钮 …）
  app/assets/m3/achievements/**   官方像素成就图（骷髅图标来源）
  app/assets/m3/coin/**           官方硬币正反面 / 翻转帧
  app/assets/ui/**                既有桌宠 UI（气泡 / 大酒瓶，只读取不复制气泡）

约束：
  - 只写 app/assets/ui3/、docs/images/M3_uikit_preview.png、research/assets/08_*.md
  - 不碰 app/renderer/*、app/main.js、app/preload.js、app/assets/ui/、app/assets/m3/
  - 幂等：每次运行先清空 ui3 目录再重建；无时间戳，连跑两次产物 sha256 一致

复跑：
  C:\\Users\\ASUS\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe tools/pipeline/build_ui3.py
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------- 路径 / 常量
ROOT = Path(__file__).resolve().parents[2]
EXPORT = ROOT / "export" / "FemmeSoule"
ART = EXPORT / "art"
M3 = ROOT / "app" / "assets" / "m3"
UI = ROOT / "app" / "assets" / "ui"
OUT = ROOT / "app" / "assets" / "ui3"
DOC = ROOT / "research" / "assets" / "08_M3官方UI素材包.md"
PREVIEW = ROOT / "docs" / "images" / "M3_uikit_preview.png"

GENERATED_BY = "tools/pipeline/build_ui3.py"
VERSION = 1
SIZE_BUDGET = 6 * 1024 * 1024

# 官方配色（取自 app/assets/ui/ui.json + m3 素材实测）
INK = (11, 9, 16)          # #0b0910
PINK = (255, 86, 166)      # #ff56a6
BONE = (242, 233, 244)     # #f2e9f4
BONE_WARM = (245, 245, 230)  # fam_serif wait 三角实测
CREAM_PAPER = (242, 238, 214)

# 酒架几何（设计尺寸，全部像素）
SHELF_W, SHELF_H = 880, 520
SHELF_TOP, SHELF_SIDE, SHELF_BOTTOM = 44, 52, 80
SHELF_BOARD_Y = SHELF_H - SHELF_BOTTOM            # 440: 木板顶面
SHELF_BASELINE_FROM_BOTTOM = 68                   # 452: 瓶底基线
SHELF_CONTENT = (SHELF_SIDE, SHELF_TOP,
                 SHELF_W - 2 * SHELF_SIDE, SHELF_H - SHELF_TOP - SHELF_BOTTOM)
BOTTLE_DESIGN_H = 240                             # 官方 drink_*.png 高约 240
BOTTLE_DESIGN_W = 300                             # 三瓶 + 间距的建议总宽

BUTTON_W, BUTTON_H = 400, 70
MUSIC_ICON = 64
ICON_MAX = 128

WARNINGS: list[str] = []
ITEMS: list[dict] = []
BY_ID: dict[str, dict] = {}


def warn(msg: str) -> None:
    WARNINGS.append(msg)
    print("  [warn] " + msg)


def need(path: Path) -> Path:
    if not path.exists():
        raise SystemExit(f"[fatal] 缺少输入：{path}")
    return path


def load_art(rel: str) -> Image.Image:
    return Image.open(need(ART / rel)).convert("RGBA")


def load_m3(rel: str) -> Image.Image:
    return Image.open(need(M3 / rel)).convert("RGBA")


def load_ui(rel: str) -> Image.Image:
    return Image.open(need(UI / rel)).convert("RGBA")


# ---------------------------------------------------------------- 图像工具
def trim_alpha(im: Image.Image, thresh: int = 8) -> Image.Image:
    a = np.array(im)[..., 3]
    ys, xs = np.where(a > thresh)
    if not len(xs):
        return im
    return im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))


def resize_to(im: Image.Image, w: int, h: int) -> Image.Image:
    return im.resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS)


def resize_rgba(im: Image.Image, w: int, h: int) -> Image.Image:
    """按预乘 alpha 缩放，避免透明像素的残留 RGB 在边缘渗出（官方贴图透明区是脏 RGB）。"""
    w, h = max(1, int(w)), max(1, int(h))
    a = np.array(im.convert("RGBA")).astype(np.float32) / 255.0
    pm = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]]) * 255.0
    pre = Image.fromarray(np.clip(pm, 0, 255).astype(np.uint8), "RGBA").resize((w, h), Image.LANCZOS)
    b = np.array(pre).astype(np.float32) / 255.0
    al = np.maximum(b[..., 3:4], 1e-4)
    rgb = np.clip(b[..., :3] / al, 0, 1)
    out = np.dstack([rgb * 255.0, b[..., 3:4] * 255.0])
    return Image.fromarray(out.round().astype(np.uint8), "RGBA")


def crop_resize(im: Image.Image, box, w: int, h: int) -> Image.Image:
    return resize_to(im.crop(box), w, h)


def mul(im: Image.Image, k: float, alpha: float | None = None) -> Image.Image:
    a = np.array(im).astype(np.float32)
    a[..., :3] *= k
    if alpha is not None:
        a[..., 3] *= alpha
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def vgrad(w: int, h: int, top: float, bottom: float) -> Image.Image:
    ramp = np.linspace(top, bottom, h).astype(np.float32)[:, None, None]
    return Image.fromarray(np.clip(np.ones((h, w, 3), np.float32) * ramp * 255, 0, 255).astype(np.uint8), "RGB")


def multiply(im: Image.Image, grad: Image.Image) -> Image.Image:
    a = np.array(im.convert("RGB")).astype(np.float32)
    g = np.array(grad.convert("RGB")).astype(np.float32) / 255.0
    out = np.array(im).copy()
    out[..., :3] = np.clip(a * g, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def alpha_grad(im: Image.Image, top: float, bottom: float) -> Image.Image:
    a = np.array(im)
    ramp = np.linspace(top, bottom, a.shape[0])[:, None]
    a[..., 3] = (a[..., 3] * ramp).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def label_components(mask: np.ndarray) -> np.ndarray:
    """4 邻域连通域标记（按行 run + 并查集，纯 numpy/python，够快）。"""
    h, w = mask.shape
    labels = np.zeros((h, w), np.int32)
    parent = [0]

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    prev_runs: list[tuple[int, int, int]] = []
    for y in range(h):
        row = mask[y]
        idx = np.flatnonzero(np.diff(np.concatenate(([0], row.view(np.int8), [0]))))
        runs: list[tuple[int, int, int]] = []
        for i in range(0, len(idx), 2):
            x0, x1 = int(idx[i]), int(idx[i + 1])
            lab = 0
            for px0, px1, plab in prev_runs:
                if x0 < px1 and px0 < x1:
                    if lab == 0:
                        lab = plab
                    else:
                        union(lab, plab)
            if lab == 0:
                parent.append(len(parent))
                lab = len(parent) - 1
            runs.append((x0, x1, lab))
            labels[y, x0:x1] = lab
        prev_runs = runs
    flat = np.zeros_like(labels)
    for y in range(h):
        row = labels[y]
        for v in np.unique(row):
            if v == 0:
                continue
            flat[y][row == v] = find(int(v))
    return flat


def hex_of(rgb) -> str:
    return "#%02x%02x%02x" % (int(rgb[0]), int(rgb[1]), int(rgb[2]))


def dominant_colors(im: Image.Image, n: int = 3) -> list[str]:
    a = np.array(im).astype(np.float32)
    mask = a[..., 3] > 64
    if not mask.any():
        return ["#000000"]
    px = a[mask][:, :3]
    if len(px) > 24000:
        px = px[np.linspace(0, len(px) - 1, 24000).astype(int)]
    q = (px // 32).astype(int) * 32 + 16
    keys, counts = np.unique(q, axis=0, return_counts=True)
    order = np.argsort(-counts)[:n]
    return [hex_of(keys[i]) for i in order]


def add_slice_corners(im: Image.Image, color=(10, 6, 4, 180), width: int = 2) -> Image.Image:
    bd = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(bd).rectangle([0, 0, im.width - 1, im.height - 1], outline=color, width=width)
    out = im.copy()
    out.alpha_composite(bd)
    return out


# ---------------------------------------------------------------- 资产注册
def register(item: dict) -> dict:
    path = OUT / item["file"]
    im = Image.open(path)
    item["w"], item["h"] = im.size
    item["bytes"] = path.stat().st_size
    item["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    item.setdefault("alpha", bool(np.array(im)[..., 3].min() < 255))
    item.setdefault("colors", dominant_colors(im.convert("RGBA")))
    item.setdefault("slice", None)
    item.setdefault("content_rect", None)
    item.setdefault("notes", "")
    ITEMS.append(item)
    BY_ID[item["id"]] = item
    return item


def out_path(name: str) -> Path:
    return OUT / name


def save_png(im: Image.Image, name: str) -> Path:
    p = out_path(name)
    im.save(p, optimize=True)
    return p


# ---------------------------------------------------------------- 1) 酒架
def build_shelf() -> None:
    wood = load_art("bar_env/T_Shelf01_C.png")          # 官方酒架木板（深胡桃木）
    beam = load_art("bar_env/T_Ceilingbeam01_C.png")    # 官方木梁（顶梁 / 台面）
    pillar = load_art("bar_env/T_Pillar01_C.png")       # 官方木柱（两侧立柱）
    row_src = load_art("bar_env/T_CenterTopBottle_Rear01.png")  # 官方瓶排贴图
    wood_h = wood.rotate(90, expand=True)               # 让木纹横向（台面/木板需要）

    cv = Image.new("RGBA", (SHELF_W, SHELF_H), (0, 0, 0, 0))
    back_x, back_y = SHELF_SIDE - 20, SHELF_TOP - 20
    content_w = SHELF_W - 2 * SHELF_SIDE
    content_h = SHELF_H - SHELF_TOP - SHELF_BOTTOM

    # 背板：深色胡桃木 + 暖光
    back = mul(resize_to(wood, content_w + 40, content_h + 40), 0.58)
    glow = Image.new("RGBA", back.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(
        [back.width * 0.08, 0, back.width * 0.92, back.height * 0.95],
        fill=(255, 190, 150, 30))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    back.alpha_composite(glow)
    back = multiply(back, vgrad(back.width, back.height, 0.95, 1.10))
    cv.alpha_composite(back, (back_x, back_y))

    # 官方瓶排背景板（去白底、压暗、虚化：拉伸时也看不出形变）
    row = trim_alpha(row_src, 8)      # 官方瓶排贴图自带 alpha（透明区 RGB 是脏的，直接按 alpha 裁）
    rw = int(content_w * 0.94)
    row = resize_rgba(row, rw, round(row.height * rw / row.width))
    row = mul(row, 0.52).filter(ImageFilter.GaussianBlur(2.4))
    row = alpha_grad(row, 0.20, 0.74)
    row_base = SHELF_H - SHELF_BOTTOM + 8
    cv.alpha_composite(row, ((SHELF_W - row.width) // 2, max(SHELF_TOP + 2, row_base - row.height)))

    # 木板前的环境阴影（AO）
    ao = Image.new("RGBA", (content_w, 56), (0, 0, 0, 0))
    ad = ao.load()
    for yy in range(56):
        v = int(175 * (yy / 55.0) ** 2)
        for xx in range(content_w):
            ad[xx, yy] = (0, 0, 0, v)
    cv.alpha_composite(ao, (SHELF_SIDE, SHELF_H - SHELF_BOTTOM - 56))

    # 顶梁
    top = mul(crop_resize(beam, (0, 90, 1024, 320), SHELF_W, SHELF_TOP), 0.82)
    ts = Image.new("RGBA", (SHELF_W, SHELF_TOP), (0, 0, 0, 0))
    td = ImageDraw.Draw(ts)
    for yy in range(SHELF_TOP):
        td.line([(0, yy), (SHELF_W, yy)], fill=(0, 0, 0, int(140 * (yy / (SHELF_TOP - 1)) ** 2)))
    top.alpha_composite(ts)
    cv.alpha_composite(top, (0, 0))
    cv.alpha_composite(Image.new("RGBA", (SHELF_W, 2), (255, 222, 182, 85)), (0, 1))
    cv.alpha_composite(Image.new("RGBA", (SHELF_W, 1), (0, 0, 0, 90)), (0, SHELF_TOP - 1))

    # 两侧立柱
    post_h = SHELF_H - SHELF_BOTTOM - SHELF_TOP + 12
    for x0, flip in ((0, False), (SHELF_W - SHELF_SIDE, True)):
        post = mul(crop_resize(pillar, (0, 0, 1024, 1024), SHELF_SIDE, post_h), 0.86)
        if flip:
            post = post.transpose(Image.FLIP_LEFT_RIGHT)
        cv.alpha_composite(post, (x0, SHELF_TOP - 6))
        cv.alpha_composite(Image.new("RGBA", (2, content_h), (255, 208, 164, 58)),
                           (x0 + (SHELF_SIDE - 2 if flip else 0), SHELF_TOP))
        cv.alpha_composite(Image.new("RGBA", (2, content_h), (14, 8, 5, 160)),
                           (x0 + (0 if flip else SHELF_SIDE - 2), SHELF_TOP))

    # 木板（瓶底平台）：顶面亮、立面暗，瓶底基线在 SHELF_BOARD_Y + 12
    by = SHELF_BOARD_Y
    surf = mul(crop_resize(wood_h, (0, 280, 1024, 440), SHELF_W, 16), 1.55)
    cv.alpha_composite(surf, (0, by))
    front = mul(multiply(crop_resize(wood_h, (0, 280, 1024, 600), SHELF_W, SHELF_BOTTOM - 16),
                         vgrad(SHELF_W, SHELF_BOTTOM - 16, 0.92, 0.50)), 0.92)
    cv.alpha_composite(front, (0, by + 16))
    cv.alpha_composite(Image.new("RGBA", (SHELF_W, 3), (255, 232, 192, 150)), (0, by))
    cv.alpha_composite(Image.new("RGBA", (SHELF_W, 2), (30, 16, 8, 170)), (0, by + 14))
    cv.alpha_composite(Image.new("RGBA", (SHELF_W, 2), (255, 214, 166, 70)), (0, by + 17))
    cv.alpha_composite(Image.new("RGBA", (SHELF_W, 5), (10, 6, 3, 220)), (0, SHELF_H - 5))

    # 背板内阴影
    sh = Image.new("RGBA", (content_w, content_h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    for i in range(14):
        sd.rectangle([i, i, sh.width - 1 - i, sh.height - 1 - i],
                     outline=(0, 0, 0, int(80 * (1 - i / 14.0) ** 2)))
    cv.alpha_composite(sh, (SHELF_SIDE, SHELF_TOP))
    cv = add_slice_corners(cv)
    save_png(cv, "shelf_frame.png")

    meta = {
        "generated_by": GENERATED_BY,
        "file": "shelf_frame.png",
        "size": [SHELF_W, SHELF_H],
        "slice": {"top": SHELF_TOP, "right": SHELF_SIDE, "bottom": SHELF_BOTTOM, "left": SHELF_SIDE},
        "min_size": [SHELF_SIDE * 2, SHELF_TOP + SHELF_BOTTOM],
        "content_rect": {"x": SHELF_CONTENT[0], "y": SHELF_CONTENT[1],
                         "w": SHELF_CONTENT[2], "h": SHELF_CONTENT[3]},
        "board_top_y": SHELF_BOARD_Y,
        "bottle_baseline_y": SHELF_BOARD_Y + 12,
        "bottle_baseline_from_bottom": SHELF_BASELINE_FROM_BOTTOM,
        "bottle_baseline_from_top_pct": round((SHELF_BOARD_Y + 12) / SHELF_H * 100, 2),
        "board_top_pct": round(SHELF_BOARD_Y / SHELF_H * 100, 2),
        "designed_bottles": [
            {"count": 3, "height_px": BOTTLE_DESIGN_H, "total_width_px": BOTTLE_DESIGN_W,
             "note": "官方 app/assets/ui/drink_*.png 高约 240；三瓶居中站立，瓶底对齐 bottle_baseline_y"},
        ],
        "slice_note": "四边固定、中间可拉伸：left/right 52 保留立柱，top 44 保留顶梁，bottom 80 保留木板；"
                      "中间横拉只拉伸木纹与虚化瓶排，不破坏瓶身形状。",
        "scale_note": "按比例整体缩放（width:100%）最稳；9-slice 适合只改宽度、不改高度的场景。"
                      "瓶底基线在所有宽度下恒为距底 68px（bottom slice 固定）。"
                      "⚠ 用 border-image 时内容区底边 = y440（木板顶面），瓶子站内容区底边自然落在木板上；"
                      "要精确踩 y452 基线就再加 12px 偏移（margin-bottom:-12px 或 transform:translateY(12px)）。",
    }
    (OUT / "shelf_frame_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    register({
        "id": "shelf_frame", "file": "shelf_frame.png", "group": "shelf",
        "label_zh": "酒架外框（9-slice）",
        "kind": "composite", "kind_zh": "合成（多张官方纹理拼合）",
        "sources": ["bar_env/T_Shelf01_C.png", "bar_env/T_Ceilingbeam01_C.png",
                    "bar_env/T_Pillar01_C.png", "bar_env/T_CenterTopBottle_Rear01.png"],
        "usage": "M3 对决的『本回合酒架』底板：三瓶大酒放上去，音乐控件放在底部木板立面；"
                 "也可当吧台/收藏面板的背景框。",
        "slice": meta["slice"],
        "content_rect": meta["content_rect"],
        "bottle_baseline_y": meta["bottle_baseline_y"],
        "bottle_baseline_from_bottom": meta["bottle_baseline_from_bottom"],
        "board_top_y": meta["board_top_y"],
        "notes": "背板/顶梁/立柱/木板全部来自官方 export 纹理；瓶排背景板取官方 CenterTopBottle_Rear01 "
                 "去白底后压暗虚化，9-slice 横拉时不显形变。瓶子本身不烤进图（用 app/assets/ui/drink_*.png）。",
    })

    # 官方瓶排背景板（单独一层，供固定宽度时叠加）
    row2 = trim_alpha(row_src, 8)
    rw2 = int(content_w * 0.98)
    row2 = resize_rgba(row2, rw2, round(row2.height * rw2 / row2.width))
    row2 = mul(row2, 1.0, 0.92)
    save_png(row2, "shelf_bottles_row.png")
    register({
        "id": "shelf_bottles_row", "file": "shelf_bottles_row.png", "group": "shelf",
        "label_zh": "官方瓶排背景板（透明）",
        "kind": "official_cropped", "kind_zh": "官方原图裁切（去白底）",
        "sources": ["bar_env/T_CenterTopBottle_Rear01.png"],
        "usage": "可选装饰层：绝对定位到酒架背板上（不希望被 9-slice 拉伸时用这层）。",
        "notes": "官方瓶排贴图白底已键出为透明；等比缩放，别横向拉。",
    })


# ---------------------------------------------------------------- 2) 结算框 / 标题框
def build_frames() -> None:
    src = load_art("bar_props_art/RuleIcon_05.png").convert("RGB")
    lum = np.array(src.convert("L"))
    bright = lum > 80
    labs = label_components(bright)
    ids, counts = np.unique(labs, return_counts=True)
    candidates = [(int(c), int(i)) for i, c in zip(ids, counts) if i != 0 and c > 20000]
    if not candidates:
        raise SystemExit("[fatal] 撕纸框提取失败")
    ring_label = max(candidates)[1]
    ring = labs == ring_label

    # 纸色统一到官方米白，保留纸纹明暗
    lf = lum.astype(np.float32) / 255.0
    tex = np.clip(0.88 + 0.16 * lf, 0, 1)
    cream = np.array(CREAM_PAPER, np.float32) / 255.0
    rgb = np.stack([cream[i] * tex for i in range(3)], axis=-1) * 255
    alpha = (ring * 255).astype(np.uint8)
    alpha = np.array(Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(0.6)))
    frame = Image.fromarray(np.dstack([rgb.astype(np.uint8), alpha]), "RGBA")
    frame = trim_alpha(frame)

    # 撕纸内沿投影（落在中心透明区，CSS 填充底色后能看到纸的厚度）
    a0 = np.array(frame)[..., 3]
    alpha_t = a0.copy()
    hole_mask = a0 < 20
    hlabs = label_components(hole_mask)
    cy, cx = frame.height // 2, frame.width // 2
    hole_id = int(hlabs[cy, cx])
    if hole_id == 0:
        for dy, dx in ((10, 10), (-10, -10), (10, -10), (-10, 10)):
            hole_id = int(hlabs[cy + dy, cx + dx])
            if hole_id:
                break
    inside = hlabs == hole_id
    shadow_alpha = np.array(Image.fromarray(alpha_t).filter(ImageFilter.GaussianBlur(10))).astype(np.float32)
    shadow_alpha = shadow_alpha / 255.0 * inside.astype(np.float32) * 0.42
    shadow = np.zeros((frame.height, frame.width, 4), np.uint8)
    shadow[..., :3] = 8
    shadow[..., 3] = (shadow_alpha * 255).astype(np.uint8)
    shadow_im = Image.fromarray(shadow, "RGBA")
    frame.alpha_composite(shadow_im)
    # 纸面细颗粒
    rng = np.random.RandomState(20241212)
    noise = rng.normal(0, 3.0, (frame.height, frame.width, 1))
    fa = np.array(frame).astype(np.float32)
    fa[..., :3] = np.clip(fa[..., :3] + noise, 0, 255)
    frame = Image.fromarray(fa.astype(np.uint8), "RGBA")
    save_png(frame, "result_frame.png")

    ys_h, xs_h = np.where(inside)
    inner = {
        "x": int(xs_h.min()), "y": int(ys_h.min()),
        "w": int(xs_h.max() - xs_h.min() + 1), "h": int(ys_h.max() - ys_h.min() + 1),
    }
    slice_c = int(max(inner["x"], inner["y"], frame.width - inner["x"] - inner["w"],
                      frame.height - inner["y"] - inner["h"])) + 6
    slice_c = min(slice_c, min(frame.size) // 3)
    register({
        "id": "result_frame", "file": "result_frame.png", "group": "frames",
        "label_zh": "结算框（官方撕纸框，中心透明）",
        "kind": "official_cropped", "kind_zh": "官方原图提取（撕纸框 + 补纸色 + 内沿投影）",
        "sources": ["bar_props_art/RuleIcon_05.png（RuleIcon 01–10 共用的官方撕纸外框）"],
        "usage": "胜负结算 / 成就解锁 / 结局提示弹框；中间透明，CSS 填官方深梅色 + 文字，"
                 "顶部叠 result_heading.png 当标题带。",
        "slice": {"top": slice_c, "right": slice_c, "bottom": slice_c, "left": slice_c},
        "content_rect": {"x": inner["x"], "y": inner["y"], "w": inner["w"], "h": inner["h"]},
        "notes": f"官方规则卡外框（8 张 RuleIcon 共用同一张撕纸框）；中心挖透明，纸色统一为官方米白 "
                 f"#{hex_of(CREAM_PAPER)}，加内沿投影。min 尺寸约 {slice_c * 2}x{slice_c * 2}。",
    })

    # 官方标题框（FRAME_HEADING_NORMAL）裁掉上下空白，横向 9-slice
    hd = load_m3("ui/heading_frame.png")
    hd = trim_alpha(hd)
    hd = mul(hd, 1.0)
    save_png(hd, "result_heading.png")
    h_w, h_h = hd.size
    register({
        "id": "result_heading", "file": "result_heading.png", "group": "frames",
        "label_zh": "官方标题框（结算标题带）",
        "kind": "official_cropped", "kind_zh": "官方原图裁边",
        "sources": ["ui_common/FRAME_HEADING_NORMAL.png（经 app/assets/m3/ui/heading_frame.png 裁掉上下空白）"],
        "usage": "结算框顶部的『你赢了 / 你输了』标题带；横向 9-slice 拉宽，高度固定。",
        "slice": {"top": 30, "right": 230, "bottom": 30, "left": 230},
        "notes": "两端是官方藤蔓雕花，别横拉过头（left/right 各 230 固定）；内部深色可直接放奶油白文字。",
    })


# ---------------------------------------------------------------- 3) 按钮三态
def build_buttons() -> None:
    specs = [
        ("btn_normal", "ui_gui_atlas/Bacchus_GUI_05_AcceptBUTTON_Base_Button_Normal.png",
         "主按钮·常态", "官方默认（灰）"),
        ("btn_hover", "ui_gui_atlas/Bacchus_GUI_05_AcceptBUTTON_Base_Button_Hovered.png",
         "主按钮·悬停", "官方悬停（玫红）"),
        ("btn_press", "ui_gui_atlas/Bacchus_GUI_05_AcceptBUTTON_Base_Button_Pressed.png",
         "主按钮·按下", "官方按下（内容整体下压 18/164）"),
    ]
    for iid, rel, label, note in specs:
        im = load_art(rel)
        w, h = BUTTON_W, BUTTON_H
        im2 = resize_to(im, w, round(im.height * w / im.width))
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.alpha_composite(im2, (0, h - im2.height))
        save_png(canvas, f"{iid}.png")
        register({
            "id": iid, "file": f"{iid}.png", "group": "buttons",
            "label_zh": label,
            "kind": "official_original", "kind_zh": "官方原图（等比缩放）",
            "sources": [rel],
            "usage": "对决/面板的主按钮三态；CSS 里三张图同尺寸切换 background-image 即可，"
                     "按下态下压不用额外位移。",
            "slice": {"top": 22, "right": 96, "bottom": 24, "left": 96},
            "notes": f"{note}；来源原图 940x164（AcceptBUTTON），统一缩到 {BUTTON_W}x{BUTTON_H}，底部对齐。"
                     "长文案横向拉伸时用 9-slice（左右 96 固定圆头）。",
        })


# ---------------------------------------------------------------- 4) 音乐控制图标（自绘）
def _rot(im: Image.Image, deg: float) -> Image.Image:
    return im.rotate(deg, expand=True, resample=Image.BICUBIC)


def build_music_icons() -> None:
    """官方没有播放/暂停图标：用官方 fam_serif 三角 + N2 数字 1 的笔画重组成一套。

    - 三角：ui_common/fam_serif_Wait_icon.png（官方奶油白提示三角）
    - 竖条：ui_common/N2_1_Number_blackborder.png 的竖笔画（去掉黑描边，保留奶油白）
    - 配色：官方 bone #f2e9f4 / ink #0b0910（无填充纯色，跟随官方提示三角）
    """
    tri = trim_alpha(load_art("ui_common/fam_serif_Wait_icon.png"))
    play_tri = _rot(tri, -90)          # 向上三角 → 向右（播放）
    left_tri = _rot(play_tri, 180)
    num1 = load_art("ui_common/N2_1_Number_blackborder.png")
    bar_src = num1.crop((52, 92, 112, 296))
    ba = np.array(bar_src)
    lum = np.array(bar_src.convert("L")).astype(np.float32)
    ba[..., 3] = np.clip((lum - 120) / 80, 0, 1) * 255
    ba[..., :3] = np.where(ba[..., 3:4] > 0, np.array(BONE_WARM, np.uint8), ba[..., :3])
    bar = trim_alpha(Image.fromarray(ba.astype(np.uint8), "RGBA"))

    S = 4

    def canvas():
        return Image.new("RGBA", (MUSIC_ICON * S, MUSIC_ICON * S), (0, 0, 0, 0))

    def put(cv, im, cx, cy, w, h):
        im2 = resize_to(im, int(w * S), int(h * S))
        cv.alpha_composite(im2, (int(cx * S - im2.width / 2), int(cy * S - im2.height / 2)))

    icons = {}
    c = canvas(); put(c, play_tri, 32, 32, 34, 46); icons["play"] = c
    c = canvas(); put(c, bar, 25.5, 32, 12, 46); put(c, bar, 38.5, 32, 12, 46); icons["pause"] = c
    c = canvas(); put(c, play_tri, 27, 32, 30, 42); put(c, bar, 47, 32, 10, 42); icons["next"] = c
    c = canvas(); put(c, left_tri, 37, 32, 30, 42); put(c, bar, 17, 32, 10, 42); icons["prev"] = c

    labels = {"prev": "上一首", "play": "播放", "pause": "暂停", "next": "下一首"}
    for key in ("prev", "play", "pause", "next"):
        im = icons[key].resize((MUSIC_ICON, MUSIC_ICON), Image.LANCZOS)
        save_png(im, f"music_{key}.png")
        register({
            "id": f"music_{key}", "file": f"music_{key}.png", "group": "music_icons",
            "label_zh": f"音乐·{labels[key]}",
            "kind": "self_drawn", "kind_zh": "自绘（官方三角 / 官方数字笔画 + 官方配色）",
            "sources": ["ui_common/fam_serif_Wait_icon.png（三角）",
                        "ui_common/N2_1_Number_blackborder.png（竖笔画）"],
            "usage": "吧台上的音乐控制按钮（#musicCtl 的 mcPrev / mcPlay / mcNext；play / pause 二选一显示）。",
            "notes": "官方资源里没有播放/暂停/箭头图标，用官方提示三角旋转 + N2『1』的竖笔画拼成，"
                     "奶油白 #f5f5e6，深色背景使用；浅色背景可加 CSS drop-shadow。",
        })


# ---------------------------------------------------------------- 5) 酒精 / 度数图标
def build_alcohol_icons() -> None:
    # (a) 酒杯：官方 glass_typeb（酒杯静帧，透明）
    g = load_m3("ui/glass_typeb.png")
    canvas = Image.new("RGBA", (ICON_MAX, ICON_MAX), (0, 0, 0, 0))
    s = min((ICON_MAX - 8) / g.width, (ICON_MAX - 8) / g.height)
    gg = resize_to(g, int(g.width * s), int(g.height * s))
    canvas.alpha_composite(gg, ((ICON_MAX - gg.width) // 2, (ICON_MAX - gg.height) // 2))
    save_png(canvas, "icon_glass.png")
    register({
        "id": "icon_glass", "file": "icon_glass.png", "group": "alcohol_icons",
        "label_zh": "酒杯（度数 / 醉意提示）",
        "kind": "official_cropped", "kind_zh": "官方原图（裁切缩放）",
        "sources": ["bar_props_art/T_GLASS_A_TYPEB_0010.png（== app/assets/m3/ui/glass_typeb.png）"],
        "usage": "度数 / 醉意 / 酒杯数量的小图标；也可当按钮里的装饰角标。",
        "notes": "官方手绘酒杯静帧，等比缩到 128 内。",
    })

    # (b) 骷髅：官方像素成就图 A10 的头骨（去平涂底色）
    a10 = load_m3("achievements/A10.png")
    sk = a10.crop((46, 110, 214, 224))
    sa = np.array(sk.convert("RGB"))
    bg = sa[2, 2].astype(np.int16)
    diff = np.abs(sa.astype(np.int16) - bg).max(axis=2)
    alpha = (diff > 26).astype(np.uint8) * 255
    sk = Image.fromarray(np.dstack([sa, alpha]), "RGBA")
    sk = trim_alpha(sk)
    canvas = Image.new("RGBA", (ICON_MAX, ICON_MAX), (0, 0, 0, 0))
    s = min((ICON_MAX - 10) / sk.width, (ICON_MAX - 10) / sk.height)
    sk2 = resize_to(sk, int(sk.width * s), int(sk.height * s))
    canvas.alpha_composite(sk2, ((ICON_MAX - sk2.width) // 2, (ICON_MAX - sk2.height) // 2))
    save_png(canvas, "icon_skull.png")
    register({
        "id": "icon_skull", "file": "icon_skull.png", "group": "alcohol_icons",
        "label_zh": "骷髅（烈酒 / 危险度）",
        "kind": "official_cropped", "kind_zh": "官方原图裁切（像素画去底）",
        "sources": ["app/assets/m3/achievements/A10.png（官方成就像素图）"],
        "usage": "高度数 / 烈酒 / 危险提示角标。",
        "notes": "成就图标是官方像素画，平涂深底已键掉；像素画缩放用 LANCZOS 保留圆润感。",
    })

    # (c) 禁止呕吐：官方 UI 图标（红圈呕吐脸）
    p = load_art("ui_gui_atlas/Bacchus_GUI_09_BOARDlayout_02_rule01.png")
    canvas = Image.new("RGBA", (ICON_MAX, ICON_MAX), (0, 0, 0, 0))
    s = min((ICON_MAX - 8) / p.width, (ICON_MAX - 8) / p.height)
    pp = resize_to(p, int(p.width * s), int(p.height * s))
    canvas.alpha_composite(pp, ((ICON_MAX - pp.width) // 2, (ICON_MAX - pp.height) // 2))
    save_png(canvas, "icon_puke.png")
    register({
        "id": "icon_puke", "file": "icon_puke.png", "group": "alcohol_icons",
        "label_zh": "禁止呕吐（醉意警告）",
        "kind": "official_cropped", "kind_zh": "官方原图（裁切缩放）",
        "sources": ["ui_gui_atlas/Bacchus_GUI_09_BOARDlayout_02_rule01.png"],
        "usage": "醉意过高 / 本回合禁吐提示。",
        "notes": "官方棋盘规则图标，红圈 + 呕吐脸；原图自带米白贴纸底，深色底上会显示成一张小贴纸（官方原样）。",
    })

    # (d) 水滴 / 洒酒：官方规则卡里的水滴（RuleIcon_02 洒杯图）
    r2 = load_art("bar_props_art/RuleIcon_02.png").convert("RGB")
    sub = r2.crop((420, 48, 530, 120))
    sa = np.array(sub).astype(np.int16)
    r, g_, b = sa[..., 0], sa[..., 1], sa[..., 2]
    m = ((r > 150) & (b > 110) & (g_ < 170))
    labs = label_components(m)
    comps: list[tuple[int, Image.Image]] = []
    for lb in np.unique(labs):
        if lb == 0:
            continue
        sel = labs == lb
        area = int(sel.sum())
        if 40 <= area <= 300:                      # 只留小水滴，丢掉下面的大片洒酒色块
            ys, xs = np.where(sel)
            rgba = np.dstack([np.array(sub), (sel * 255).astype(np.uint8)]).astype(np.uint8)
            comps.append((area, Image.fromarray(rgba, "RGBA").crop(
                (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))))
    comps.sort(key=lambda t: -t[0])
    canvas = Image.new("RGBA", (ICON_MAX, ICON_MAX), (0, 0, 0, 0))
    if comps:
        big = comps[0][1]
        sc = min(96 / big.width, 76 / big.height)
        big2 = resize_to(big, int(big.width * sc), int(big.height * sc))
        canvas.alpha_composite(big2, (66 - big2.width // 2 + 8, 86 - big2.height // 2 + 8))
        if len(comps) > 1:
            sm = comps[1][1]
            sc2 = min(58 / sm.width, 46 / sm.height)
            sm2 = resize_to(sm, int(sm.width * sc2), int(sm.height * sc2))
            canvas.alpha_composite(sm2, (34 - sm2.width // 2, 34 - sm2.height // 2))
    save_png(canvas, "icon_drop.png")
    register({
        "id": "icon_drop", "file": "icon_drop.png", "group": "alcohol_icons",
        "label_zh": "水滴 / 洒酒（低度数 / 水）",
        "kind": "official_cropped", "kind_zh": "官方原图裁切（去黑底）",
        "sources": ["bar_props_art/RuleIcon_02.png（官方【洒酒】规则卡上的水滴）"],
        "usage": "低度数 / 喝水 / 清醒类提示。",
        "notes": "从官方规则卡里抠出的玫红水滴（原图黑底已键掉），扁平色块与规则卡同风格。",
    })

    # (e) 火焰：官方无火焰 glyph → 按官方配色/笔触自绘（玫红火体 + 奶油白焰心）
    S = 4
    big = ICON_MAX * S
    rng = np.random.RandomState(11)

    def jitter(pts):
        return [((x + rng.uniform(-0.012, 0.012)) * big, (y + rng.uniform(-0.012, 0.012)) * big)
                for x, y in pts]

    body_pts = jitter([
        (0.50, 0.05), (0.61, 0.19), (0.58, 0.29), (0.69, 0.25), (0.77, 0.41),
        (0.73, 0.57), (0.63, 0.72), (0.52, 0.88), (0.38, 0.83), (0.28, 0.68),
        (0.24, 0.52), (0.31, 0.37), (0.33, 0.24), (0.41, 0.30), (0.40, 0.14),
    ])
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).polygon(body_pts, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.5))
    out = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    body = Image.new("RGBA", (big, big), PINK + (255,))
    body.putalpha(mask)
    out.alpha_composite(body)
    core_pts = [(big * 0.5 + (x - big * 0.5) * 0.62, big * 0.52 + (y - big * 0.52) * 0.74)
                for x, y in body_pts]
    core = Image.new("L", (big, big), 0)
    ImageDraw.Draw(core).polygon(core_pts, fill=255)
    core = core.filter(ImageFilter.GaussianBlur(5))
    core_im = Image.new("RGBA", (big, big), BONE_WARM + (255,))
    core_im.putalpha(core.point(lambda v: int(v * 0.92)))
    out.alpha_composite(core_im)
    flame = out.resize((ICON_MAX, ICON_MAX), Image.LANCZOS)
    save_png(flame, "icon_flame.png")
    register({
        "id": "icon_flame", "file": "icon_flame.png", "group": "alcohol_icons",
        "label_zh": "火焰（高度数 / 灼烧）",
        "kind": "self_drawn", "kind_zh": "自绘（官方配色 #ff56a6 + #f5f5e6）",
        "sources": ["配色：app/assets/ui/ui.json（pink/bone）；笔触参考官方规则卡扁平色块"],
        "usage": "高度数 / 灼烧 / 强酒提示。",
        "notes": "官方没有火焰小图标（T_FireNoise 是噪声贴图、不能当 glyph），按官方玫红 + 奶油白自绘，扁平面块风格。",
    })

    # (f) 官方规则卡缩小版（提示徽章）
    badges = [
        ("badge_glass_x2", "bar_props_art/RuleIcon_01.png", "酒杯 ×2（双倍度数）"),
        ("badge_spill", "bar_props_art/RuleIcon_02.png", "洒酒（倒掉 / 泼出）"),
        ("badge_minus3", "bar_props_art/RuleIcon_03.png", "−3（水 / 降度数）"),
        ("badge_chill", "bar_props_art/RuleIcon_10.png", "冷静（冰块 / 醒酒）"),
    ]
    for iid, rel, label in badges:
        im = load_art(rel)
        im2 = resize_to(im, ICON_MAX, round(im.height * ICON_MAX / im.width))
        save_png(im2, f"{iid}.png")
        register({
            "id": iid, "file": f"{iid}.png", "group": "hint_badges",
            "label_zh": f"提示徽章·{label}",
            "kind": "official_cropped", "kind_zh": "官方原图（等比缩小）",
            "sources": [rel],
            "usage": "对决里提示酒量变化 / 梵诡规则的小卡片（官方规则卡缩小版）。",
            "notes": "官方规则卡原图 704x436，等比缩到 128 宽；内容仍可辨认。",
        })


# ---------------------------------------------------------------- 6) 硬币
def build_coin() -> None:
    for iid, rel, side in (("coin_front", "coin/coin_front.png", "正面·骷髅（约定 front）"),
                           ("coin_back", "coin/coin_back.png", "反面·红恶魔（约定 back）")):
        im = load_m3(rel)
        im2 = resize_to(im, 256, round(im.height * 256 / im.width))
        save_png(im2, f"{iid}.png")
        register({
            "id": iid, "file": f"{iid}.png", "group": "coin",
            "label_zh": f"硬币·{side}",
            "kind": "official_original", "kind_zh": "官方原图（等比缩放）",
            "sources": [f"app/assets/m3/{rel}（原始 T_COINFLIP_I_TYPEA/TYPEB.png）"],
            "usage": "抛硬币 / 硬币计数；正反面各一张，翻转动画用 m3/coin/flip 的 12 帧。",
            "notes": "官方只有一种硬币；金币/银币是钥匙不是币种（见 app/assets/m3/coin.json）。",
        })
    icon = load_m3("coin/coin_icon.png")
    save_png(icon, "coin_icon.png")
    register({
        "id": "coin_icon", "file": "coin_icon.png", "group": "coin",
        "label_zh": "硬币小图标（计数用）",
        "kind": "official_original", "kind_zh": "官方原图",
        "sources": ["app/assets/m3/coin/coin_icon.png（原始 Bacchus_GUI_06…money_coin.png）"],
        "usage": "顶栏硬币计数 / 下注。",
        "notes": "104x104 官方手持硬币图标，原尺寸不缩放。",
    })
    flip = load_m3("coin/flip/coin_flip_09.png")
    flip = resize_to(flip, 192, 192)
    save_png(flip, "coin_flip.png")
    register({
        "id": "coin_flip", "file": "coin_flip.png", "group": "coin",
        "label_zh": "硬币翻转静帧（斜视角）",
        "kind": "official_original", "kind_zh": "官方原图（等比缩放）",
        "sources": ["app/assets/m3/coin/flip/coin_flip_09.png（原始 T_COINFLIP_A_0013.png）"],
        "usage": "硬币翻转中/定格时刻的静态图；完整 12 帧见 app/assets/m3/coin/flip/。",
        "notes": "从官方 12 帧抛币动画里挑的斜视角静帧（能同时看到币面 + 币边）。",
    })


# ---------------------------------------------------------------- 7) 线条
def build_lines() -> None:
    la = load_art("ui_drunk/line_alcohol.png")
    save_png(la, "music_line.png")
    register({
        "id": "music_line", "file": "music_line.png", "group": "lines",
        "label_zh": "醉意波浪线（音乐条 / 分隔线）",
        "kind": "official_original", "kind_zh": "官方原图",
        "sources": ["ui_drunk/line_alcohol.png（与 app/assets/ui/line_alcohol.png 同源）"],
        "usage": "音乐进度条底纹 / 醉意值装饰线 / 分组分隔线（浅灰紫，CSS 可用 hue-rotate 或叠粉光）。",
        "notes": "620x36 官方波浪线，左右带尖峰；拉伸宽度会拉尖峰，建议平铺或保持比例。",
    })
    sh = load_art("ui_drunk/Bacchus_GUI_09_BOARDlayout_02_shikiri.png")
    save_png(sh, "divider_v.png")
    register({
        "id": "divider_v", "file": "divider_v.png", "group": "lines",
        "label_zh": "竖分隔条",
        "kind": "official_original", "kind_zh": "官方原图",
        "sources": ["ui_drunk/Bacchus_GUI_09_BOARDlayout_02_shikiri.png（同 m3/ui/divider_vertical.png）"],
        "usage": "音乐控件分组 / 面板左右分栏的竖向分隔条（20x608，可纵向拉伸）。",
        "notes": "官方棋盘竖分隔条，柔光紫灰渐变，半透明感；建议 opacity .6-.9。",
    })


# ---------------------------------------------------------------- 清单
KIND_LABEL = {
    "official_original": "官方原图",
    "official_cropped": "官方裁切",
    "composite": "合成",
    "self_drawn": "自绘",
}
GROUP_LABEL = {
    "shelf": "酒架 / 架子",
    "frames": "结果 / 标题框",
    "buttons": "按钮三态",
    "music_icons": "音乐控制图标",
    "alcohol_icons": "酒精 / 度数图标",
    "hint_badges": "官方提示徽章",
    "coin": "硬币",
    "lines": "线条 / 分隔",
}
GROUP_ORDER = list(GROUP_LABEL.keys())


def build_manifest() -> dict:
    for it in ITEMS:
        it["kind_zh"] = KIND_LABEL[it["kind"]]
    groups = {g: [it["id"] for it in ITEMS if it["group"] == g] for g in GROUP_ORDER}
    manifest = {
        "generated_by": GENERATED_BY,
        "version": VERSION,
        "title": "M3「酒桌对决」官方 UI 素材包 ui3",
        "count": len(ITEMS),
        "total_bytes": 0,   # 写盘后回填
        "size_budget_bytes": SIZE_BUDGET,
        "design": {
            "reference_size": [SHELF_W, SHELF_H],
            "palette": {
                "ink": "#0b0910", "pink": "#ff56a6", "bone": "#f2e9f4",
                "paper": "#f2eed6", "plum_bg": "#17131b",
            },
            "scale_note": "所有尺寸都按 880x520 酒架为基准；角色尺寸变化时整体 width 百分比或 CSS zoom 缩放，"
                          "图标按 64/128 等比缩放。",
            "bottle_baseline": {
                "y": SHELF_BOARD_Y + 12,
                "from_bottom": SHELF_BASELINE_FROM_BOTTOM,
                "from_top_pct": round((SHELF_BOARD_Y + 12) / SHELF_H * 100, 2),
                "designed_bottle_height": BOTTLE_DESIGN_H,
            },
            "music_dock": {
                "board_front_rect": {"y": SHELF_BOARD_Y + 16, "h": SHELF_BOTTOM - 16},
                "icon_size": MUSIC_ICON,
                "note": "64px 图标正好放在酒架底部木板立面（高 64px）里，即『音乐按钮在吧台里』。",
            },
        },
        "kinds": {
            "official_original": sum(1 for it in ITEMS if it["kind"] == "official_original"),
            "official_cropped": sum(1 for it in ITEMS if it["kind"] == "official_cropped"),
            "composite": sum(1 for it in ITEMS if it["kind"] == "composite"),
            "self_drawn": sum(1 for it in ITEMS if it["kind"] == "self_drawn"),
            "legend": KIND_LABEL,
        },
        "groups": groups,
        "reuse": {
            "bubble": {
                "file": "../ui/bubble.png",
                "w": 1970, "h": 660,
                "slice": {"top": 36, "right": 46, "bottom": 40, "left": 46},
                "note": "对话框/气泡沿用既有 app/assets/ui/bubble.png（官方 DialogueBox），本包不重复复制。",
            },
            "big_bottles": {
                "file": "../ui/drink_*.png / ../ui/bottle_*.png",
                "note": "三瓶大酒沿用 app/assets/ui/ 里的官方酒瓶图（高约 240），放在 shelf_frame 的瓶底基线上。",
            },
        },
        "items": ITEMS,
    }
    return manifest


def write_manifest(manifest: dict) -> None:
    p = OUT / "ui3.json"
    for _ in range(3):
        p.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        total = sum(f.stat().st_size for f in OUT.iterdir() if f.is_file())
        if manifest["total_bytes"] == total:
            break
        manifest["total_bytes"] = total
    p.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    total = sum(f.stat().st_size for f in OUT.iterdir() if f.is_file())
    if total != manifest["total_bytes"]:
        manifest["total_bytes"] = total
        p.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- 预览图
FONT_CJK = Path("C:/Windows/Fonts/msyh.ttc")
FONT_CJK_B = Path("C:/Windows/Fonts/msyhbd.ttc")
FONT_MONO = Path("C:/Windows/Fonts/consola.ttf")


def _font(path: Path, size: int):
    try:
        return ImageFont.truetype(str(path), size)
    except Exception:
        return ImageFont.load_default()


def build_preview() -> None:
    W, H = 1760, 1760
    pv = Image.new("RGBA", (W, H), (22, 17, 24, 255))
    d = ImageDraw.Draw(pv)
    for yy in range(0, H, 40):
        for xx in range(0, W, 40):
            if ((xx // 40) + (yy // 40)) % 2 == 0:
                d.rectangle([xx, yy, xx + 39, yy + 39], fill=(26, 20, 28, 255))
    f_title = _font(FONT_CJK_B, 34)
    f_sub = _font(FONT_CJK, 16)
    f_h2 = _font(FONT_CJK_B, 21)
    f_body = _font(FONT_CJK, 14)
    f_lab = _font(FONT_MONO, 13)
    f_lab2 = _font(FONT_CJK, 13)
    f_lab_cn = _font(FONT_CJK_B, 13)

    def text(x, y, s, font, fill=(235, 225, 240)):
        d.text((x, y), s, font=font, fill=fill)

    # ---------------- 头部
    text(40, 26, "M3「酒桌对决」官方 UI 素材包 · ui3", f_title, (255, 240, 250))
    text(42, 74, f"{len(ITEMS)} 个素材 · 按用途分组 · 标签 = 文件名 + 尺寸 · 来源全部为官方解包纹理 / 已整理官方素材",
         f_sub, (196, 176, 200))
    text(42, 100, f"由 {GENERATED_BY} 生成 · 清单 app/assets/ui3/ui3.json · 说明 research/assets/08_M3官方UI素材包.md",
         f_sub, (140, 122, 148))
    d.line([40, 130, W - 40, 130], fill=(90, 66, 92, 255), width=1)

    # ---------------- ① 酒架
    sx, sy = 40, 152
    text(sx, sy, "① 酒架  shelf_frame.png  —  9-slice 可拉伸 · 三瓶大酒 + 吧台音乐控件摆放示例", f_h2, (255, 160, 205))
    shelf = Image.open(OUT / "shelf_frame.png").convert("RGBA")
    mock = Image.new("RGBA", (shelf.width, shelf.height), (30, 24, 30, 255))
    mock.alpha_composite(shelf)
    bottles = [load_ui(f) for f in ("drink_10.png", "drink_50.png", "drink_100.png")]
    baseline = SHELF_BOARD_Y + 12
    total_w = sum(b.width for b in bottles) + 44
    bx = (SHELF_W - total_w) // 2
    for b in bottles:
        mock.alpha_composite(b, (bx, baseline - b.height))
        bx += b.width + 22
    icons = {k: Image.open(OUT / f"music_{k}.png").convert("RGBA")
             for k in ("prev", "play", "pause", "next")}
    gap = 30
    row_w = 3 * MUSIC_ICON + gap * 2
    ix = (SHELF_W - row_w) // 2
    iy = SHELF_BOARD_Y + 14
    for k in ("prev", "play", "next"):
        mock.alpha_composite(icons[k], (ix, iy))
        ix += MUSIC_ICON + gap
    pv.alpha_composite(mock, (sx, sy + 34))
    text(sx + 8, sy + 34 + SHELF_BOARD_Y - 30,
         "三瓶大酒：官方 app/assets/ui/drink_*.png（高约 240）", f_lab2, (255, 210, 150))
    text(sx + SHELF_W // 2 - 150, sy + 34 + SHELF_H - 1,
         "音乐 4 键：64px 正好放进木板立面（高 64px）", f_lab2, (185, 235, 250))
    # 右侧参数
    nex, ny = sx + shelf.width + 36, sy + 38
    meta = json.loads((OUT / "shelf_frame_meta.json").read_text(encoding="utf-8"))
    lines = [
        ("shelf_frame.png", f"880x520  合成（官方木纹 / 木梁 / 木柱 / 瓶排贴图）"),
        ("9-slice", f"top {meta['slice']['top']} / right {meta['slice']['right']} / "
                    f"bottom {meta['slice']['bottom']} / left {meta['slice']['left']}"),
        ("内容区", f"x{meta['content_rect']['x']} y{meta['content_rect']['y']} "
                   f"{meta['content_rect']['w']}x{meta['content_rect']['h']}"),
        ("木板顶面", f"y={meta['board_top_y']}（{meta['board_top_pct']}% 高）"),
        ("瓶底基线", f"y={meta['bottle_baseline_y']}（距底 {meta['bottle_baseline_from_bottom']}px，"
                     f"{meta['bottle_baseline_from_top_pct']}% 高）"),
        ("木板立面", f"{SHELF_BOTTOM - 16}px 高 —— 正好放 64px 音乐按钮"),
        ("用法", "三瓶官方 drink_*.png 居中站立、瓶底贴基线；"),
        ("", "音乐控件放木板立面；对决底板直接铺这张，不再用大黑框。"),
    ]
    for i, (a, b) in enumerate(lines):
        yy = ny + i * 25
        off = max(96, int(d.textlength(a, font=f_lab_cn)) + 12) if a else 108
        if a:
            text(nex, yy, a, f_lab_cn, (255, 150, 200))
        text(nex + off, yy, b, f_lab2, (206, 190, 212))
    # 瓶排背景板小样
    row_im = Image.open(OUT / "shelf_bottles_row.png").convert("RGBA")
    rw = 400
    row_im2 = resize_to(row_im, rw, round(row_im.height * rw / row_im.width))
    ry = ny + 25 * len(lines) + 18
    text(nex, ry, "shelf_bottles_row.png  可选装饰层（官方瓶排，未压暗）", f_lab2, (200, 184, 208))
    mini = Image.new("RGBA", (rw + 8, row_im2.height + 8), (40, 30, 38, 255))
    mini.alpha_composite(row_im2, (4, 4))
    pv.alpha_composite(mini, (nex, ry + 22))
    text(nex, ry + 22 + mini.height + 4,
         f"{row_im.width}x{row_im.height} · 官方 T_CenterTopBottle_Rear01", f_lab2, (150, 132, 158))

    # ---------------- ② 结算框
    rx, ry2 = 40, 742
    text(rx, ry2, "② 结算框  result_frame.png + result_heading.png", f_h2, (255, 160, 205))
    text(rx, ry2 + 27, "官方撕纸框（中心透明，9-slice）+ 官方标题带（横向 9-slice）", f_body, (168, 152, 176))
    rf = Image.open(OUT / "result_frame.png").convert("RGBA")
    rf_mock = Image.new("RGBA", rf.size, (23, 19, 27, 255))
    rd = ImageDraw.Draw(rf_mock)
    rf_mock.alpha_composite(rf)
    hd = Image.open(OUT / "result_heading.png").convert("RGBA")
    hdw = 540
    hd2 = resize_to(hd, hdw, round(hd.height * hdw / hd.width))
    rf_mock.alpha_composite(hd2, ((rf.width - hdw) // 2, 14))
    f_res = _font(FONT_CJK_B, 27)
    f_res_sub = _font(FONT_CJK, 13)
    tw = rd.textlength("你 赢 了", font=f_res)
    rd.text(((rf.width - tw) / 2, 36), "你 赢 了", font=f_res, fill=(255, 86, 166, 255))
    sub = "解锁结局「永劫沉沦」 · 成就 4/35 · CG +3"
    sw = rd.textlength(sub, font=f_res_sub)
    rd.text(((rf.width - sw) / 2, 138), sub, font=f_res_sub, fill=(228, 214, 234, 255))
    b_imgs = [Image.open(OUT / f"btn_{s}.png").convert("RGBA") for s in ("normal", "hover", "press")]
    b_w = 132
    for i, (bim, lab) in enumerate(zip(b_imgs, ("再来一局", "收手", "收藏"))):
        b2 = resize_to(bim, b_w, round(bim.height * b_w / bim.width))
        bx2 = 82 + i * (b_w + 40)
        rf_mock.alpha_composite(b2, (bx2, 242))
        lw = rd.textlength(lab, font=f_lab2)
        rd.text((bx2 + (b_w - lw) / 2, 242 + (b2.height - 15) / 2), lab, font=f_lab2,
                fill=(24, 18, 24, 255))
    pv.alpha_composite(rf_mock, (rx, ry2 + 32))
    ln1 = f"result_frame.png  {rf.width}x{rf.height}  官方撕纸框（中心透明，填官方深梅 #17131b）"
    rs = BY_ID["result_frame"]["slice"]["top"]
    ln2 = (f"9-slice 四边各 {rs}px · 内容区 {BY_ID['result_frame']['content_rect']['w']}x"
           f"{BY_ID['result_frame']['content_rect']['h']} · result_heading.png "
           f"{hd.width}x{hd.height} 横向 9-slice（左右各 230 固定）")
    text(rx, ry2 + 32 + rf.height + 10, ln1, f_lab2, (168, 152, 176))
    text(rx, ry2 + 32 + rf.height + 30, ln2, f_lab2, (140, 124, 148))

    # ---------------- ③ 按钮三态
    bx3, by3 = 760, 742
    text(bx3, by3, "③ 按钮三态  btn_normal / btn_hover / btn_press", f_h2, (255, 160, 205))
    text(bx3, by3 + 27, "官方 AcceptBUTTON 940x164 → 统一 400x70（底部对齐，按下态自带下压）",
         f_body, (168, 152, 176))
    for i, (nm, lab) in enumerate((("btn_normal", "常态"), ("btn_hover", "悬停"), ("btn_press", "按下"))):
        b = Image.open(OUT / f"{nm}.png").convert("RGBA")
        yy = by3 + 58 + i * 88
        bg = Image.new("RGBA", (b.width + 8, b.height + 8), (40, 30, 38, 255))
        bg.alpha_composite(b, (4, 4))
        pv.alpha_composite(bg, (bx3, yy))
        text(bx3 + b.width + 14, yy + 14, f"{nm}.png", f_lab, (150, 132, 158))
        text(bx3 + b.width + 14, yy + 32, lab, f_lab_cn, (204, 188, 212))
        text(bx3 + b.width + 14, yy + 50, f"{b.width}x{b.height}", f_lab, (120, 106, 128))

    # ---------------- ④ 音乐图标
    mx, my = 760, 1072
    text(mx, my, "④ 音乐控制图标  music_prev / play / pause / next", f_h2, (255, 160, 205))
    text(mx, my + 27, "64x64 透明 · 自绘（官方提示三角 + 官方 N2 竖笔画 + 官方 bone 色）",
         f_body, (168, 152, 176))
    strip = Image.new("RGBA", (440, 92), (52, 30, 34, 255))
    for i, k in enumerate(("prev", "play", "pause", "next")):
        strip.alpha_composite(icons[k], (24 + i * 104, 14))
    pv.alpha_composite(strip, (mx, my + 54))
    for i, k in enumerate(("prev", "play", "pause", "next")):
        text(mx + 24 + i * 104, my + 150, k, f_lab, (150, 132, 158))
    text(mx, my + 172, "摆进酒架底部木板立面即可（64px 正好一行）；浅色底可加 drop-shadow。",
         f_lab2, (168, 152, 176))

    # ---------------- ⑤ 酒精 / 度数图标 + 徽章
    ax, ay = 40, 1268
    text(ax, ay, "⑤ 酒精 / 度数图标  icon_*  —  ≤128x128 透明", f_h2, (255, 160, 205))
    order = ["icon_glass", "icon_skull", "icon_puke", "icon_drop", "icon_flame"]
    for i, iid in enumerate(order):
        im = Image.open(OUT / f"{iid}.png").convert("RGBA")
        cx0 = ax + i * 168
        cell = Image.new("RGBA", (150, 150), (34, 27, 35, 255))
        cell.alpha_composite(im, ((150 - im.width) // 2, (150 - im.height) // 2))
        pv.alpha_composite(cell, (cx0, ay + 32))
        text(cx0 + 2, ay + 188, iid, f_lab, (150, 132, 158))
        text(cx0 + 2, ay + 204, f"{im.width}x{im.height}", f_lab, (120, 106, 128))
    text(ax, ay + 244, "官方提示徽章  badge_*  —  官方规则卡等比缩小（128 宽，提示用）", f_body, (200, 184, 208))
    for i, iid in enumerate(("badge_glass_x2", "badge_spill", "badge_minus3", "badge_chill")):
        im = Image.open(OUT / f"{iid}.png").convert("RGBA")
        cx0 = ax + i * 168
        pv.alpha_composite(im, (cx0 + 10, ay + 272))
        text(cx0 + 2, ay + 272 + im.height + 6, iid, f_lab, (150, 132, 158))

    # ---------------- ⑥ 硬币 / 线条
    cx6 = 900
    text(cx6, ay, "⑥ 硬币 + 线条  —  官方一枚币（正 / 反 / 小图标 / 翻转静帧）+ 醉意波浪线", f_h2, (255, 160, 205))
    coins = [("coin_front", "正面·骷髅"), ("coin_back", "反面·恶魔"), ("coin_flip", "翻转静帧"), ("coin_icon", "小图标")]
    for i, (iid, lab) in enumerate(coins):
        im = Image.open(OUT / f"{iid}.png").convert("RGBA")
        im2 = resize_to(im, 104, round(im.height * 104 / im.width))
        cx0 = cx6 + i * 128
        pv.alpha_composite(im2, (cx0 + 8, ay + 40))
        text(cx0 + 2, ay + 40 + im2.height + 6, iid, f_lab, (150, 132, 158))
        text(cx0 + 2, ay + 40 + im2.height + 22, lab, f_lab2, (176, 160, 186))
    mline = Image.open(OUT / "music_line.png").convert("RGBA")
    pv.alpha_composite(mline, (cx6, ay + 246))
    text(cx6, ay + 246 + mline.height + 6, "music_line.png  620x36  官方醉意波浪线（音乐条 / 分隔线）",
         f_lab2, (150, 132, 158))
    dv = Image.open(OUT / "divider_v.png").convert("RGBA")
    dv2 = resize_to(dv, 10, 110)
    strip2 = Image.new("RGBA", (44, 134), (44, 32, 42, 255))
    strip2.alpha_composite(dv2, (17, 12))
    pv.alpha_composite(strip2, (1520, ay + 40))
    text(1512, ay + 182, "divider_v", f_lab, (150, 132, 158))
    text(1512, ay + 198, "20x608", f_lab, (120, 106, 128))

    # ---------------- 底部
    fy = H - 112
    d.line([40, fy - 14, W - 40, fy - 14], fill=(90, 66, 92, 255), width=1)
    kinds = {}
    for it in ITEMS:
        kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
    summary = "  ·  ".join(f"{KIND_LABEL[k]} {v}" for k, v in kinds.items())
    text(40, fy, f"共 {len(ITEMS)} 个素材  |  {summary}  |  ui3 目录总大小见 ui3.json", f_body, (196, 176, 200))
    text(40, fy + 24, "官方原图 / 官方裁切 = 按钮、硬币、酒杯、骷髅、水滴、规则徽章、线条、标题带；"
                       "合成 = 酒架；自绘 = 音乐图标、火焰（官方无对应图标）", f_body, (150, 132, 158))
    text(40, fy + 46, "气泡复用 app/assets/ui/bubble.png；三瓶大酒复用 app/assets/ui/drink_*.png —— 都不重复打包。",
         f_body, (150, 132, 158))
    text(40, fy + 68, "预览图由 tools/pipeline/build_ui3.py 生成；不修改 app/renderer、app/main.js、app/preload.js。",
         f_body, (120, 106, 128))
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    pv.convert("RGB").save(PREVIEW, optimize=True)
    print(f"  预览图: {PREVIEW.relative_to(ROOT)}  ({PREVIEW.stat().st_size / 1024:.0f} KB)")


# ---------------------------------------------------------------- 报告
def _fmt_bytes(n: int) -> str:
    return f"{n / 1024:.0f} KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:.2f} MB"


def build_doc(manifest: dict) -> None:
    total = manifest["total_bytes"]
    groups = manifest["groups"]
    kind_count = {}
    for it in ITEMS:
        kind_count[it["kind"]] = kind_count.get(it["kind"], 0) + 1
    kind_line = " / ".join(f"{KIND_LABEL[k]} {v}" for k, v in
                           sorted(kind_count.items(), key=lambda kv: list(KIND_LABEL).index(kv[0])))

    # 各组表格
    tables = {}
    for g in GROUP_ORDER:
        rows = ["| id | 文件 | 尺寸 | 大小 | 类型 | 来源 |", "|---|---|---|---|---|---|"]
        for iid in groups[g]:
            it = BY_ID[iid]
            src = "<br>".join(it["sources"])
            if len(src) > 120:
                src = src[:117] + "…"
            rows.append(f"| `{it['id']}` | `{it['file']}` | {it['w']}×{it['h']} | "
                        f"{_fmt_bytes(it['bytes'])} | {it['kind_zh']} | {src} |")
        tables[g] = "\n".join(rows)

    shelf = BY_ID["shelf_frame"]
    result = BY_ID["result_frame"]
    heading = BY_ID["result_heading"]
    button = BY_ID["btn_normal"]

    kind_table = "\n".join(
        f"| `{it['file']}` | {it['kind_zh']} | {'✓' if it['alpha'] else '—'} | "
        f"{' / '.join(it['colors'])} |" for it in ITEMS)

    json_sha = hashlib.sha256((OUT / "ui3.json").read_bytes()).hexdigest()[:16]
    doc = f"""# 08 · M3 官方 UI 素材包（ui3）

> 阶段：M3「酒桌对决」官方 UI 素材整理（只做素材 / 清单 / 预览，**不改** `app/renderer/*`、`app/main.js`、`app/preload.js`）
> 产物：`app/assets/ui3/`（{len(ITEMS)} 个素材 + 2 个 JSON，{_fmt_bytes(total)}）＋ 预览图 `docs/images/M3_uikit_preview.png` ＋ 本清单
> 脚本：`tools/pipeline/build_ui3.py`（幂等：每次清空 ui3 重建，无时间戳；连跑两次产物 sha256 一致）
> 数据源：`export/FemmeSoule/art/**` 官方解包纹理、`app/assets/m3/**` 已整理素材、`app/assets/ui/**` 既有桌宠素材（只读）
> 版权：素材归 Alliance Arts / 作者所有，仅本机个人非商业二创使用，不随仓库分发。
> 预览图：[`docs/images/M3_uikit_preview.png`](../../docs/images/M3_uikit_preview.png)

---

## 0. 结论先行

| 类别 | 数量 | 目录内文件 | 说明 |
|---|---|---|---|
| 酒架 / 架子 | 2 素材 + 1 meta | `shelf_frame.png`、`shelf_bottles_row.png`、`shelf_frame_meta.json` | 官方木纹/木梁/木柱/瓶排贴图**合成**的 9-slice 酒架，三瓶大酒直接站上去 |
| 结果 / 标题框 | 2 | `result_frame.png` `result_heading.png` | 官方撕纸框（中心透明）+ 官方标题带 |
| 按钮三态 | 3 | `btn_normal/hover/press.png` | 官方 AcceptBUTTON 三态统一 400×70 |
| 音乐控制图标 | 4 | `music_prev/play/pause/next.png` | 官方无播放图标 → 用官方三角 + N2 笔画**自绘** 64×64 |
| 酒精 / 度数图标 | 5 | `icon_glass/skull/puke/drop/flame.png` | 官方原图裁切为主，火焰自绘（官方无火焰 glyph） |
| 官方提示徽章 | 4 | `badge_glass_x2/spill/minus3/chill.png` | 官方规则卡等比缩小（提示用） |
| 硬币 | 4 | `coin_front/back/icon/flip.png` | 复用 `m3/coin`（官方一枚币，正/反/静帧/小图标） |
| 线条 / 分隔 | 2 | `music_line.png` `divider_v.png` | 官方醉意波浪线 / 竖分隔条 |
| 复用（不重复打包） | — | `app/assets/ui/bubble.png`、`app/assets/ui/drink_*.png` | 气泡与三瓶大酒沿用既有素材 |

合计 **{len(ITEMS)} 个素材 / {_fmt_bytes(total)}**（{kind_line}），远小于 6 MB 预算。
所有 PNG 命名 = 小写英文 + 下划线；全部是 RGBA PNG：除 `shelf_frame.png`（满幅矩形，四边不透明）外，其余都带透明像素（图标/按钮/气泡型整张透明，结算框/标题带是中心透明）。

### 对照三条硬要求

| 用户要求 | 本包怎么满足 |
|---|---|
| 对决不要大黑框 | 用 `shelf_frame.png` 当对决底板（官方木架 + 虚化瓶排 + 木板台面），不再用黑色圆角框；结果页用 `result_frame.png` 撕纸框 |
| 三个大酒瓶放在官方架子类 UI 上 | 酒架已留出 `content_rect`（{shelf['content_rect']['w']}×{shelf['content_rect']['h']}）与**瓶底基线 y={shelf['bottle_baseline_y']}**（距底 {shelf['bottle_baseline_from_bottom']}px），官方 `drink_*.png`（高约 240）三瓶居中站立 |
| 音乐暂停/上一首/下一首按钮在吧台里 | `music_*.png` 为 64×64，正好放进酒架底部木板立面（高 64px）；`music_line.png` / `divider_v.png` 做进度条与分组线 |
| 随角色尺寸缩放 | 酒架/框全部按 880×520 设计，9-slice 或整体等比缩放；图标 64/128 等比；见 §5 |

---

## 1. 目录与复跑

```
app/assets/ui3/
├─ shelf_frame.png            酒架外框 880×520（9-slice）
├─ shelf_frame_meta.json      9-slice / 内容区 / 瓶底基线
├─ shelf_bottles_row.png      官方瓶排背景板（透明，可选装饰层）
├─ result_frame.png           官方撕纸框（{result['w']}×{result['h']}，中心透明）
├─ result_heading.png         官方标题带（{heading['w']}×{heading['h']}）
├─ btn_normal/hover/press.png 官方主按钮三态 400×70
├─ music_prev/play/pause/next.png  64×64 自绘音乐图标
├─ icon_glass/skull/puke/drop/flame.png  酒精/度数图标（≤128）
├─ badge_glass_x2/spill/minus3/chill.png 官方提示徽章（128 宽）
├─ coin_front/back/icon/flip.png         硬币
├─ music_line.png / divider_v.png        线条
└─ ui3.json                   清单（来源 / 用途 / 9-slice / 颜色 / hash）
```

复跑（幂等）：

```bash
C:\\Users\\ASUS\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe tools/pipeline/build_ui3.py
```

---

## 2. 逐项来源

### 2.1 酒架 `shelf_frame.png`（合成，{shelf['w']}×{shelf['h']}）

官方只导出**材质纹理**、没有导 UMG 控件，也没有单独一张「空酒架」图，所以用官方纹理拼一张：

| 部件 | 来源纹理 | 处理 |
|---|---|---|
| 背板 | `bar_env/T_Shelf01_C.png`（官方酒架深胡桃木） | 压暗 0.58 + 暖光 + 竖向明暗 |
| 顶部木梁 | `bar_env/T_Ceilingbeam01_C.png` | 裁一条 + 压暗 + 下沿阴影 |
| 两侧立柱 | `bar_env/T_Pillar01_C.png` | 压暗 + 内沿高光 / 外沿暗边 |
| 木板台面 | `bar_env/T_Ceilingbeam01_C.png`（转 90° 取横向木纹） | 顶面提亮 1.55 / 立面压暗渐变 |
| 背后瓶排 | `bar_env/T_CenterTopBottle_Rear01.png`（官方自带 alpha 的瓶排贴图） | 压暗 0.52 + 虚化 2.4px + 上下渐隐，充当“吧台后面一排酒”的氛围层 |

**9-slice 建议**（同时写在 `shelf_frame_meta.json` 与 `ui3.json`）：

| 参数 | 值 | 作用 |
|---|---|---|
| `top` | 44 | 保住顶部木梁 |
| `right` | 52 | 保住右侧立柱 |
| `bottom` | 80 | 保住木板（台面 + 立面） |
| `left` | 52 | 保住左侧立柱 |
| `min_size` | 104×124 | 再小就破坏边框 |

其它关键坐标：

- **内容区**：`x=52, y=44, w={shelf['content_rect']['w']}, h={shelf['content_rect']['h']}`
- **木板顶面**：`y={shelf['board_top_y']}`；**瓶底基线**：`y={shelf['bottle_baseline_y']}`（距底 {shelf['bottle_baseline_from_bottom']}px，即 {round((SHELF_BOARD_Y + 12) / SHELF_H * 100, 2)}% 高度处）
- **木板立面高度**：{SHELF_BOTTOM - 16}px —— 正好塞下 64px 音乐按钮（见 2.4）
- 瓶底基线在 9-slice 横拉时**恒定**（因为 bottom slice 固定），三瓶不会“飘”
- ⚠ 用 `border-image` 时内容区底边 = `y=440`（木板顶面）：瓶子放在内容区底部就等于站在木板上；要精确踩到 `y=452` 基线再加 `12px` 偏移
- 设计建议：三瓶官方 `drink_*.png`（高约 {BOTTLE_DESIGN_H}）居中、间距 20–24px，整体约占 {BOTTLE_DESIGN_W}px 宽

**怎么用**（CSS 伪代码，实际样式由你写）：

```css
.btl-shelf {{
  width: 100%; aspect-ratio: 880 / 520;
  background: url(../assets/ui3/shelf_frame.png) center/100% 100% no-repeat;
}}
/* 若只改宽度不改高度，用 9-slice： */
.btl-shelf-frame {{
  border-style: solid; border-width: 44px 52px 80px;
  border-image: url(../assets/ui3/shelf_frame.png) 44 52 80 52 fill / 44px 52px 80px stretch;
}}
.btl-shelf-bottle {{                 /* 三瓶大酒 */
  position: absolute; bottom: calc(var(--shelf-h) * 0.1308); /* = 68/520 */
  height: calc(var(--shelf-h) * 0.4615);                     /* 240/520 */
}}
```

> 说明：`shelf_bottles_row.png` 是同一张官方瓶排（去白底、不虚化）的独立层。若你的布局固定宽度、想让背景瓶更清晰，叠在背板上；表里的 `shelf_frame.png` 已自带**虚化**版本，9-slice 拉伸也不会穿帮。

### 2.2 结果 / 结算框 `result_frame.png` + `result_heading.png`

| 文件 | 来源 | 处理 |
|---|---|---|
| `result_frame.png` {result['w']}×{result['h']} | `bar_props_art/RuleIcon_05.png`（官方 8 张规则卡共用的**撕纸外框**） | 提取外框环 → 中心挖透明、纸色统一官方米白 `#f2eed6`、内沿投影、细颗粒 |
| `result_heading.png` {heading['w']}×{heading['h']} | `ui_common/FRAME_HEADING_NORMAL.png`（经 `m3/ui/heading_frame.png`） | 裁掉上下空白，保留两端藤蔓雕花 |

- `result_frame` 9-slice：四边各 **约 {result['slice']['top']}px**（中心可拉伸），内容区见 `ui3.json` 的 `content_rect`；min 约 {result['slice']['top'] * 2}×{result['slice']['top'] * 2}
- 用法：`result_frame` 当边框（中心填官方深梅 `#17131b` 或半透明），顶部叠 `result_heading`（左右各 230 固定、横向拉伸），中间放「你赢了/你输了」和成就文案，底部三颗 `btn_*`
- 为什么不是黑框：撕纸框是官方规则卡/提示卡的外框，比黑圆角框更“官方”；中心透明，颜色由你控制

### 2.3 按钮三态 `btn_normal/hover/press.png`

- 来源：`ui_gui_atlas/Bacchus_GUI_05_AcceptBUTTON_Base_Button_Normal/Hovered/Pressed.png`（官方 940×164，游戏里的确认/接受按钮）
- 处理：统一缩到 **{BUTTON_W}×{BUTTON_H}**，底部对齐；常态灰、悬停玫红、按下态原图内容整体下压 18/164 → 视觉上有下压手感
- 9-slice：`top 22 / right 96 / bottom 24 / left 96`（长按钮横向拉伸不毁圆头）
- 备选：`m3/ui/btn_base_*`（次按钮，367×64）与 `btn_small_*`（266×56）仍在 `app/assets/m3/ui/`，未复制进 ui3

### 2.4 音乐控制图标 `music_prev/play/pause/next.png`（自绘）

官方资源里**没有**播放/暂停/箭头图标（343 张拆包纹理里都没有），所以按用户要求「用官方线条/配色自绘」：

| 图 | 构造 |
|---|---|
| `music_play` | 官方 `ui_common/fam_serif_Wait_icon.png`（奶油白提示三角）顺时针转 90° |
| `music_prev` | 同上反向 + 官方 `ui_common/N2_1_Number_blackborder.png` 的竖笔画（去掉黑描边） |
| `music_next` | 三角 + 竖笔画 |
| `music_pause` | 官方 N2「1」的竖笔画 ×2 |

- 尺寸 **64×64** 透明；颜色 = 官方 bone `#f5f5e6`（与官方提示三角一致）
- 默认深色吧台使用；浅色背景可 `filter: drop-shadow(0 1px 1px #0b0910)`
- 摆位：酒架底部木板立面高 64px，四个图标正好一行，即“音乐按钮出现在吧台里”

### 2.5 酒精 / 度数图标 `icon_*`（≤128）

| 图 | 来源 | 用途 |
|---|---|---|
| `icon_glass` | 官方 `T_GLASS_A_TYPEB_0010`（= `m3/ui/glass_typeb.png`） | 酒杯 / 度数 / 醉意 |
| `icon_skull` | 官方成就像素图 `m3/achievements/A10.png` 的头骨（去平涂深底） | 烈酒 / 危险度 |
| `icon_puke` | 官方 `ui_gui_atlas/Bacchus_GUI_09_BOARDlayout_02_rule01.png`（红圈呕吐脸） | 醉意警告 / 禁吐 |
| `icon_drop` | 官方规则卡 `RuleIcon_02`（洒酒卡）里的玫红水滴 | 水 / 低度数 / 清醒 |
| `icon_flame` | **自绘**（官方不存在火焰 glyph；`T_FireNoise` 是噪声贴图） | 高度数 / 灼烧 |

另附 **官方提示徽章**（规则卡等比缩到 128 宽，提示用）：`badge_glass_x2`（×2）、`badge_spill`（洒酒）、`badge_minus3`（−3/水）、`badge_chill`（冷静/冰）。

### 2.6 硬币 `coin_*`

- 全部复用 `app/assets/m3/coin/`（官方只有一种硬币；金币/银币其实是「钥匙」）
- `coin_front` 骷髅面 / `coin_back` 红恶魔面（505×509 → 256 宽）
- `coin_icon` 104×104 官方小图标原尺寸；`coin_flip` 从官方 18 帧抛币动画里挑的斜视角静帧（`coin_flip_09`）
- 完整 12 帧翻转动画仍在 `app/assets/m3/coin/flip/`

### 2.7 线条 `music_line.png` / `divider_v.png`

| 文件 | 来源 | 用途 |
|---|---|---|
| `music_line.png` 620×36 | `ui_drunk/line_alcohol.png`（官方醉意波浪线） | 音乐进度条底纹 / 醉意装饰线 / 分组线 |
| `divider_v.png` 20×608 | `ui_drunk/Bacchus_GUI_09_BOARDlayout_02_shikiri.png` | 音乐控件分组 / 面板竖向分隔 |

> 气泡（对话框）**不重复打包**：直接用既有 `app/assets/ui/bubble.png`（官方 DialogueBox，1970×660）；
> 三瓶大酒也用既有 `app/assets/ui/drink_*.png` / `bottle_*.png`。

### 2.8 与现有 DOM 的对接建议（只给建议，不改代码）

现有 `app/renderer/` 里已经有的节点，可以直接换成本包素材（样式细节你按需改）：

| 现有节点 | 现在用的素材 | 建议换成 | 关键参数 |
|---|---|---|---|
| `#battle .btl-shelf`（三瓶大酒底板） | `m3/ui/hand_panel_3w.png` | `ui3/shelf_frame.png` | `border-image: url(...) 44 52 80 52 fill / 44px 52px 80px stretch`（**border-width 必须写成 44px 52px 80px，别用 border-image-width:1**，否则 44/80px 的边框会被压成 3px） |
| `#battle .btl-result`（胜负结算） | `m3/ui/heading_frame.png` | `ui3/result_frame.png` | 四边 43px；`border-width: 43px`；内部填 `rgba(23,19,27,.92)` |
| `#battle .btl-result .btl-r-title` | 无 | `ui3/result_heading.png` | 作为背景带，`background-size: 100% 100%`，高度固定 |
| `#battle .btl-btn`（对决按钮） | `m3/ui/btn_small_*` | `ui3/btn_normal|hover|press.png` | `background-size: 100% 100%` 或 9-slice；三态切换 |
| `#musicCtl .mc-btn`（吧台音乐控件） | 文本 `‹ ❚❚ ›` | `ui3/music_prev|play|pause|next.png` | 64×64 图标放进按钮；`play/pause` 二选一换图 |
| `#musicBar` / 醉意线 | `ui/line_alcohol.png` | `ui3/music_line.png` | 620×36，保持比例或裁剪平铺 |
| `#battle .btl-cup .deg` / `.btl-shelf-bottle .deg` | 文字 | `ui3/icon_glass|flame|drop.png` | 高度 `1em` 行内图标：`<img style="height:1em;vertical-align:-.12em">` |
| `#battle .btl-shelf` 装饰层 | 无 | `ui3/shelf_bottles_row.png` | 绝对定位铺在背板，宽 100%，`pointer-events:none` |
| 硬币计数 | `app/assets/ui/coin.png` | `ui3/coin_icon.png`（104×104）或 `ui3/coin_front.png` | 按 14–20px 缩放 |

> 本包只提供素材和参数，不改 `app/renderer/*`、`app/main.js`、`app/preload.js`；上面这些是给写 CSS/JS 的人照着接的说明。

---

## 3. 全量清单（脚本生成）

每组逐个文件，尺寸 / 大小 / 类型 / 来源：

### 3.1 酒架 / 架子

{tables['shelf']}

### 3.2 结果 / 标题框

{tables['frames']}

### 3.3 按钮三态

{tables['buttons']}

### 3.4 音乐控制图标（自绘）

{tables['music_icons']}

### 3.5 酒精 / 度数图标

{tables['alcohol_icons']}

### 3.6 官方提示徽章

{tables['hint_badges']}

### 3.7 硬币

{tables['coin']}

### 3.8 线条 / 分隔

{tables['lines']}

### 3.9 是否带 alpha / 主色

| 文件 | 类型 | alpha | 主色（量化） |
|---|---|---|---|
{kind_table}

---

## 4. 选中了什么、放弃了什么

**用了**：

- `bar_env/T_Shelf01_C`、`T_Ceilingbeam01_C`、`T_Pillar01_C`、`T_CenterTopBottle_Rear01`（酒架拼合）
- `bar_props_art/RuleIcon_01/02/03/05/10`（撕纸框 + 水滴 + 提示徽章）
- `ui_gui_atlas/Bacchus_GUI_05_AcceptBUTTON_*`（按钮三态）、`Bacchus_GUI_09_BOARDlayout_02_rule01`（禁吐图标）
- `ui_common/FRAME_HEADING_NORMAL`（标题带）、`fam_serif_Wait_icon` + `N2_1_Number_blackborder`（音乐图标笔画）
- `ui_drunk/line_alcohol`、`Bacchus_GUI_09_BOARDlayout_02_shikiri`（线条）
- `bar_props_art/T_GLASS_A_TYPEB_0010`（酒杯）、`m3/achievements/A10`（骷髅）、`m3/coin/*`（硬币）

**放弃 / 没用**：

- `T_ChainShelf01_C`：是灰白金属/石板 atlas，不是成品架子，且石板部分与整体暖木色不搭
- `T_Board01_C`：吧台 atlas（木 + 白石材 + 暗色）UV 展开图，直接裁容易带上无关材质，改用更纯的 `T_Shelf01_C`
- `ui_gui_atlas/Bacchus_GUI_28_MessageObi`：全屏暗角层（77% 透明），做结果框遮罩可以，但不是“框”，未打包
- `m3/ui/heading_frame_serif`：与 heading_frame 同尺寸的 serif 变体，本包只留一张标题带
- `T_SPECIALART_*` / 画册 `Still_*`：4K 宣传插画，风格是插画不是 UI，未用于拼合

---

## 5. 缩放 / CSS 用法建议

1. **一个基准**：酒架 `880×520`，其它元素都按它定位；角色/窗口缩放时给根元素一个 `--uic`（或沿用现有 `uiScale` + `zoom`），酒架宽度 = `calc(var(--uic) * 880px)`。
2. **9-slice 归 9-slice**：`shelf_frame` / `result_frame` / `result_heading` / `btn_*` 都带 slice，改宽度不改高度时用 `border-image`（示例见 §2.1），不要直接 `background-size:100% 100%` 拉扁。
3. **比例缩放最简单**：若整块 UI 与角色同比例缩放，直接 `width:100%; aspect-ratio` + `background-size:100% 100%`，木纹拉伸看不出来。
4. **图标别用 emoji**：音乐图标 / 度数图标都是 64/128 PNG，按 `width: calc(64px * var(--uic))` 缩放；`image-rendering` 保持默认（矢量感）。
5. **瓶底基线**：`bottom: 13.08%`（68/520）——无论整体缩放到多大，三瓶的底边都贴在木板上。
6. **9-slice 最小尺寸**：酒架 104×124、结算框约 {result['slice']['top'] * 2}×{result['slice']['top'] * 2}、标题带 460×约 60；小于这个数就把元素放大，别压扁。

---

## 6. 缺口说明（官方没有的东西）

1. **没有播放/暂停/箭头图标**：全部导出纹理里没有，音乐图标是自绘（构造见 §2.4）。
2. **没有火焰 glyph**：`T_FireNoise` 是 noise 贴图，不能当图标；`icon_flame` 自绘。
3. **没有“空酒架”成品 UI**：官方只导出材质，因此 `shelf_frame.png` 是官方纹理拼合（来源逐条见 §2.1），不是一张官方现成图。
4. **没有 Turn / VS / 胜负文字横幅**：`07_M3数据盘点.md` 已记录该缺口；本包也没做，文字请用官方字体/配色自己排。
5. **没有 9-slice 元数据**：官方 UMG 里是 NineSlice 参数但没导出，本包的 slice 是按像素量出来的建议值。
6. **硬币只有一种**：金币/银币 = 钥匙，不是币种；本包按官方一枚币处理正反面。
7. **酒杯只有一种杯型**（TYPEA/TYPEB 两套动画帧，形状差别小）；`icon_glass` 只取一张。
8. **官方规则卡内容未做透明化**：`badge_*` 是整张规则卡缩小（黑底 + 撕纸框），不是透明 glyph；要纯透明背景请用 `icon_*`。

---

## 7. 校验

- 本清单由 `build_ui3.py` 生成，各表尺寸/大小/哈希与磁盘文件一致；`ui3.json` 自带每项 sha256；
- `ui3.json` 文件本身 sha256 = `{json_sha}`（用于比对清单是否变化）；
- 幂等：脚本先清空 `app/assets/ui3/` 再重建，无时间戳、随机种子固定；**已实测**连跑两次，全部 28 个文件 sha256 一致；
- 体积预算：ui3 目录 **{_fmt_bytes(total)}**（{total} B），远小于 6 MB 上限；
- 命名：全部 `^[a-z0-9_]+\\.png$`；未覆盖 `app/assets/ui/` 与 `app/assets/m3/` 任何既有文件（只读引用）；
- 未修改 `app/renderer/*`、`app/main.js`、`app/preload.js`（本脚本只写 ui3 / 预览图 / 本文件）。
"""
    DOC.write_text(doc, encoding="utf-8")
    print(f"  报告: {DOC.relative_to(ROOT)}  ({DOC.stat().st_size / 1024:.0f} KB)")


# ---------------------------------------------------------------- 校验
def validate() -> None:
    problems: list[str] = []
    for it in ITEMS:
        f = it["file"]
        if not re.fullmatch(r"[a-z0-9_]+\.png", f):
            problems.append(f"命名不合规: {f}")
        r = re.fullmatch(r"btn_(normal|hover|press)\.png", f)
        if r and it["w"] > BUTTON_W:
            problems.append(f"按钮超宽: {f}")
        if f.startswith("music_") and f.endswith(".png") and f != "music_line.png":
            if (it["w"], it["h"]) != (MUSIC_ICON, MUSIC_ICON):
                problems.append(f"音乐图标尺寸不对: {f} {it['w']}x{it['h']}")
        if f.startswith("icon_") or f.startswith("badge_"):
            if max(it["w"], it["h"]) > ICON_MAX:
                problems.append(f"图标超过 {ICON_MAX}: {f}")
    if BY_ID["shelf_frame"]["w"] > 900:
        problems.append("酒架超宽")
    total = sum(p.stat().st_size for p in OUT.iterdir() if p.is_file())
    if total > SIZE_BUDGET:
        problems.append(f"ui3 超过 6MB: {_fmt_bytes(total)}")
    for p in (DOC, PREVIEW):
        if not p.exists():
            problems.append(f"缺产物: {p}")
    if problems:
        for p in problems:
            warn(p)
        raise SystemExit("[fatal] 校验失败")
    print(f"  [ok] 校验通过：{len(ITEMS)} 个素材，ui3 共 {_fmt_bytes(total)}")


# ---------------------------------------------------------------- main
def main() -> None:
    print("[build_ui3] M3 官方 UI 素材包")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)

    print("  + 酒架")
    build_shelf()
    print("  + 结果框 / 标题带")
    build_frames()
    print("  + 按钮三态")
    build_buttons()
    print("  + 音乐图标")
    build_music_icons()
    print("  + 酒精 / 度数图标")
    build_alcohol_icons()
    print("  + 硬币")
    build_coin()
    print("  + 线条")
    build_lines()

    manifest = build_manifest()
    write_manifest(manifest)
    print(f"  + 清单 ui3.json（{len(ITEMS)} 项）")

    print("  + 预览图")
    build_preview()
    manifest = json.loads((OUT / "ui3.json").read_text(encoding="utf-8"))
    print("  + 报告")
    build_doc(manifest)
    validate()

    print(f"\n完成：{len(ITEMS)} 个素材 / {_fmt_bytes(manifest['total_bytes'])}")
    print(f"  输出目录: {OUT.relative_to(ROOT)}")
    print(f"  清单:     {(OUT / 'ui3.json').relative_to(ROOT)}")
    print(f"  预览图:   {PREVIEW.relative_to(ROOT)}")
    print(f"  报告:     {DOC.relative_to(ROOT)}")
    if WARNINGS:
        print(f"  [warn] {len(WARNINGS)} 条警告")


if __name__ == "__main__":
    main()
