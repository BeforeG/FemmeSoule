# -*- coding: utf-8 -*-
"""Generate research/assets/README.md, 01_GIF解析与动作节奏.md, 02_游戏内资产对齐.md"""
import json, os, csv, statistics

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
A = os.path.join(ROOT, "research", "assets")
C = json.load(open(os.path.join(A, "action_catalog.json"), encoding="utf-8"))
rhythm = {it["file"]: it for it in json.load(open(os.path.join(A, "data", "gif_rhythm.json"), encoding="utf-8"))["items"]}
match = json.load(open(os.path.join(A, "data", "gif_mp4_match.json"), encoding="utf-8"))
flipbooks = json.load(open(os.path.join(ROOT, "export", "FemmeSoule", "asset_map", "flipbooks.json"), encoding="utf-8"))

def fmt_pct(p):
    return f"{p:.0f}%"

def esc(s):
    return str(s).replace("|", "\\|")

def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(esc(x) for x in r) + " |")
    return "\n".join(out)

def short(name):
    return name.replace("FemmeSoule_", "").replace(".gif", "")

# ---------------- README ----------------
actions = C["actions"]
by_name = {a["name"]: a for a in actions}
mp4s = C["mp4_fam_all"]
fbs = C["flipbooks"]
da = C["da_fam_anim"]
gif_only = [a for a in actions if a["game_asset"]["only_promo"]]
no_mp4_but_fb = [a for a in actions if not a["game_asset"]["mp4"] and a["game_asset"]["flipbook"]]
mp4_only = [m for m in mp4s if not m["has_gif"]]
da_with_video = [d for d in da if d["has_video"]]

readme = f"""# FemmeSoule 桌宠素材盘点与动作节奏分析（research/assets）

> 阶段目标：只做「素材盘点 + 动作节奏分析」，不写桌宠代码。
> 所有原始资产只读，未做任何修改；本目录只放分析产物（报告 / catalog / 截图 / 采样图 / 分析脚本）。

## 结论先行（数字都是实测）

1. **游戏内正式动画是 MP4 视频，不是 PaperFlipbook 序列**。`DA_FamAnim_*`（72 个）中 {len(da_with_video)} 个的 `mediaSource` 指向 `/Game/Bacchus/Movie/Fam/T_FAM_*.mp4`；54 个 Fam 视频已从 pak 导出：**2560x1440 / H.264 / 24fps / 纯绿 #00FF00 背景**（例：STANDBY_A_TYPEA_01 = 48 帧 2.000s）。
2. **PaperFlipbook 是并行的第二套资产**：54 个 flipbook 里只有 **24 个属于 FemmeSoule**（Result A1/B1/C1、Puke 01/02、Win TYPEA、Cheers A、Standby C02、Trick 9 变体），其余 30 个是 GHOST / FIRE / TRICKEFFECT / COINFLIP / GLASS（别的角色或特效）。这 24 个的帧 PNG 本地 **100% 齐全（带 alpha）**。
3. **73 个官方 GIF 已全量解析**：{len(actions)} 个 FemmeSoule + 17 个 Darling（另一角色 / 玩家第一人称手部动作）。全部 **1280x720、无 alpha、白底**，GIF delay 为 40/50ms 两级量化，按 48 帧 = 2000ms 反推 **有效帧率 24fps**。
4. **GIF 与 MP4 是同一套动画的两个版本**：{len([a for a in actions if a["game_asset"]["mp4"]])} 个 GIF 能逐帧对到游戏 MP4（掩码 MAD 一致性 std ≤0.4，`data/gif_mp4_match.json`）；{len(no_mp4_but_fb)} 个 GIF 只对应 flipbook（{", ".join(a["name"] for a in no_mp4_but_fb)}）；{len(gif_only)} 个 GIF 只有设定集版本（{", ".join(a["name"] for a in gif_only)}）。
5. **节奏全部是「关键姿态 + 停留」的纸片动画**，不是平滑 24fps：Standby_A01 在 48 帧里只有 **6 个关键姿态、每姿态停留 ~330-340ms**；Drink 类 9~32 个关键姿态，单次停留 80-340ms；游戏内 `T_FAM_PUKE_A_06.mp4` 例外（132 帧里 106 个内容关键帧，接近逐帧）。
6. **只用本地 PNG（alpha）能直接实现的动作**：Result A1/B1/C1、Puke 01/02、Win TYPEA、Cheers A、Standby C02、Trick 9 变体、2 张 STAND 立绘，以及 10 个 Standby 的口型（Mouth 24 张）。**idle A/B、Drink、大部分 Cheers、Bow、Proposal 等没有本地 alpha 帧**，需要走 MP4 绿幕抠像（已验证可行，见 `preview/chromakey_test.png`）。
7. **抠像质量可用**：`chromakey=0x00FF00:0.12:0.04` 后半透明像素仅 0.05%-0.17%，发丝边缘干净；但 54 个 Fam 视频里 **{len([m for m in mp4s if m["camera_cuts"] and m["camera_cuts"] > 0])} 个含镜头切换/特写**（构图会跳），适合做「Cut-in 演出窗」，不适合当原地桌宠动画；{len([m for m in mp4s if not m["camera_cuts"]])} 个构图稳定（cuts=0）。
8. **音频**：`voices.csv` 709 条，F 标记（FemmeSoule）80 条 = `BAR_F_*` 33 + `BATTLE_F-TRICK_*` 47；动作匹配最佳的是 CHEERS 18 条(high)、WIN 10 条(high)、DRINK 46 条(medium)；**呕吐没有台词语音**，只有 SE（KeyPuke / PaperPuke / PlayerVomit / LEVEL4_OVERKILL_PUKE_SE）。

## 文件导航

| 文件 | 内容 |
|---|---|
| `README.md` | 本文件：总览 + 结论 + 导航 |
| `01_GIF解析与动作节奏.md` | 73 个 GIF 全量解析：帧数/fps/时长/循环/关键节点/分组/归属 |
| `02_游戏内资产对齐.md` | GIF↔MP4↔Flipbook↔DA_FamAnim 对齐；54 MP4 + 54 Flipbook + 72 DA 归类表；Event/Player/SpecialArt 内容 |
| `03_精灵素材可用性.md` | Texture 160 / Mouth 24 的分辨率、布局、切片、覆盖与「本地 PNG 能做什么」 |
| `04_关键帧采样.md` | contactsheet 索引与内容说明（GIF 组图 / MP4 组图 / 细节图 / 抠像与合成验证图） |
| `05_音频映射.md` | 语音命名规律、动作→语音前缀推荐、可直接用的 SE 清单 |
| `06_桌宠动作可用性建议.md` | 按动作给实现方式 / 触发 / 时长 / 语音 / SE 的落地矩阵 |
| `action_catalog.json` | 机器可读总目录：56 动作 + 54 MP4 + 54 Flipbook + 72 DA + 11 口型 + 709 语音前缀 + 69 SE |
| `data/*.json` | 中间分析数据（GIF 逐帧扫描、节奏、MP4 探查/运动/构图、GIF-MP4 匹配） |
| `contactsheets/` | 关键帧拼图（14 张）：GIF 组图 5 + MP4 组图 6 + 细节逐帧图 3 |
| `preview/` | 切片示例、精灵总览、口型叠加验证、绿幕抠像验证、flipbook↔GIF 合成验证 |
| `_scripts/` | 全部分析脚本（可复跑） |

## 复跑方式

```
python research/assets/_scripts/gif_scan.py        # 73 GIF 逐帧 delay/hash/差异
python research/assets/_scripts/gif_rhythm.py      # GIF 关键姿态/停留/循环性
python research/assets/_scripts/mp4_probe.py       # 85 MP4 ffprobe
python research/assets/_scripts/mp4_motion.py      # Fam MP4 内容关键帧/运动量
python research/assets/_scripts/bbox_camera.py     # Fam MP4 构图稳定性/镜头切换
python research/assets/_scripts/align_assets.py    # GIF→MP4 掩码 MAD 匹配
python research/assets/_scripts/sprite_analysis.py # 精灵覆盖 + flipbook↔GIF 合成验证
python research/assets/_scripts/make_gif_sheets.py # GIF contactsheet
python research/assets/_scripts/make_mp4_sheets.py # MP4 contactsheet
python research/assets/_scripts/detail_sheets.py   # 喝酒/干杯/待机BC 细节图
python research/assets/_scripts/chroma_test.py     # 绿幕抠像验证
python research/assets/_scripts/preview_sprites.py # 切片/口型验证图
python research/assets/_scripts/build_catalog.py   # 汇总 action_catalog.json
python research/assets/_scripts/make_reports1.py   # 生成 README + 01
python research/assets/_scripts/make_reports2.py   # 生成 02
python research/assets/_scripts/make_reports3.py   # 生成 03
python research/assets/_scripts/make_reports4.py   # 生成 04 + 05
python research/assets/_scripts/make_reports5.py   # 生成 06
```
"""
open(os.path.join(A, "README.md"), "w", encoding="utf-8").write(readme)
print("README.md", len(readme))

# ---------------- 01 GIF ----------------
GROUP_CN = {
    "standby": "待机 Standby", "standby_variant": "待机变体 B/C", "drink": "喝酒 Drink",
    "cheers": "干杯 Cheers", "proposal": "求婚/劝酒 Proposal", "proposal_accepted": "接受 ProposalAccepted",
    "result": "结算 Result", "shuffle": "洗牌 Shuffle", "bow": "鞠躬 Bow", "puke": "呕吐 Puke",
    "victory": "胜利 Victory",
}
STATION = {a["name"]: a for a in actions}
rows = []
for g in ["standby", "standby_variant", "drink", "cheers", "proposal", "proposal_accepted",
          "result", "shuffle", "bow", "puke", "victory"]:
    for a in [x for x in actions if x["group"] == g]:
        rows.append([f"`{a['name']}`", a["frames"], a["duration_ms"], a["n_keyposes"],
                     a["loop"], a["loop_mad"], a["game_asset"]["mp4"] or a["game_asset"]["flipbook"] or "（仅设定集）",
                     "是" if a["needs_surface"] else "否"])

# per-group key moment tables
km_rows = []
for a in actions:
    if a["group"] in ("standby", "standby_variant") and a["name"] not in ("Standby_A_Blink", "Standby_B02"):
        continue
    kms = "；".join(f"f{k['frame']}({fmt_pct(k['pct'])}) {k['label']}" for k in a["key_moments"])
    km_rows.append([f"`{a['name']}`", a["frames"], a["duration_ms"], kms])

keys_rows = []
for a in actions:
    if a["group"] != "standby":
        continue
    holds = ",".join(str(k["dur_ms"]) for k in a["keys"])
    starts = ",".join(f"f{k['start']}" for k in a["keys"])
    keys_rows.append([f"`{a['name']}`", a["frames"], holds, starts, a["loop_mad"]])

darling = [it["file"] for it in rhythm.values()] if False else [f for f in
           json.load(open(os.path.join(A, "data", "gif_scan_raw.json"), encoding="utf-8"))["items"] if f["file"].startswith("Darling_")]
darling_rows = []
PLAYER_MAP = {
    "Darling_Cheers": "T_FAM_CHEERS_A_TYPEA（欢呼）", "Darling_Choice_No": "B-CANCEL（选择-否）",
    "Darling_Choice_Standby": "（选择待机，无直接视频）", "Darling_Choice_Yes": "B-CONFIRM（选择-是）",
    "Darling_CoughBlood": "T_PLAYER_BLOODVOMIT_A（咳血）", "Darling_Drink": "T_FAM_DRINK_A_TYPEA_01（喝酒）",
    "Darling_Standby": "（待机）", "Darling_Trick_Bell": "T_PLAYER_BELL_A（铃铛魔术）",
    "Darling_Trick_CoinToss": "T_PLAYER_COINTOSS_A_01（抛硬币）", "Darling_Trick_Doping": "T_PLAYER_DOPING_A（下药）",
    "Darling_Trick_Hammer": "T_PLAYER_HAMMER_A（锤子）", "Darling_Trick_IcePick": "T_PLAYER_ICEPICK_A（冰锥）",
    "Darling_Trick_Lighter": "T_PLAYER_LIGHTER_A（打火机）", "Darling_Trick_Pray": "T_PLAYER_PRAY_A（祈祷）",
    "Darling_Trick_PukeyKiss": "T_PLAYER_PUKEYKISS_A（亲吻）", "Darling_Trick_ResetShot": "T_PLAYER_RESETSHOT_A（重置射击）",
    "Darling_Trick_TwoHand": "T_PLAYER_TWOHAND_A（双手）",
}
for d in darling:
    n = d["file"].replace(".gif", "")
    darling_rows.append([f"`{d['file']}`", d["n_frames"], d["total_ms"], d["n_unique_frames"],
                         PLAYER_MAP.get(n, "—")])

md1 = f"""# 01 · 73 个官方 GIF 全量解析与动作节奏

## 0. 一句话结论

73 个 GIF = **56 个 FemmeSoule + 17 个 Darling**；全部 **1280x720、无透明通道、白底**；按 GIF delay（40/50ms）反推 **有效 24fps**（48 帧恰好 2000ms）；动画节奏是「**关键姿态 + 停留**」；56 个 FemmeSoule 里 **{len([a for a in actions if a["game_asset"]["mp4"]])} 个能逐帧对到游戏 MP4**、{len(no_mp4_but_fb)} 个对应 flipbook、{len(gif_only)} 个仅设定集有。

## 1. 解析方法与硬指标

- 解析工具：Python + Pillow，逐帧读 `frame.info['duration']`；透明性检查每个像素 RGBA 的 alpha；循环性检查首帧 vs 末帧像素 MAD（0-255 灰度差），并用「该差值 / 相邻关键帧步长」判定闭合跳变是否等于正常一步。
- **尺寸**：73 个全部 1280x720（16:9）。
- **帧率**：delay 只有 40ms 与 50ms 两级（每 5 帧左右出现一次 50ms），平均 41.67ms/帧 → 24fps。所有 48 帧的待机 GIF 总时长都是 2000ms。
- **透明度**：73 个全部 `has_transparency=false`（alpha 全 255），GIF 里的背景是白/米白实测值（不是绿幕）。→ **GIF 不能直接当透明桌宠素材**（详见 03/06）。
- **循环**：GIF 的 NETSCAPE loop 扩展都是 0（浏览器里无限循环），但**内容语义**上一次性和可循环要分开看，见下表 `循环` 列。
- **内容去重**：`n_unique_frames` 远小于帧数（如 Drink_A2 86 帧只有 21 个不同画面），证明是纸片动画的「停留帧」。

## 2. 56 个 FemmeSoule GIF 总表

| GIF（FemmeSoule_ 前缀省略） | 帧数 | 时长 ms | 关键姿态数 | 可循环 | 首末帧MAD | 对应游戏资产 | 需要独立面 |
|---|---|---|---|---|---|---|---|
{chr(10).join(table([], r) if False else "| " + " | ".join(str(x) for x in r) + " |" for r in rows)}

> 「需要独立面」= 构图不稳定（有镜头切换或大特写），不能简单地贴在一个固定大小的透明窗口里，需要单独的 cut-in 面板/裁切窗口。

## 3. 分组解析（含关键节点）

### 3.1 待机 Standby A01-A15（15 个，主力 idle）

- 全部 **48 帧 / 2000ms / 6 个关键姿态**，每个姿态停留约 330-340ms（≈8 帧 @24fps）。
- 6 个姿态是**左右轻微摇摆 + 上下呼吸**（口型表 `FrameOffsetY` 也按 8 帧一档变化：848→845→842→845→848→851，3840 画布上 ±3px）。
- 首末帧 MAD = 3.58~3.76，与相邻关键帧步长（3.4~3.7）几乎相等 → **闭合跳变 = 正常一步，可无缝循环**。
- A01-A15 之间的差别极小（同一骨架的不同微姿态/服饰细节），适合随机轮换避免机械感。
- `Standby_A_Blink`：前 40 帧同 A 组，**f40/f44/f47 是眨眼三姿态**（83%-100%），眨眼段 80+80+90+80ms ≈ 330ms → 可做「idle + 每 6~10 秒插一次眨眼」。
- 关键节点：0ms 中立 → ~660ms 最低点 → ~1000ms 回中 → ~1320ms 回摆 → 2000ms 循环点。

| GIF | 帧数 | 各关键姿态停留(ms) | 关键姿态起始帧 | 首末MAD |
|---|---|---|---|---|
{chr(10).join("| " + " | ".join(str(x) for x in r) + " |" for r in keys_rows)}

### 3.2 待机变体 Standby B/C（8 个）

| GIF | 帧数 | 时长 | 关键姿态/节奏 | 内容判读 |
|---|---|---|---|---|
""" + "\n".join(
    f"| `{a['name']}` | {a['frames']} | {a['duration_ms']}ms | {a['n_keyposes']} keys，停留 {','.join(str(k['dur_ms']) for k in a['keys'])} ms | {DESC} |"
    for a, DESC in [
        (by_name["Standby_B01"], "正面 idle 变体，身体轻微左右摆（构图稳定）"),
        (by_name["Standby_B02"], "举杯小口喝的快速循环（12 帧 500ms，0.5 秒一个 sip）"),
        (by_name["Standby_C01"], "6 帧 250ms 微循环：正面小幅表情/姿态变化"),
        (by_name["Standby_C02"], "6 帧 250ms：俯身抱住大玩偶/大瓶（翻转书版，本地 PNG 齐全）"),
        (by_name["Standby_C03"], "6 帧 250ms：脸部特写微动"),
        (by_name["Standby_C05"], "24 帧 1000ms：**手部特写**（转硬币/戒指），插入镜头"),
        (by_name["Standby_C06"], "19 帧 790ms：**手部特写**，小物件抛接"),
        (by_name["Standby_C07"], "24 帧 1000ms：**道具特写**，粉色物件（鱼形）翻转/落下"),
    ]) + f"""

- ⚠️ **Standby_C04 在设定集 GIF 里不存在**（目录里 C01/C02/C03/C05/C06/C07，缺 C04），但游戏内有 `T_FAM_STANDBY_A_TYPEC_04.mp4`（47 帧，cuts=13）。→ 设定集漏了一张，游戏资产是齐的。
- C05/C06/C07 是「手/道具插入镜头」不是全身构图（bbox 宽度只有画面 13%-29%），做桌宠要作为**局部小窗**或直接跳过。
- 循环判定：B01 首末 MAD 15.2（≈1.5 步）建议加 1 帧交叉淡化；C05 24.8、C06 8.2、C07 12.8 都不适合硬循环。

### 3.3 喝酒 Drink（7 个）—— 明确的 base + 变体结构

- **结构**：`Drink_A_Base` 是「端杯/放下」的循环基底（30 帧 1250ms，9 keys）；`A1/A2`、`B1/B2`、`C1/C2` 是「弱/强」两档反应的完整演出。
- **命名规律（实测）**：`A` = 中景全身；`B` = 近景/仰头喝；`C` = 特写/醉态（有镜头切换）；数字 `1` = 弱/短（A1 79f 3.29s、B1 63f 2.62s、C1 84f 3.50s），`2` = 强/长（A2 86f 3.58s、B2 70f 2.93s、C2 104f 4.33s）。
- 动作节点（以 A1 为例，模板 ±2 帧）：举杯 f0(0%) → 杯到嘴边 f17(22%) → 喝下/仰头 f26-35(33-44%) → 停顿咽下 f43(56%) → 放下杯 f52-61(67-78%) → 收势 f69+(89%)。
- **A2 / B2**：f19-47 / f23-54 之间**镜头切到脸部特写**（喝的动作在特写里完成），然后切回中景摊手（喝爽了）。→ 需要独立面。
- **C1 / C2**：多镜头段落（手+杯特写 → 低头醉态 → C2 结尾 f103 醉态比 V），C2 32 个关键姿态、11 次镜头切换，是「喝醉」演出而不是原地动作。
- `Drink_A_Base`（30f 1250ms，9 keys）：未见对应 MP4（同帧数/时长都对不上）→ 设定集独有，节奏上就是 A1 去掉吞咽段的循环基底，桌宠可循环「端杯待喝」。

### 3.4 干杯 Cheers（4 个）

| GIF | 帧数 | 时长 | 关键姿态 | 首末MAD | 内容判读 |
|---|---|---|---|---|---|
| `Cheers_A` | 33 | 1370ms | 7 | 17.8 | 举杯到位后**定格**（末段 700ms 不动），面向镜头炫杯 |
| `Cheers_B` | 48 | 2000ms | 11 | 30.4 | 仰头喝 + 举杯大幅动作，最后定格 |
| `Cheers_C1` | 39 | 1620ms | 10 | 19.6 | 空镜 → 瓶/杯前景 → 人物入画（前景虚化），构图在变 |
| `Cheers_C2` | 82 | 3430ms | 21 | 33.9 | 举杯 → 切低角度瓶/杯 → 切脸部特写举杯，多镜头 |

- 关键节点（A）：举杯 0% → 杯到脸前 30% → 定格 56%-100%。→ 桌宠可做「举杯回应」的一次性反应，结尾停格后再切回 idle。

### 3.5 求婚/劝酒 Proposal（3）+ 接受 ProposalAccepted（3）

- `Proposal_A/B/C`：14 帧 / 580ms / 5 keys —— 双手合拢 → 举起信物 → 递向镜头 → 保持。三变体几乎相同（差异在信物/表情），逐帧对比 MAD 极小。
- `ProposalAccepted_A/B/C`：8 帧 / 330ms / 4 keys —— 前倾 → 点头 → 抬头 → 定格。是**极短的点头回应**，适合做「点一下头」的确认反馈。
- 对应游戏资产：`T_FAM_SUGGEST_A_TYPEA/B/C`（14f）与 `T_FAM_YES_A_TYPEA/B/C`（8f），MAD 一致性 std 0.13-0.25 → 强匹配。

### 3.6 结算 Result（6）

| GIF | 帧数 | 时长 | 关键姿态 | 循环 | 对应资产 | 判读 |
|---|---|---|---|---|---|---|
| `Result_A1` | 20 | 830ms | 4 | ✅ 首末帧完全相同(MAD=0) | `flipbook FP_FAM_RESULT_A_TYPEA_01` | 抱着腿坐/漂浮的可爱姿势，定格循环 |
| `Result_B1` | 20 | 830ms | 4 | ✅ MAD=0 | `flipbook FP_FAM_RESULT_A_TYPEB_01` | 同 A1 的另一姿势 |
| `Result_A2` | 13 | 540ms | 6 | ❌ | `T_FAM_RESULT_A_TYPEA_02.mp4` | 站立/双手在胸前的小动作 |
| `Result_B2` | 13 | 540ms | 6 | ❌ | `T_FAM_RESULT_A_TYPEB_02.mp4` | 同上另一版 |
| `Result_C` | 23 | 960ms | 8 | ❌ | `T_FAM_RESULT_A_TYPEC.mp4` | 倚靠/醉瘫在桌上的中景 |
| `Result_C1` | 4 | 180ms | 4 | ✅ MAD=0.12 | `flipbook FP_FAM_RESULT_A_TYPEC_01` | 4 帧特写定格（极短循环） |

→ 桌宠里 `Result_A1/B1` 是**最适合当「小憩/待机彩蛋」的循环**，因为首末帧完全相同且本地 PNG 齐全。

### 3.7 洗牌 Shuffle（2）/ 鞠躬 Bow（1）/ 呕吐 Puke（5）/ 胜利 Victory（1）

- `Shuffle_A`（18f 750ms 8keys，首末MAD 3.76≈1步）：低头看牌 → 洗牌 → 收牌，可硬循环。
- `Shuffle_B`（23f 960ms 8keys，首末MAD 3.75）：同 A 但收尾停 380ms，对应 `T_FAM_SHUFFLE_A_TYPEB.mp4`（MAD std 0.03 强匹配）。
- `Bow`（34f 1430ms 9keys）：抬头 → 低头 → 弯腰（f13-14 最深，410ms 停留）→ 起身。对应 `T_FAM_BOW_A.mp4`（std 0.06 强匹配）。首末 MAD 19.2 > 步长 → 一次性。
- Puke：
  - `Puke_01`（33f 1370ms 9keys）= `flipbook PF_FAM_PUKE_A_01`（本地 PNG 9+9 帧齐全）；
  - `Puke_02`（37f 1540ms 10keys）= `flipbook PF_FAM_PUKE_A_02`；
  - `Puke_03`（24f 1000ms 7keys）= `T_FAM_PUKE_A_03.mp4`，**f22-23 淡出到白场（角色消失）**；
  - `Puke_04`（119f 4960ms 33keys）= `T_FAM_PUKE_A_04.mp4`，长演出、7 次镜头切换；
  - `Puke_05`（24f 1000ms 8keys，首末MAD 3.96≈1步）= `T_FAM_PUKE_A_05.mp4`，抱大瓶/反胃循环。
- `Victory_B`（12f 500ms 4keys）：举拳比 V 的短反应，对应 `T_FAM_WIN_A_TYPEB.mp4`（std 0.14）。

## 4. 动作关键节点总表（帧号 / 百分比 / 毫秒）

> 帧号按 24fps、总帧数换算；「模板+视觉判读」= 依据关键姿态切换点 + contactsheet 目视，误差约 ±2 帧。完整 56 行在 `action_catalog.json` 的 `actions[].key_moments`。

| GIF | 帧数 | 时长ms | 关键节点 |
|---|---|---|---|
{chr(10).join("| " + " | ".join(str(x) for x in r) + " |" for r in km_rows)}

## 5. Darling 归属（另一角色，只辨认不细做）

17 个 `Darling_*.gif` **不是 FemmeSoule**：内容与游戏 `T_PLAYER_*` 一一对应（玩家/另一角色的第一人称手部魔术镜头，绿幕 2560x1440）。命名对照：

| GIF | 帧数 | 时长ms | 不同画面数 | 对应游戏视频/动作 |
|---|---|---|---|---|
{chr(10).join("| " + " | ".join(str(x) for x in r) + " |" for r in darling_rows)}

> 结论：桌面宠物做 FemmeSoule 时**不要混用 Darling 素材**；两者画风一致但角色、用途不同（Darling = 玩家的手/互动视角）。

## 6. 常见误判提醒

1. GIF 的 loop 扩展都是「无限循环」，但 **只有语义上的循环动作才该循环**（drink/bow/puke 结尾都有定格，硬循环会闪回）。
2. GIF 白底 ≠ 透明；把白色当透明会吃掉白衬衫、脸部高光、眼白。
3. GIF 帧率不是 25fps：Pillow 用中位 delay 会得到 25fps 的错觉，按总帧数/总时长才是 24fps。
4. 同一动作的 `A1/A2` 不是「同动作 1 帧/2 帧」，是「弱/强两档变体」。
"""
open(os.path.join(A, "01_GIF解析与动作节奏.md"), "w", encoding="utf-8").write(md1)
print("01 md", len(md1))
