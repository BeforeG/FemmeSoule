# -*- coding: utf-8 -*-
"""Generate 02_游戏内资产对齐.md and 03_精灵素材可用性.md"""
import json, os, collections

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
A = os.path.join(ROOT, "research", "assets")
C = json.load(open(os.path.join(A, "action_catalog.json"), encoding="utf-8"))
match = json.load(open(os.path.join(A, "data", "gif_mp4_match.json"), encoding="utf-8"))
probe = json.load(open(os.path.join(A, "data", "mp4_probe.json"), encoding="utf-8"))
cov = json.load(open(os.path.join(A, "data", "sprite_coverage.json"), encoding="utf-8"))
flipbooks = json.load(open(os.path.join(ROOT, "export", "FemmeSoule", "asset_map", "flipbooks.json"), encoding="utf-8"))
actions = C["actions"]
by_name = {a["name"]: a for a in actions}
mp4s = C["mp4_fam_all"]
fbs = C["flipbooks"]
da = C["da_fam_anim"]
mouth = C["mouth_table"]

def tbl(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") for x in r) + " |")
    return "\n".join(out)

GROUP_CN = {"standby": "待机", "standby_variant": "待机变体", "drink": "喝酒", "cheers": "干杯",
            "proposal": "求婚/劝酒", "proposal_accepted": "接受", "result": "结算", "shuffle": "洗牌",
            "bow": "鞠躬", "puke": "呕吐", "victory": "胜利", "cutin": "CutIn 特写", "idle": "待机", "other": "其他"}

# ---------------- 02 ----------------
gif_mp4_rows = []
for a in actions:
    g = a["game_asset"]
    top = (match.get(a["gif_file"], {}).get("top_matches") or [{}])
    alt = ""
    if not g["mp4"] and top and top[0].get("mp4") and (top[0].get("mad") or 99) < 20:
        alt = f"{top[0]['mp4'].split('/')[-1]}（帧数 {top[0]['mp4_frames']}，MAD {top[0]['mad']}，不同步）"
    gif_mp4_rows.append([a["name"], a["frames"], a["duration_ms"],
                         g["mp4"] or "—", g["flipbook"] or "—",
                         g["match_confidence"], g["mp4_mad_std"] if g["mp4_mad_std"] is not None else "—", alt])

mp4_rows = []
for m in mp4s:
    mp4_rows.append([f"`{m['name']}`", m["frames"], m["duration_s"] if "duration_s" in m else round(m["duration_ms"] / 1000, 2),
                     f"{m['resolution']}", m["content_keys"], m["mean_motion"],
                     m["camera_cuts"], m["bbox_w_mean"], "是" if m["needs_surface"] else "否",
                     "是" if m["has_gif"] else "否", GROUP_CN.get(m["group"], m["group"])])

fb_rows = []
for f in fbs:
    fb_rows.append([f"`{f['name']}`", f["total_frames"], f["fps"], f["duration_ms"], f["unique_sprites"],
                    f["local_png_present"], f["local_missing"],
                    f["local_coverage"], "FemmeSoule" if f["is_femme_soule"] else "其他角色/特效"])

da_rows = []
for d in da:
    mp4name = d["mp4_file"] or "（无 mediaSource）"
    da_rows.append([f"`{d['da_asset']}`", d["category"], mp4name, d["suggested_scene"]])

# event / player / logo
ev_rows = []
EV_DESC = {
    "T_EVENT_010_090": ("FemmeSoule 立绘 Cut-in 字卡（1320x600，非绿幕，带日文字幕底）", "桌宠禁用/或做「名片」贴纸"),
    "T_EVENT_030_030": ("绿幕特效：黑手/爪抓向镜头（56 帧，2.33s）", "惊吓/惩罚特效，可叠加在桌宠上层"),
    "T_PRERENDER_CORRIDO": ("3D 过场：夜路走廊（渲染 CG）", "过场 CG，非桌宠素材"),
    "T_PRERENDER_DOOR_OPEN": ("3D 过场：酒吧门开", "过场 CG"),
    "T_PRERENDER_PAINFUL": ("3D 过场：痛苦回忆蒙太奇（301 帧 10s）", "过场 CG"),
    "T_PRERENDER_PUKEY": ("FemmeSoule 暗调特写过场（70 帧）", "过场 CG，可做「黑化」彩蛋"),
    "T_PRERENDER_PUKEY_CORRIDO": ("FemmeSoule 走廊剪影过场（70 帧）", "过场 CG"),
    "T_PRERENDER_TITLE": ("标题场景（酒吧门/灯）", "过场 CG"),
    "T_PRERENDER_TOILET_STAIRS": ("3D 过场：厕所楼梯", "过场 CG"),
    "T_PRERENDER_TOILET_STAIRS_DEATH": ("3D 过场：楼梯死亡（270 帧 9s）", "过场 CG"),
    "T_SPECIALART_000": ("黑白哥特 CG：哭泣少女（144 帧 6s，微动）", "CG 演出；桌宠可当「回忆卡」"),
    "T_SPECIALART_010": ("黑白哥特 CG 变体（241 帧 10s）", "CG 演出"),
    "T_SPECIALART_020": ("黑白哥特 CG 变体（241 帧 10s）", "CG 演出"),
    "T_SPECIALART_030": ("彩色剧情 CG：FemmeSoule + 另一角色（144 帧 6s）", "CG 演出"),
}
for rel, info in probe.items():
    if not rel.startswith("Event/"):
        continue
    base = os.path.basename(rel)[:-4]
    desc, use = EV_DESC.get(base, ("—", "—"))
    ev_rows.append([f"`{base}`", f"{info['w']}x{info['h']}", f"{info['frames']}f", f"{info['duration_s']:.2f}s",
                    f"{info['fps']:g}fps", desc, use])

pl_rows = []
PL_DESC = {
    "T_PLAYER_BELL_A": "第一人称手：铃铛魔术",
    "T_PLAYER_BLOODVOMIT_A": "第一人称手：咳血/黑手",
    "T_PLAYER_COINTOSS_A_01": "第一人称手：抛硬币",
    "T_PLAYER_DOPING_A": "第一人称手：下药",
    "T_PLAYER_HAMMER_A": "第一人称手：锤子",
    "T_PLAYER_ICEPICK_A": "第一人称手：冰锥",
    "T_PLAYER_LIGHTER_A": "第一人称手：打火机",
    "T_PLAYER_PRAY_A": "第一人称手：祈祷",
    "T_PLAYER_PRAY_SOUL_A": "第一人称手：祈祷（灵魂版）",
    "T_PLAYER_PUKEYKISS_A": "第一人称：亲吻（12.25s，最长互动）",
    "T_PLAYER_RESETSHOT_A": "第一人称手：重置射击",
    "T_PLAYER_TWOHAND_A": "第一人称手：双手",
    "T_PRERENDER_CRIME": "3D 过场：犯罪", 
    "T_PRERENDER_PUNISHMENT": "3D 过场：惩罚",
}
for rel, info in probe.items():
    if not (rel.startswith("Player/")):
        continue
    base = os.path.basename(rel)[:-4]
    pl_rows.append([f"`{base}`", f"{info['w']}x{info['h']}", f"{info['frames']}f", f"{info['duration_s']:.2f}s",
                    PL_DESC.get(base, "—"), "Darling/玩家第一人称，非 FemmeSoule 素材"])

md2 = f"""# 02 · 游戏内资产对齐：MP4 / PaperFlipbook / GIF / DA_FamAnim

## 0. 结论先行

1. **游戏内 idle / drink / cheers / result 等「正式动画资产」是 MP4 视频**，不是 PaperFlipbook：`DA_FamAnim_*` 72 个中 **{len([d for d in da if d['has_video']])} 个有 `mediaSource`**，全部指向 `/Game/Bacchus/Movie/Fam/T_FAM_*.mp4`；其余 10 个（Event ×3、Idle_C_02、Puke_00/01、Result_A_01/B_01/C_01、Win_00）无 mediaSource，走事件脚本或 PaperFlipbook。
2. **PaperFlipbook 是并行第二套**：54 个 flipbook 中 **24 个 FAM（FemmeSoule）**、30 个非 FAM（GHOST/FIRE/TRICKEFFECT/COINFLIP/GLASS）。FAM flipbook 帧 PNG 本地 100% 齐全；非 FAM 的帧本地 **0 张**（未导出，311 个引用全缺）。
3. **GIF 与 MP4 是同一动画的两个渲染版本**：{len([a for a in actions if a['game_asset']['mp4']])} 个 GIF 与游戏 MP4 逐帧一致（掩码 MAD 一致性 std ≤0.4）；{len([a for a in actions if a['game_asset']['flipbook']])} 个 GIF 只对应 flipbook；{len([a for a in actions if a['game_asset']['only_promo']])} 个 GIF 找不到逐帧对应的游戏资产（同名资产存在但剪辑/帧数不同，见 §3）。
4. **54 个 Fam MP4 里 {len([m for m in mp4s if (m['camera_cuts'] or 0)>0])} 个有镜头切换/构图跳变、{len([m for m in mp4s if not (m['camera_cuts'] or 0)>0])} 个构图稳定**（cuts=0）。稳定构图的 28 个（如全部 Standby、Drink A1、Puke A5、Shuffle、Suggest、Win）适合直接做桌宠原地动作；其余适合做 cut-in 演出窗。
5. **Event 目录 14 个 = 10 过场 + 4 SPECIALART**；其中只有 `T_EVENT_030_030`（绿幕黑手）和 `T_EVENT_010_090`（1320x600 字卡）勉强能进桌宠，其余是 CG/过场，不属于桌宠素材。**Player 目录 = Darling（玩家第一人称手部）**，不是 FemmeSoule。

## 1. 对齐方法与置信度判定（可复现）

- 帧数/时长匹配：GIF 总帧数 == MP4 帧数 且 总时长差 < 120ms 时进入候选；
- 逐帧像素对齐：MP4 用绿色距离抠出角色掩码，只在该掩码内比较 GIF 与 MP4 的 RGB（GIF 白底/MP4 绿底，背景不进比较）；
- 置信度：`mad_std`（逐帧 MAD 的标准差）≤0.3 = high（同一动画），0.3-0.5 = medium，>0.5 = 不同步/不同剪辑；
- 数据在 `data/gif_mp4_match.json`（GIF→MP4 top4 候选 + MAD）。
- 附加验证：用本地 PNG 拼 flipbook BACK+FRONT 层、压平到白底后与 GIF 帧比较，MAD 1.5-2.4、IoU 0.86-0.999（见 `preview/flipbook_vs_gif_composite.png`）→ 证明「GIF = 官方设定集渲染版，flipbook 帧 = 同一动作带 alpha 的源图」。

## 2. GIF → 游戏资产对齐总表（56 行）

| GIF | 帧数 | 时长ms | 对应 MP4 | 对应 Flipbook | 置信度 | mad_std | 备注（同名但不同步的候选） |
|---|---|---|---|---|---|---|---|
{tbl([], gif_mp4_rows) if False else chr(10).join('| ' + ' | '.join(str(x) for x in r) + ' |' for r in gif_mp4_rows)}

## 3. 「只有设定集 GIF 有」的 9 个动作（同名游戏资产存在但不同步）

| GIF | GIF 帧数/时长 | 同名游戏资产 | 差异判读 |
|---|---|---|---|
| `Cheers_A` | 33f/1370ms | `T_FAM_CHEERS_A_TYPEA.mp4` 24f/1.00s | 设定集版更长（多 9 帧），MAD 8.9 但逐帧 std 6.2 → 不是同一剪辑 |
| `Cheers_B` | 48f/2000ms | `T_FAM_CHEERS_A_TYPEB.mp4` 31f/1.29s | 帧数差 17，动作更长 |
| `Cheers_C1` | 39f/1620ms | `T_FAM_CHEERS_A_TYPEC_01.mp4` 31f/1.29s | 帧数差 8 |
| `Drink_A_Base` | 30f/1250ms | 无同帧数/时长 mp4 | 推断为 A 系「端杯循环基底」，设定集独有剪辑 |
| `Shuffle_A` | 18f/750ms | `T_FAM_SHUFFLE_A_TYPEB.mp4` 23f/0.96s（对应 Shuffle_B） | A 版无游戏内 MP4 |
| `Standby_C03` | 6f/250ms | `T_FAM_STANDBY_A_TYPEC_03.mp4` 6f/0.25s | **帧数时长一致但画面 MAD 75**：同名不同内容（疑似旧版/不同镜头） |
| `Standby_C05` | 24f/1000ms | `T_FAM_STANDBY_A_TYPEC_05.mp4` 24f/1.00s | 同上（MAD 95） |
| `Standby_C06` | 19f/790ms | `T_FAM_STANDBY_A_TYPEC_06.mp4` 19f/0.79s | 同上（MAD 94） |
| `Standby_C07` | 24f/1000ms | `T_FAM_STANDBY_A_TYPEC_07.mp4` 24f/1.00s | MAD std 1.28，疑似轻微版本差 |

> 另外 **6 个 GIF 只对应 PaperFlipbook**（游戏内没有同名 MP4）：`Puke_01`(33f)、`Puke_02`(37f)、`Result_A1`(20f)、`Result_B1`(20f)、`Result_C1`(4f)、`Standby_C02`(6f)。→ **这 6 个是「只有 flipbook 版本」的动作，但本地 PNG 齐全**，等价于「桌宠直接可用」。

## 4. 54 个 Fam MP4 全量表

| MP4 | 帧数 | 秒 | 分辨率 | 内容关键帧 | 平均运动MAD | 镜头切换数 | 角色宽占比 | 需独立面 | 有对应GIF | 动作组 |
|---|---|---|---|---|---|---|---|---|---|---|
{chr(10).join('| ' + ' | '.join(str(x) for x in r) + ' |' for r in mp4_rows)}

> 「内容关键帧」= 帧间 MAD>0.35 的分段数（MP4 虽然是 24fps，但实际是纸片动画的关键姿态被拍成视频）；「镜头切换数」= 角色 bbox 中心/大小突变次数。
> 绿幕 MP4 全部 2560x1440 / H.264 yuv420p / 24fps / 无音轨；码率 2.3-12.5 Mbps（均值 6.7），54 个共约 71 MB。

## 5. 54 个 PaperFlipbook 全量表

| Flipbook | 总帧数 | fps | 时长ms | 去重精灵数 | 本地PNG已有 | 缺失 | 本地覆盖 | 归属 |
|---|---|---|---|---|---|---|---|---|
{chr(10).join('| ' + ' | '.join(str(x) for x in r) + ' |' for r in fb_rows)}

覆盖结论：
- **24 个 FAM flipbook 本地覆盖 100%**（160 张 PNG 中 157 张被引用，另 3 张：`T_FAM_STANDUP` 不是 flipbook 帧，而是 2 张 2220x4312 立绘 + 1 张 PUKE_A_02 2K 变体）；
- 30 个非 FAM（GHOST 13、FIRE 3、TRICKEFFECT 6、COINFLIP 5、GLASS 4）**本地 0 张**，共缺 311 个精灵引用 → 这些是别的角色/特效素材，**本阶段未导出，若桌宠需要特效需补导**。

## 6. 72 个 DA_FamAnim_* 归类表

| DA 资产 | 类别 | mediaSource → MP4 | 对应动作 / 桌宠场景 |
|---|---|---|---|
{chr(10).join('| ' + ' | '.join(str(x) for x in r) + ' |' for r in da_rows)}

分类统计：
"""
cat = collections.Counter(d["category"] for d in da)
md2 += tbl(["类别", "数量", "有无视频", "说明"], [
    [k, v,
     f"{len([d for d in da if d['category']==k and d['has_video']])} 有 / {len([d for d in da if d['category']==k and not d['has_video']])} 无",
     CAT_NOTE.get(k, "")] for k, v in cat.most_common()]) if False else ""
CAT = {
    "Idle A/B/C + Standby": "待机主循环，桌宠核心（Idle_C_02 无 mediaSource，用另一资产/脚本）",
    "Drink Weak/Strong/Final/Key": "喝酒（弱/强/收尾/关键帧），桌宠主动作，建议按酒精度分档",
    "Cheer A/B/C": "干杯，节日/互动触发",
    "Puke": "呕吐（Puke_00/01 无 mediaSource，00 为事件占位）",
    "Result A/B/C/Final": "结算姿势（A/B/C 三种；A_01/B_01/C_01 只存在 flipbook）",
    "Shuffle": "洗牌小动作",
    "Suggest / SuggestYes": "递酒/劝酒与确认点头（GIF 里叫 Proposal/ProposalAccepted）",
    "Bow": "鞠躬",
    "Win": "胜利（Win_00 无 mediaSource，Win_01 用 T_FAM_WIN_A_TYPEB）",
    "Event（无 mediaSource，走事件脚本）": "Event_010 三件套是剧情 cut-in，非桌宠动作",
}
md2 += tbl(["类别", "数量", "视频/无", "桌宠用途"], [
    [k, v,
     f"{len([d for d in da if d['category']==k and d['has_video']])}有/{len([d for d in da if d['category']==k and not d['has_video']])}无",
     CAT.get(k, "—")] for k, v in cat.most_common()])

md2 += f"""
> 完整 72 行逐条见 `action_catalog.json → da_fam_anim`。

## 7. Event / SPECIALART / Player / Logo 内容辨认（附 contactsheet：`contactsheets/mp4_event.png`、`mp4_player_logo.png`）

### 7.1 Event 目录（10 个过场 + 4 个 SPECIALART）

| 文件 | 分辨率 | 帧数 | 时长 | fps | 内容判读 | 桌宠可用性 |
|---|---|---|---|---|---|---|
{chr(10).join('| ' + ' | '.join(str(x) for x in r) + ' |' for r in ev_rows)}

### 7.2 Player 目录（= Darling / 玩家第一人称，14 个）

| 文件 | 分辨率 | 帧数 | 时长 | 内容判读 | 归属 |
|---|---|---|---|---|---|
{chr(10).join('| ' + ' | '.join(str(x) for x in r) + ' |' for r in pl_rows)}

### 7.3 Logo（3 个）

`T_PRERENDER_OP_EN/JP/SC.mp4`：40.54s / 1920x1080 / 24fps 片头 OP（Alliance Arts 发行 logo + 主视觉），与桌宠无关。

## 8. 关键结论（给桌宠工程用）

1. **要复刻 FemmeSoule 的 idle/drink/cheers**，游戏内唯一正式的「完整动作」就是这 54 个 MP4——所以要么播放绿幕 MP4（抠像），要么用 GIF 当节奏参考去重建。
2. **想直接拿带 alpha 的序列帧**，只有 24 个 FAM flipbook 覆盖的动作能用（列表见 03 报告），idle/drink/cheers 主体不在其中。
3. **GIF 与 MP4 不能混用同一条时间线**：GIF 是设定集剪辑（白底、可能更长），MP4 是游戏版；动作长度以 MP4 为准，GIF 只作节奏/构图参考。
4. 如果要「原地桌宠」：优先 28 个 cuts=0 的 MP4（Standby ×17、Drink_A1、Puke_A5、Shuffle、Suggest×3、Win、Cheers_A_STILL、C02/C03 等），其余 26 个做「演出 cut-in」。
"""
open(os.path.join(A, "02_游戏内资产对齐.md"), "w", encoding="utf-8").write(md2)
print("02 md", len(md2))
