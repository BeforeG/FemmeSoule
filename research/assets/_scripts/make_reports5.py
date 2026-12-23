# -*- coding: utf-8 -*-
"""Generate 06_桌宠动作可用性建议.md"""
import json, os

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
A = os.path.join(ROOT, "research", "assets")
C = json.load(open(os.path.join(A, "action_catalog.json"), encoding="utf-8"))
actions = C["actions"]
mp4s = C["mp4_fam_all"]
by_name = {a["name"]: a for a in actions}
mp4byname = {m["name"]: m for m in mp4s}

def tbl(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") for x in r) + " |")
    return "\n".join(out)

TRIGGER = {
    "standby": "常驻 idle（每 2s 循环，随机换 A01-A15）",
    "standby_variant": "idle 彩蛋（长时间无操作时插入）",
    "drink": "用户点击/久坐提醒/「要不要喝一杯」互动",
    "cheers": "用户举杯/节日/庆祝指令",
    "proposal": "递酒/求婚互动（双击/礼物）",
    "proposal_accepted": "用户确认/点头回应（短反馈）",
    "result": "回合结算/「拍张照」彩蛋",
    "shuffle": "随机 idle 才艺",
    "bow": "见面问候/道谢",
    "puke": "醉酒状态（连续 drink 后）",
    "victory": "胜利反应（完成目标）",
}
VOICE_CN = {
    "standby": "BAR_F_START000 / BAR_F_NEXTBATTLE",
    "standby_variant": "BAR_F_NEXTBATTLE（短句）",
    "drink": "BATTLE_BOTTLE_*",
    "cheers": "BATTLE_CHEERS_*",
    "proposal": "BATTLE_B-CHOICE_*",
    "proposal_accepted": "BATTLE_B-CONFIRM_*",
    "result": "BATTLE_WIN_* / BATTLE_D-HIGH_*",
    "shuffle": "BATTLE_F-TRICK_*",
    "bow": "BAR_F_NEXTBATTLE（或静音）",
    "puke": "（无台词，只用 SE）",
    "victory": "BATTLE_WIN_*",
}
SE_CN = {
    "standby": "—", "standby_variant": "SitDown",
    "drink": "Drinking、PutGlass", "cheers": "Drinking、PutGlass",
    "proposal": "Kiss、SelectGlass", "proposal_accepted": "Kiss、TrickCardVanish",
    "result": "Soul_Gain", "shuffle": "Trick_Card、FemmeTrick_Card",
    "bow": "Footstep_Outside", "puke": "KeyPuke、PaperPuke、PlayerVomit",
    "victory": "RewardKey、LEVEL4_OVERKILL_PUKE_SE",
}

def impl(a):
    g = a["game_asset"]
    if g["mp4"]:
        m = mp4byname.get(g["mp4"].split("/")[-1].replace(".mp4", ""))
        if m is None:
            return "MP4 绿幕抠像（需本地烘焙）"
        if a["needs_surface"] or (m.get("camera_cuts") or 0) > 0:
            return "MP4 抠像 + **cut-in 面板**（构图会跳）"
        return "**MP4 绿幕抠像**（稳定构图，可直接透明播放）"
    if g["flipbook"]:
        return "**本地 PNG 序列**（BACK→FRONT，自带 alpha）"
    return "仅设定集 GIF（白底）→ 建议按节奏用 MP4 版重建"

rows = []
for group in ["standby", "standby_variant", "drink", "cheers", "proposal", "proposal_accepted",
              "result", "shuffle", "bow", "puke", "victory"]:
    for a in [x for x in actions if x["group"] == group]:
        dur = f"{a['duration_ms']}ms"
        lp = "循环" if a["loop"] else "一次性"
        if a["loop"] and a["loop_quality"] != "seamless":
            lp += "（建议 1 帧交叉淡化）"
        rows.append([f"`{a['name']}`", impl(a), TRIGGER[group], f"{dur} / {lp}",
                     VOICE_CN[group], SE_CN[group],
                     "独立面" if a["needs_surface"] else "原地"])

mp4_only_rows = []
for m in mp4s:
    if m["has_gif"]:
        continue
    mp4_only_rows.append([f"`{m['name']}`", f"{m['frames']}f/{m['duration_ms']}ms", m["group"],
                          "是" if m["needs_surface"] else "否",
                          f"{m['bbox_w_mean']}x{m['bbox_h_mean']}" if m["bbox_w_mean"] else "—"])

md6 = f"""# 06 · 桌宠动作可用性建议（落地矩阵）

## 0. 结论先行

1. **推荐技术路线**：idle/Drink/Cheers 用 **MP4 绿幕抠像**（28 个 cuts=0 的稳定构图优先）；Result_A1/B1、Puke_01/02、Win、Cheers_A（flipbook 版）、Trick 用 **本地 PNG 序列**（自带 alpha，零抠像）；GIF 只作为节奏/构图参考，**不要直接当透明素材**。
2. **建议的状态机**：
   `idle`（Standby_A01-15 随机循环 + A_Blink 随机眨眼 + B02 小口喝彩蛋）→ 用户交互触发 `action.drink` / `action.cheers` / `event.propose` → 醉酒累积触发 `state.puke` → 结算触发 `state.result` / `state.victory`；每次一次性动作结束后**回到 idle**（用 0.2-0.4s 交叉淡化）。
3. **MVP（最小可用）建议**：Standby_A01 + A_Blink（MP4 抠像）+ Mouth A1/A2 口型 + Drink_A1（MP4 抠像）+ Cheers_A_TYPEA（用 MP4 24f 版，而非 33f GIF）+ Result_A1（本地 PNG 循环）+ Bow（MP4）+ 语音 BAR_F_START000 + SE Drinking/PutGlass。这套 6 个动作的素材**全部本地已有**。
4. **风险 TOP3**：① GIF 白底不能当透明（会吃白衬衫/眼白）；② 26 个 MP4 有镜头切换，固定窗口里播放会「跳」→ 必须单独面板；③ 2560x1440 素材直接播太吃资源 → 建议预烘焙成 960x540 的透明 WebP/PNG 序列。
5. **授权备注**：素材版权归游戏发行方（Alliance Arts / 作者）所有；此为个人桌宠用途的素材盘点，公开发布前需要确认授权。

## 1. 全动作落地矩阵（56 个 GIF 动作）

| 动作 | 推荐实现 | 触发场景 | 时长/循环 | 语音候选 | SE | 窗口 |
|---|---|---|---|---|---|---|
{chr(10).join('| ' + ' | '.join(str(x) for x in r) + ' |' for r in rows)}

## 2. 只在 MP4 里出现、GIF 未单独展示的 Fam 动作（补充可用）

| MP4 | 帧/时长 | 组 | 需独立面 | 角色 bbox(占画面宽x高) |
|---|---|---|---|---|
{chr(10).join('| ' + ' | '.join(str(x) for x in r) + ' |' for r in mp4_only_rows)}

> 其中 `T_FAM_CHEERS_A_TYPEA`（24f/1.00s，cuts=0）比 GIF 的 33f 版更适合桌宠；`T_FAM_PUKE_A_06`（132f/5.5s）是呕吐特效长片；`T_FAM_RULE_CUTIN` 是规则特写演出。

## 3. 推荐状态与资源映射

```
idle（常驻）
├─ Standby_A01..A15        2.0s 循环 ×16（随机轮换，本地 mp4 抠像）
├─ Standby_A_Blink         2.0s 循环（每 6-10 次 idle 插一次）
├─ Standby_B01/B02         1.0s / 0.5s 变体（B02 = 小口喝彩蛋）
└─ 口型 A1/A2              Mouth PNG + mouth_table 坐标（说话时叠在 idle 脸上）

action.drink   （点击/久坐）
├─ Drink_A1 / Drink_B1     3.3s / 2.6s（MP4，cuts=0，推荐）
├─ Drink_A2 / Drink_B2     3.6s / 2.9s（含特写 → cut-in 面板）
└─ Drink_C1 / C2           3.5s / 4.3s（多镜头醉态 → cut-in）
     → 语音 BATTLE_BOTTLE_*；SE Drinking / PutGlass
     → 连续 3 次 drink 进入 state.puke

action.cheers（举杯/节日）
├─ T_FAM_CHEERS_A_TYPEA    1.0s（MP4，cuts=0，推荐）
├─ Cheers_B                2.0s（GIF 版，或 MP4 31f 版）
└─ Cheers_C1/C2            1.6s/3.4s（多镜头 → cut-in）
     → 语音 BATTLE_CHEERS_*（18 条）

event.propose（递酒/礼物）  Proposal_A/B/C（0.58s，MP4）→ ProposalAccepted_A/B/C（0.33s 点头）
     → 语音 BATTLE_B-CHOICE / B-CONFIRM；SE Kiss

state.result（结算/拍照）   Result_A1/B1（本地 PNG 循环 0.83s）+ Result_A2/B2/C（MP4）
     → 语音 BATTLE_WIN_*；SE Soul_Gain

state.puke（醉酒）          Puke_01/02（本地 PNG 序列）→ Puke_03/04/05（MP4，cut-in）
     → 无台词；SE KeyPuke / PaperPuke / PlayerVomit / LEVEL4_OVERKILL_PUKE_SE

action.bow（问候/道谢）     Bow（1.43s，MP4 cuts=0-ish）
state.victory（胜利）       Victory_B（0.5s，MP4）+ Win 32f（本地 PNG）
action.trick               Shuffle_A/B、Trick 9 变体（本地 PNG）
```

## 4. 处理建议（工程侧）

### 4.1 素材预处理
1. **抠像**：`ffmpeg -i in.mp4 -vf "chromakey=0x00FF00:0.12:0.04,format=rgba" ...`，实测半透明像素 0.05-0.17%，发丝边缘干净（`preview/chromakey_test.png`）。
2. **裁切**：按角色 bbox 裁掉大片绿边（MP4 里角色只占画面 51% 宽、92% 高），再缩放到 480-720px 高；`data/mp4_framing.json` 有每个 clip 的 bbox。
3. **烘焙**：54 个 clip 共约 3300 帧，建议离线烘焙成 **APNG/WebP 动画**（带 alpha）或 PNG 序列，避免运行时解码 h264+chromakey。
4. **循环**：优先使用首末帧相同/接近的动作（Standby A01-15、Result_A1/B1、Shuffle、Puke_05），其余一次性动作播完接交叉淡化。

### 4.2 口型
- 坐标换算：3840x2160 画布 → 素材分辨率（1920 /2、1280 /3、2560 /1.5）。
- 用 `FrameOffsetY[frame]` 做 Y 修正（每帧不同），X 用 `TexturePosition.X`。
- A1（小张）↔ A2（大张）按语音包络切换；`STANDBY_A_TYPEA_03` 有 48 帧逐帧变体可做精细口型。
- 只有 10 个 Standby A + Cheers_Still 有口型；**Drink/Cheers 时不建议说话**（没有对应口型素材）。

### 4.3 节奏
- 全部动作的有效帧率都是 24fps（GIF 与 MP4 一致），桌宠用 24fps 定时器即可。
- Standby 的「呼吸」是 6 个姿态 × 8 帧，±3px（3840 画布）= 720p 下 ±1px，做桌宠时建议整体轻微上下浮动（±2px）增强生命感。

## 5. 剩余缺口（下一阶段可补）

| 缺口 | 影响 | 解决 |
|---|---|---|
| 26 个 MP4 有镜头切换 | 不能原地循环 | 做 cut-in 面板；或只截取稳定段 |
| GHOST/FIRE/TRICKEFFECT/COINFLIP/GLASS 精灵缺失 | 无特效层 | repak 补导对应 Texture |
| 无呕吐/洗牌口型与台词 | 只能配 SE | 保持静音或用通用 SE |
| 没有「桌面待机专用」的 100% 全帧 idle | 现在 idle 是 6 keypose，动作幅度 3-4px | 若想更「活」，可用 MP4 48 帧全帧播放（内容仍是 6 pose） |
| Event/SpecialArt 是 CG/过场 | 不能当桌宠动作 | 只做彩蛋播片 |

## 6. 一句话给上层

**FemmeSoule 的桌宠素材是够的**：idle/drink/cheers/bow/result/puke/win 全部有 24fps 官方动画（MP4 或本地 PNG），口型和语音也能对上；关键决策只有两个——**要不要绿幕抠像（要，就得到全动作；不要，就只剩 24 个 flipbook 动作 + 静态立绘）**，以及**含镜头切换的动作是否接受 cut-in 面板**。
"""
open(os.path.join(A, "06_桌宠动作可用性建议.md"), "w", encoding="utf-8").write(md6)
print("06 md", len(md6))
