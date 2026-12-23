# -*- coding: utf-8 -*-
"""Generate 03_精灵素材可用性.md"""
import json, os, collections

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
A = os.path.join(ROOT, "research", "assets")
C = json.load(open(os.path.join(A, "action_catalog.json"), encoding="utf-8"))
cov = json.load(open(os.path.join(A, "data", "sprite_coverage.json"), encoding="utf-8"))
actions = C["actions"]
fbs = C["flipbooks"]
mouth = C["mouth_table"]
by_name = {a["name"]: a for a in actions}

def tbl(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") for x in r) + " |")
    return "\n".join(out)

# group sprite folders from coverage sizes
import glob
from PIL import Image
manifest = collections.defaultdict(list)
for p in glob.glob(os.path.join(ROOT, "export", "FemmeSoule", "sprites", "Texture", "**", "*.png"), recursive=True):
    top = os.path.relpath(p, os.path.join(ROOT, "export", "FemmeSoule", "sprites", "Texture")).split(os.sep)[0]
    with Image.open(p) as im:
        manifest[top].append((os.path.relpath(p, os.path.join(ROOT, "export", "FemmeSoule", "sprites", "Texture")), im.size))
FOLDER_INFO = {
    "T_FAM_CHEERS_A_TYPEA": ("单层（无 BACK/FRONT）", "PF_FAM_CHEERS_A_TYPEA（24f）"),
    "T_FAM_PUKE_A_01": ("BACK + FRONT 两层", "PF_FAM_PUKE_A_01_BACK/FRONT（33f）"),
    "T_FAM_PUKE_A_02": ("BACK + FRONT 两层（含 1 张 2K 变体）", "PF_FAM_PUKE_A_02_BACK/FRONT（37f）"),
    "T_FAM_RESULT_A_TYPEA_01": ("BACK + FRONT 两层", "FP_FAM_RESULT_A_TYPEA_01_BACK/FRONT（20f）"),
    "T_FAM_RESULT_A_TYPEB_01": ("BACK + FRONT 两层", "FP_FAM_RESULT_A_TYPEB_01_BACK/FRONT（20f）"),
    "T_FAM_RESULT_A_TYPEC_01": ("BACK + FRONT 两层", "FP_FAM_RESULT_A_TYPEC_01_BACK/FRONT（4f）"),
    "T_FAM_STANDBY_A_TYPEC_02": ("BACK + FRONT 两层", "PF_FAM_STANDBY_A_TYPEC_02_BACK/FRONT（6f）"),
    "T_FAM_STAND": ("单张静态立绘（非序列）", "无 flipbook，UE Sprite 立绘"),
    "T_FAM_TRICK": ("单层/DOUBLE 组合图（720x720/1280x720）", "PF_FAM_TRICK_* 共 9 个 flipbook（42f）"),
    "T_FAM_WIN_A_TYPEA_BACK": ("BACK 层", "PF_FAM_WIN_A_TYPEA_BACK（32f）"),
    "T_FAM_WIN_A_TYPEA_FRONT": ("FRONT 层", "PF_FAM_WIN_A_TYPEA_FRONT（32f）"),
}
rows = []
for folder in sorted(manifest):
    files = manifest[folder]
    sizes = collections.Counter(f"{w}x{h}" for _, (w, h) in files)
    layers, fbm = FOLDER_INFO.get(folder, ("—", "—"))
    rows.append([f"`{folder}`", len(files), "、".join(f"{k}×{v}" for k, v in sizes.items()), layers, fbm])

# flipbook coverage (only FAM)
fam_rows = []
for f in fbs:
    if not f["is_femme_soule"]:
        continue
    fam_rows.append([f"`{f['name']}`", f["total_frames"], f["unique_sprites"], f["local_png_present"],
                     f["local_missing"], f["local_coverage"], f["resolutions"]])

# local-PNG buildable actions
BUILDABLE = [
    ["Result_A1 / Result_B1（20f 循环）", "FP_FAM_RESULT_A_TYPEA_01_BACK+FRONT / TYPEB", "back+front 合成后 20 帧循环，首末帧相同", "小憩/结算彩蛋"],
    ["Result_C1（4f 循环）", "FP_FAM_RESULT_A_TYPEC_01_BACK+FRONT", "4 帧极短特写循环", "表情彩蛋"],
    ["Puke_01（33f）", "PF_FAM_PUKE_A_01_BACK+FRONT", "9+9 张精灵，33 帧播放", "醉酒/呕吐演出"],
    ["Puke_02（37f）", "PF_FAM_PUKE_A_02_BACK+FRONT", "10+10 张（含 2K 变体）", "醉酒/呕吐演出（更剧烈）"],
    ["Win（32f）", "PF_FAM_WIN_A_TYPEA_BACK+FRONT", "9+4 张精灵拼 32 帧", "胜利"],
    ["Cheers_A（24f）", "PF_FAM_CHEERS_A_TYPEA", "7 张精灵拼 24 帧", "举杯"],
    ["Standby_C02（6f）", "PF_FAM_STANDBY_A_TYPEC_02_BACK+FRONT", "3+3 张精灵拼 6 帧", "待机小变体（抱大玩偶）"],
    ["Trick 9 变体（42f ×9）", "PF_FAM_TRICK_TYPE-*", "73 张精灵（720x720 单帧 / 1280x720 组合）", "魔术/洗牌特写"],
    ["STAND 立绘 ×2", "T_FAM_STAND1_I_TYPEA / STAND2_I_TYPEA", "2220x4312 全身立绘，静态", "点击面板/设定卡"],
    ["10 个 Standby 的口型", "Mouth 24 张 + mouth_table", "A1/A2 两档 + 03 的 V1/V2 变体", "idle 说话"],
]
mouth_rows = []
for m in mouth:
    mouth_rows.append([f"`{m['clip']}`", m["frames"], m["fps"],
                       f"A1 {m['A1']['texture_pos_3840']} / {m['A1']['texture_size_3840']}",
                       f"A2 {m['A2']['texture_pos_3840']} / {m['A2']['texture_size_3840']}",
                       "有 48 帧变体" if m["has_frame_variants"] else "无"])

md3 = f"""# 03 · 本地精灵素材（sprites\\Texture + sprites\\Mouth）可用性

## 0. 结论先行

1. **sprites\\Texture = 160 张「逐帧整张 PNG」，不是 sprite sheet / atlas**：每张就是一帧完整画布（带 alpha），直接 `Image.open` 即用，**不需要切片**。多个动作分 `BACK`（身体）+ `FRONT`（手臂/道具/前景）两层，合成顺序 = **先 BACK 再 FRONT**。
2. **分辨率不统一**：1920x1080 ×84、1280x720 ×56、720x720 ×17（TRICK 特写）、2220x4312 ×2（STAND 立绘）、2560x1440 ×1（PUKE_A_02 的 2K 变体）。同一动作的 BACK/FRONT 同尺寸，可直接 alphaComposite。
3. **覆盖结论**：54 个 flipbook 中 **24 个 FAM flipbook 的帧 100% 在本地（157/157 唯一精灵）**；30 个非 FAM flipbook（GHOST/FIRE/TRICKEFFECT/COINFLIP/GLASS）本地 **0 张**，共缺 311 个精灵引用。
4. **只用本地 PNG 能实现的动作 = 这 24 个 FAM flipbook 覆盖的动作**（Result A1/B1/C1、Puke 01/02、Win TYPEA、Cheers A、Standby C02、Trick 9 变体）+ 2 张 STAND 立绘 + 10 个 Standby 的口型。**idle A/B、Drink、多数 Cheers、Bow、Proposal、Shuffle、Result A2/B2/C 都没有 alpha 帧** → 只能走 MP4 绿幕抠像。
5. **口型系统可用且已本地验证**：`mouth_table.json` 的 11 个 clip 覆盖 10 个 Standby A + 1 个 Cheers_Still；口型坐标在 3840x2160 画布上，贴到 1280x720 用 /3、1920x1080 用 /2、2560x1440 用 /1.5；`preview/mouth_overlay_demo.png` 已验证对齐。

## 1. sprites\\Texture 分组清单（11 组 / 160 张）

{tbl(["目录", "张数", "分辨率", "层结构", "对应 flipbook"], rows)}

## 2. 布局与「切片」怎么理解

- **不是图集**：没有 atlas、没有帧坐标表；文件名即帧号（`..._0001.png` = 第 1 帧）。
- **整画布带 alpha**：同一动作的所有帧都是同尺寸全画布，角色在画布中的位置固定，直接叠到桌宠窗口即可对齐。
- **BACK/FRONT 分层**：Result/Puke/Win/Standby_C02 有 `BACK` 与 `FRONT` 两套同名帧，逐帧 `alphaComposite(BACK → FRONT)` 得到完整画面（这也是游戏里 PaperFlipbook 的渲染方式）。
- **flipbook 的帧引用**：`flipbooks.json → keys[].sprite + frameRun`，按 `frameRun` 重复该精灵就是完整时间线；例如 Result_A_TYPEA_01 的 20 帧 = 3+3 个唯一精灵（`_0001/_0010/_0013`）按帧重复。
- **Trick 特写**：`T_FAM_TRICK` 是 720x720 单帧（BOTTLE/CARD/RULE 各 10 帧）+ 1280x720 的 DOUBLE 组合（BOTTLE-BOTTLE 等 4 组合 × 11 帧），做「手势魔术特写」用。

## 3. 24 个 FAM flipbook 的本地覆盖（逐条）

{tbl(["Flipbook", "总帧数", "唯一精灵", "本地已有", "缺失", "覆盖", "分辨率"], fam_rows)}

- 合计：**引用唯一精灵 157 个，本地 157 个，缺失 0**。
- 本地还有 3 张不在 flipbook 引用里的图：`T_FAM_STAND1_I_TYPEA`、`T_FAM_STAND2_I_TYPEA`（2220x4312 立绘）和 `T_FAM_PUKE_A_02_BACK_0009_2K`（2K 变体）。
- 非 FAM 的 30 个 flipbook（GHOST 13 / FIRE 3 / TRICKEFFECT 6 / COINFLIP 5 / GLASS 4）本地 0 帧，缺 311 个引用；需要的话要重新从 pak 导出对应 Texture。

## 4. 仅用本地 PNG 能实现的动作（逐个）

{tbl(["动作", "素材", "如何播放", "桌宠用途"], BUILDABLE)}

## 5. 已验证：本地 PNG 合成 = 官方 GIF（证据）

`preview/flipbook_vs_gif_composite.png`：把 BACK+FRONT 两层层叠、压平白底，与官方 GIF 同帧对比：

| 动作 | 对比帧 | MAD（0-255） | 前景 IoU |
|---|---|---|---|
| Puke_01 | f0/f11/f22/f32 | 1.45-1.74 | 0.86-0.91 |
| Puke_02 | f0/f12/f24/f36 | 2.06-2.43 | 0.88-0.95 |
| Result_A1 | f0/f6/f13/f19 | 1.93-1.94 | 0.99 |
| Standby_C02 | f0/f2/f4/f5 | 2.18 | 1.00 |

→ 差异只来自 GIF 的白底/调色/缩放，说明**本地 PNG 就是官方 GIF 的源帧**，直接可用于桌宠（还自带 alpha，比 GIF 更好）。

## 6. sprites\\Mouth 口型素材（24 张 / 11 个 clip）

- 尺寸：宽 60-208px、高 18-176px 的小图（不是整脸，只是嘴部），RGBA。
- 用法：`mouth_table.json` 给出每个 clip 的 A1（小张嘴）/A2（大张嘴）两档：`TexturePosition`（在 3840x2160 画布上的左上角）+ `TextureSize` + 每帧 `FrameOffsetY`（嘴随身体上下浮动的修正）。
- **坐标换算**：3840x2160 → 1920x1080 除以 2、1280x720 除以 3、2560x1440 除以 1.5。
- `STANDBY_A_TYPEA_03` 有 48 组 `FrameVariants`（逐帧变体），其余 clip 为固定 A1/A2 两档。
- 覆盖：`STANDBY_A_TYPEA_01/02/03/04/05/06/08/09/10/13` + `CHEERS_A_TYPEA_Still`。**没有 07/11/12/14/15** 的口型 → 用这 10 个待机打底即可（它们本来就相似）。

{tbl(["Clip", "帧数", "fps", "A1 位置/尺寸(3840)", "A2 位置/尺寸(3840)", "逐帧变体"], mouth_rows)}

## 7. 缺口与建议

| 缺口 | 影响 | 建议 |
|---|---|---|
| idle A01-A15、B01/B02 无 alpha 帧 | 待机身体必须来自 MP4 绿幕抠像 | 抠 17 个 standby MP4（构图稳定，cuts=0），用 /2 或 /3 缩放后与 Mouth 对齐 |
| Drink / Cheers / Bow / Proposal / Shuffle / Result A2/B2/C 无 alpha 帧 | 这些动作无法用本地 PNG 直接做 | 要么 MP4 抠像；要么接受「画面版」放到独立面板 |
| GHOST/FIRE/TRICKEFFECT/COINFLIP/GLASS 精灵 0 张 | 无法做特效层 | 若需要，用 repak 补导对应 Texture |
| Mouth 缺 07/11/12/14/15 与所有 Drink/Cheers 口型 | 说话时只有 10 个待机可配口型 | 喝/干杯时不说话；或补用 `CHEERS_A_TYPEA_Still` 的口型 |
"""
open(os.path.join(A, "03_精灵素材可用性.md"), "w", encoding="utf-8").write(md3)
print("03 md", len(md3))
