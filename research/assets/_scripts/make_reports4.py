# -*- coding: utf-8 -*-
"""Generate 04_关键帧采样.md, 05_音频映射.md, 06_桌宠动作可用性建议.md"""
import json, os, glob, collections
from PIL import Image

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
A = os.path.join(ROOT, "research", "assets")
C = json.load(open(os.path.join(A, "action_catalog.json"), encoding="utf-8"))
actions = C["actions"]
by_name = {a["name"]: a for a in actions}
mp4s = C["mp4_fam_all"]
probe = json.load(open(os.path.join(A, "data", "mp4_probe.json"), encoding="utf-8"))
voices = C["voices"]
sfx = C["sfx"]
bgm = C["bgm"]
import csv
vrows = list(csv.DictReader(open(os.path.join(ROOT, "export", "FemmeSoule", "asset_map", "voices.csv"), encoding="utf-8")))
a2v = list(csv.DictReader(open(os.path.join(ROOT, "export", "FemmeSoule", "asset_map", "action_to_voice.csv"), encoding="utf-8")))

def tbl(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") for x in r) + " |")
    return "\n".join(out)

# ---------------- 04 ----------------
cs = []
DESCS = {
    "gif_standby_1.png": "待机 Standby_A01-A12：0/25/50/75/100% 采样。每行左侧标注帧数/时长/关键姿态数/首末MAD/停留序列。可见 15 个 A 组几乎同姿势（微摆+呼吸），肉眼可辨识的差异只在刘海/袖口。",
    "gif_standby_2.png": "待机 Standby_A13/A14/A15 + A_Blink + B01/B02 + C01/C02/C03/C05/C06/C07。A_Blink 最后 17% 为眨眼；B02 是举杯小口喝；C01/C02/C03 是 6 帧 250ms 极短微循环；C05/C06 是手部特写（转硬币/抛接）；C07 是粉色道具（鱼形）翻转。",
    "gif_drink_cheers.png": "喝酒 7 个 + 干杯 4 个。可见 A1/A_Base 中景全身；A2/B2 中间段切脸部特写；C1/C2 多镜头（手/杯特写→低头醉态→C2 结尾比 V）；Cheers_A 举杯定格，Cheers_B 仰头喝，Cheers_C1 空镜+瓶前景，Cheers_C2 三段镜头。",
    "gif_story_1.png": "求婚 Proposal_A/B/C（14f 580ms 举起信物）、ProposalAccepted_A/B/C（8f 330ms 点头）、结算 Result_A1/A2/B1/B2/C/C1。Result_A1/B1 是首末帧完全相同的循环坐姿；A2/B2 是站立小动作；C 是倚靠醉态；C1 是 4 帧特写。",
    "gif_story_2.png": "洗牌 Shuffle_A/B（低头看牌→洗牌→收牌，首末MAD≈3.8 可循环）、Bow（低头弯腰）、Puke_01~05（捂嘴/干呕/吐/白场淡出）、Victory_B（举拳比V）。可见 Puke_03 结尾淡出到白场、Puke_04 长演出。",
    "gif_detail_drink.png": "喝酒 7 个逐帧 10 帧细图（帧号+百分比标注），用来定位「杯到嘴边/喝下/放下」的具体帧。A1：f9-f17 举杯、f26-f43 喝、f52-f61 放下。",
    "gif_detail_cheers.png": "干杯 4 个逐帧 10 帧细图。Cheers_A 在 f14 之后基本定格；Cheers_B 大幅仰头；Cheers_C1 前 20% 是空镜/瓶前景；Cheers_C2 在 f27-f63 切瓶特写与脸特写。",
    "gif_detail_standbyBC.png": "待机 B/C 变体逐帧 10 帧细图。用于确认 B02 的 sip 循环、C05/C06/C07 的局部特写内容。",
    "mp4_fam_1.png": "54 个 Fam MP4 第 1 页（17 个 Standby A + MABATAKI + CLOSE）：绿幕 2560x1440，0/25/50/75/100% 采样，左侧标注帧数/时长/内容关键帧/平均运动量。",
    "mp4_fam_2.png": "第 2 页：Standby B/C 变体 + Drink 全系 + 部分 Cheers。可见 Drink 的镜头切换（A2/B2 特写、C1/C2 多镜头）。",
    "mp4_fam_3.png": "第 3 页：Cheers 余下 + Suggest/Yes/Bow/Shuffle/Result A/B/C/Win/Puke 前段。",
    "mp4_fam_4.png": "第 4 页：Puke 后段 + RULE_CUTIN（特写）。",
    "mp4_event.png": "Event 14 个：T_EVENT_010_090（FemmeSoule 立绘字卡，1320x600 非绿幕）、T_EVENT_030_030（绿幕黑手特效）、8 个 T_PRERENDER_*（3D 过场）、4 个 T_SPECIALART_*（黑白哥特 CG 微动 / 彩色剧情 CG）。",
    "mp4_player_logo.png": "Player 14 个（= Darling 第一人称手部魔术/互动，2560x1440 绿幕带边框）+ Logo 3 个 OP 片头（1920x1080，40.54s）。",
}
for p in sorted(glob.glob(os.path.join(A, "contactsheets", "*.png"))):
    with Image.open(p) as im:
        size = im.size
    cs.append([f"`{os.path.basename(p)}`", f"{size[0]}x{size[1]}", f"{os.path.getsize(p)/1024:.0f} KB", DESCS.get(os.path.basename(p), "")])
pv = []
PV_DESC = {
    "sprites_overview.png": "11 组本地精灵总览，每行前 6 帧贴棋盘格，标注目录/张数/分辨率。",
    "sprite_slicing_example.png": "说明「每帧一张整画布 PNG + BACK/FRONT 两层」的切片结构（含 1920x1080 原始尺寸）。",
    "mouth_overlay_demo.png": "口型叠加验证：mp4 绿幕抠像身体(1920x1080) + A1/A2 口型 PNG（坐标 /2），三格对比「无嘴/A1 小张/A2 大张」，对齐正确。",
    "mouth_atlas.png": "24 张口型 PNG 总览（棋盘格背景 + 文件名）。",
    "chromakey_test.png": "绿幕抠像验证：3 个 clip（standby/drink C2/puke 06）抠像后叠棋盘格 + 发丝边缘放大到洋红底 + 绿溢残差图。",
    "flipbook_vs_gif_composite.png": "本地 PNG(BACK+FRONT) 合成 vs 官方 GIF 帧：Puke_01/02、Result_A1、Standby_C02 各 4 帧，MAD 1.5-2.4、IoU 0.86-1.00。",
}
for p in sorted(glob.glob(os.path.join(A, "preview", "*.png"))):
    with Image.open(p) as im:
        size = im.size
    pv.append([f"`{os.path.basename(p)}`", f"{size[0]}x{size[1]}", PV_DESC.get(os.path.basename(p), "")])

md4 = f"""# 04 · 关键帧采样与 contactsheet 说明

## 0. 结论先行

- GIF 组图 **5 张**（standby 2 张、喝酒/干杯 1 张、剧情 2 张），按 0/25/50/75/100% 采样、**每格标注文件名/帧号/百分比/时间/关键姿态数/停留序列**；
- MP4 组图 **6 张**（Fam 4 页 + Event 1 + Player/Logo 1），Fam 按 0/25/50/75/100% 采样、Event/Player 按 0/50/100%；
- 细节图 **3 张**（喝酒/干杯/待机 B/C 各 10 帧逐帧），用来定位具体关键节点；
- 验证图 **6 张** 在 `preview/`：精灵总览、切片示例、口型叠加、口型图集、绿幕抠像、flipbook↔GIF 合成；
- 所有拼图都**带帧号与时间标注**，可以直接对照 `action_catalog.json` 的 `key_moments`。

## 1. 采样规范

| 类型 | 采样位置 | 说明 |
|---|---|---|
| GIF（56 FemmeSoule + 17 Darling） | 帧索引 `round((n-1)*[0,0.25,0.5,0.75,1.0])` | 每格左上角写 `帧号+百分比+该帧时间(ms)`；行首写帧数/总时长/关键姿态数/首末MAD/停留序列 |
| Fam MP4（54 个） | 同 GIF 的 5 帧 | 绿幕原图缩到 1280x720 拼接；行首写帧数/时长/分辨率/内容关键帧数/平均运动量 |
| Event / Player / Logo | 0/50/100% 3 帧 | 只需辨认内容，不做节奏分析 |
| 细节图 | 均匀 10 帧 | 用于逐帧判读（喝酒/干杯/待机 B/C） |

## 2. GIF contactsheet（`contactsheets/`）

{tbl(["文件", "尺寸", "大小", "内容判读"], cs[:5])}

## 3. MP4 contactsheet（`contactsheets/`）

{tbl(["文件", "尺寸", "大小", "内容判读"], cs[5:])}

## 4. 验证图（`preview/`）

{tbl(["文件", "尺寸", "内容"], pv)}

## 5. 从关键帧图能直接读出的结论

1. **待机 A 组 15 个用肉眼几乎分不出**（5 个采样点里差异 <3% 画面），说明做桌宠时轮换 15 个不会产生「换脸」违和，但也没必要全用——取 4-6 个 + 眨眼即可。
2. **喝酒的 A2/B2 在中段切脸部特写**：如果桌宠窗口固定，会看到画面突然「放大」，必须要么按镜头段落分别播放，要么只取中景段落。
3. **Cheers_C1 开头是「空镜/瓶前景」**（前 20% 画面里没有人），直接播会像「黑屏」，桌宠里应裁掉或从 22% 开始。
4. **Puke_03 最后是白场淡出**（f22-23 角色消失、画面纯白），循环播放会闪白。
5. **Result_A1/B1 首末帧完全相同**，是最安全的循环素材；`Result_C1` 4 帧也能无缝循环。
6. **绿幕 MP4 的构图会跳**（Drink_C2 有 11 次 bbox 突变），所以 `needs_surface=1` 的动作不能用「固定窗口循环」的方式做。
"""
open(os.path.join(A, "04_关键帧采样.md"), "w", encoding="utf-8").write(md4)
print("04 md", len(md4))

# ---------------- 05 ----------------
vcat = collections.Counter(r["category"] for r in vrows)
vtag = collections.Counter(r["char_tag"] or "（无标记）" for r in vrows)
F_lines = [r for r in vrows if r["char_tag"] == "F"]
B_lines = [r for r in vrows if r["char_tag"] == "B"]
D_lines = [r for r in vrows if r["char_tag"] == "D"]
pref_rows = []
for v in voices:
    if v["count"] < 6:
        continue
    pref_rows.append([f"`{v['prefix']}*`", v["count"], "、".join(f"{k}:{n}" for k, n in v["char_tags"].items()), v["avg_duration_s"]])
REC = [
    ["待机闲聊 / idle 说话", "`BAR_F_START000_*`（11 条）、`BAR_F_START010_*`（7 条）、`BAR_F_NEXTBATTLE_*`（15 条）", "33 条", "**high**", "名字带 `BAR_F_` 且 char_tag=F，是酒吧场景里 FemmeSoule 的整句台词；时长 2.5-12s，适合 idle 时随机播一句"],
    ["喝酒 Drink", "`BATTLE_BOTTLE_PHASE000/020/030_*`", "46 条", "medium", "语义=瓶子/喝酒事件，但无 F 标记（可能是通用战斗语音）；时长 2.0-3.5s，与 Drink 动作 2.6-4.3s 匹配"],
    ["干杯 Cheers", "`BATTLE_CHEERS_*`", "18 条", "**high**", "同名事件，1.5-2.5s，和 Cheers 2-3.4s 匹配"],
    ["胜利 / Victory", "`BATTLE_WIN_PHASE000/010_*`", "10 条", "**high**", "同名事件；其中 `BATTLE_WIN_PHASE010_010/030` 在 CS_Battle_Win 脚本里被真实引用（Voice ref）"],
    ["魔术 / 洗牌", "`BATTLE_F-TRICK_*`（47 条，F 标记）+ `BATTLE_TRICK_*`（45 条）", "92 条", "**high**（F-TRICK）", "F-TRICK 是 FemmeSoule 自己的技巧名（ARMAGEDDON/ASTARQUIL 等），2.8s 均值；Shuffle/Trick 阶段可直接用"],
    ["结算 Result", "`BATTLE_D-HIGH_*`（11）+ `BATTLE_D-LOW_*`（8）+ `BATTLE_DRAW_*`（5）", "24 条", "low", "D 标记推测为另一角色（裁判/Darling）；Result 结算音可搭配 SE `Soul_Gain`"],
    ["求婚/劝酒 Proposal", "`BATTLE_B-CHOICE_*`（6）", "6 条", "low", "B 标记是第三个角色；语义是「选择」，与 Suggest 对应但不是 FemmeSoule 台词"],
    ["接受 ProposalAccepted", "`BATTLE_B-CONFIRM_*`（14）/ `BATTLE_B-CANCEL_*`（14）", "28 条", "low", "同上，B 角色；Confirm 1.37s/ Cancel 1.68s 都很短，适合点头反馈"],
    ["呕吐 Puke", "**无台词语音**", "0", "none", "语音库里只有 `BATTLE_TRICK_PUKEYKISS_*`（亲吻梗）；呕吐只能用 SE：`KeyPuke`/`PaperPuke`/`PlayerVomit`/`LEVEL4_OVERKILL_PUKE_SE`"],
    ["口型 Mouth", "任意语音驱动", "709", "n/a", "口型不绑定具体语音；按语音时长/包络选 A1（小张）/A2（大张），或直接播 clip 的帧序列"],
    ["鞠躬 Bow", "`BAR_F_NEXTBATTLE_*` 或环境音", "—", "low", "没有专门的「鞠躬台词」；用短句/无台词 + 脚步声更自然"],
    ["过场/剧情", "`EVE_*`（178 条，5-10s）、`PAST_*`（26）、`END_*`（11）、`EPILOGUE_*`（5）", "220 条", "high（剧情用）", "长台词，适合「桌宠讲剧情/回忆」彩蛋，不适合频繁触发"],
]
a2v_rows = [[r["action"], r["voice_candidates"], r["confidence"], r["rule"], r["note"]] for r in a2v]
se_rows = []
SE_USE = {
    "Drinking": "喝/咽的音效；Drink 动作 f26-43、Cheers 仰头段的音效首选（脚本里被引用 5 次）",
    "PutGlass": "放下杯子；Drink 收尾（f52-61）、Cheers 结尾（脚本引用 3 次）",
    "SelectGlass": "选杯子；桌宠「给你选一杯」互动",
    "JustLocked": "上锁声；开场/门互动",
    "Cointoss": "抛硬币；Shuffle/Trick 前奏（Darling 也用它）",
    "Trick_Bell": "铃铛魔术；Darling_Trick_Bell 对应音",
    "Trick_Card": "纸牌魔术；Shuffle/Trick 卡牌",
    "TrickCardVanish": "纸牌消失；洗牌收尾",
    "FemmeTrick_Card": "FemmeSoule 纸牌技巧专属（Battle/FamRule CutIn 脚本引用）",
    "FemmeTrick_Bottle": "FemmeSoule 瓶子技巧专属",
    "FemmeTrick_Rule": "FemmeSoule 规则技巧专属",
    "FemmeTrick_Combo1": "Combo 技巧音 1",
    "FemmeTrick_Combo2": "Combo 技巧音 2",
    "Kiss": "亲吻；Proposal/接受/贴贴事件（EVENT_090/100 引用 2 次）",
    "KeyPuke": "吐出钥匙；Puke + 获得钥匙（脚本引用 3 次）→ 桌宠「吐钥匙」彩蛋",
    "PaperPuke": "纸呕吐；Puke 循环音",
    "PlayerVomit": "玩家呕吐；Puke 音效",
    "LEVEL4_OVERKILL_PUKE_SE": "过量呕吐；重度 Puke / 胜利后呕吐（引用 3 次）",
    "Blackout": "黑场/断电；转场",
    "LightOn": "开灯；待机场景音",
    "SitDown": "坐下；切换 idle 姿态时",
    "Footstep_Outside": "门外脚步；氛围",
    "OpenFamDoor": "开 Fam 房间门；互动",
    "CloseFamDoor": "关 Fam 房间门；互动",
    "OpenToiletDoor": "开厕所门；互动",
    "DoorIsLocked": "门锁住；点击反馈",
    "UnlockBarDoor": "酒吧门解锁；剧情",
    "OpenBarDoor_Entrance": "酒吧门开；场景切换",
    "CloseBarDoor": "酒吧门关；场景切换",
    "Book_Open": "翻书；tips 面板",
    "Memo_Open": "开备忘录；面板",
    "YourMemoOpen": "打开你的备忘录；面板",
    "TextType_SOUL": "SOUL 文字打字音；对话文字（引用 5 次）",
    "Soul_Gain": "获得灵魂；结算 Result 音",
    "Soul_Confess": "灵魂告白；互动",
    "RewardKey": "奖励钥匙；胜利/结算",
    "KeyReveal": "钥匙出现；获取动画",
    "ArtNext": "换画/下一页；UI 音",
    "CRIME": "犯罪事件音；惊吓",
    "SealFemme": "封印；剧情",
    "TOILET_STAIRS": "楼梯音；场景",
    "FamPunch": "Fam 拳击；Win 动作里用",
    "Trick_Breakthrough_Shatter": "突破破碎；技巧成功",
    "Trick_Bell": "铃铛",
    "Trick_Hammer": "锤子",
    "Trick_IcePick": "冰锥",
    "Trick_Lighter": "打火机",
    "Trick_Doping": "下药",
    "Trick_ResetShot": "重置射击",
    "Trick_TwoHand": "双手",
    "Trick_DemonBlessing": "恶魔祝福",
    "Trick_MadnessBell_Fail": "疯狂铃铛失败",
}
for s in sfx:
    se_rows.append([f"`{s['sfx']}`", s["refs"], SE_USE.get(s["sfx"], "备用/环境音；未在桌宠动作链路里重用")])
bgm_rows = [[f"`{b['bgm']}`", b["script"].replace("EventScript/", "")] for b in bgm]
bgm_cnt = collections.Counter(b["bgm"] for b in bgm)
voice_locals = len(glob.glob(os.path.join(ROOT, "export", "FemmeSoule", "voice_wav", "**", "*.wav"), recursive=True))

md5 = f"""# 05 · 音频映射：语音命名规律 / 动作→语音 / 可用 SE

## 0. 结论先行

1. 本地 `voices.csv` **709 条语音**（`voice_wav/` 里 {voice_locals} 个 wav 全部本地可播），按类别：BATTLE 236、BAR_TALK 200、EVE 178、BAR 33、PAST 26、SYS 20、END 11、EPILOGUE 5。
2. **命名规律**：`<类别>_<角色标记>_<事件/技巧名>_PHASE<3位>_<序号>`，角色标记直接出现在名字里：**F = FemmeSoule（80 条）**、D = 另一角色（31 条，含 BATTLE_D-TRICK/HIGH/LOW）、B = 第三角色（34 条，B-CHOICE/CONFIRM/CANCEL）。其余 564 条无角色标记（通用/剧情）。
3. **动作→语音最靠谱的组合**：CHEERS→`BATTLE_CHEERS`（18 条，high）、WIN→`BATTLE_WIN`（10 条，high，且脚本里真实引用 2 条）、IDLE→`BAR_F_*`（33 条，F 标记，high）、TRICK/Shuffle→`BATTLE_F-TRICK`（47 条，F 标记，high）。
4. **最弱的是 PUKE**：语音库没有呕吐台词（`PUKEYKISS` 是亲嘴梗），必须用 SE（`KeyPuke` / `PaperPuke` / `PlayerVomit` / `LEVEL4_OVERKILL_PUKE_SE`）。
5. **`action_to_voice.csv` 原表偏粗**（如 TRICK 给 150 条 medium、STANDBY 给 233 条 low 是把匹配词全算进去了）；本报告按**精确前缀**重新给了候选数和置信度（见 §2）。
6. 本地已有 `voice_wav/` 全部 709 个 wav（时长 0.5-12s），桌宠可直接播；**SE 需要另外从 pak/音频目录取**（本阶段只做到「脚本引用 → SE 名」的映射，未导出 wav）。

## 1. 语音命名解构（实测）

| 类别 | 条数 | 子前缀 | 角色标记(F/D/B或无) | 平均时长 |
|---|---|---|---|---|
{chr(10).join(f"| {c} | {n} | | | |" for c, n in vcat.most_common())}

- F 标记（= FemmeSoule）：`BAR_F_START000_*` 11、`BAR_F_START010_*` 7、`BAR_F_NEXTBATTLE_*` 15、`BATTLE_F-TRICK_*` 47 → **合计 80 条**。
- D 标记：`BATTLE_D-TRICK` 12、`BATTLE_D-HIGH` 11、`BATTLE_D-LOW` 8 → 31 条（另一角色）。
- B 标记：`BATTLE_B-CHOICE` 6、`BATTLE_B-CONFIRM` 14、`BATTLE_B-CANCEL` 14 → 34 条（第三角色）。
- 无标记 564 条：`BATTLE_BOTTLE` 46、`BATTLE_CHEERS` 18、`BATTLE_TRICK` 45、`BATTLE_WIN` 10、`BATTLE_DRAW` 5、`BAR_TALK` 200、`EVE_*` 178、`PAST_*` 26 等。

### 1.1 前缀统计（≥6 条）

{tbl(["前缀", "条数", "角色标记分布", "平均时长(s)"], pref_rows)}

## 2. 动作 → 语音前缀推荐（取代 action_to_voice.csv 的粗规则）

{tbl(["动作/场景", "推荐语音前缀", "可用条数", "置信度", "说明"], REC)}

## 3. `action_to_voice.csv` 原表复核

{tbl(["action", "候选数", "confidence", "规则", "note"], a2v_rows)}

> 复核意见：原表的方向对（同名/语义匹配），但「STANDBY 233 low」「TRICK 150 medium」是宽匹配；本阶段建议直接用上面的精确前缀表，**语音选择逻辑 = 动作组 → 前缀 → 按动作时长过滤 → 随机取一条**。

## 4. 桌宠可直接用的 SE（来自 `script_sound_refs.csv`，69 个唯一 SE，140 条脚本引用）

共 {len(sfx)} 个唯一 SE。以下按「对应桌宠动作」标注：

{tbl(["SE", "脚本引用数", "对应动作 / 用法"], se_rows)}

> 重点推荐（高频且语义准）：`Drinking`(5)、`PutGlass`(3)、`KeyPuke`(3)、`LEVEL4_OVERKILL_PUKE_SE`(3)、`TextType_SOUL`(5)、`Kiss`(2)、`Soul_Gain`、`Trick_Card`、`FemmeTrick_*` 系列、`Cointoss`、`Trick_Bell`、`PaperPuke`、`PlayerVomit`。

## 5. BGM（34 条脚本引用，14 个 bgm 编号）

{tbl(["BGM", "被引用脚本"], bgm_rows)}

高频 BGM：{", ".join(f"`{k}`×{v}" for k, v in bgm_cnt.most_common(5))}。→ 桌宠可用 `bgm120/bgm150/bgm180`（FamTalk_Normal 三选）做待机背景乐。

## 6. 使用注意

1. 语音与动作**没有逐帧绑定**：voice 时长 0.5-12s、动作 0.18-5s，播放时以动作为主、语音可截断或延后。
2. `mouth_table` 的口型 clip 是 48 帧 @24fps（2s）资源，但游戏里是按语音包络切 A1/A2 的；桌宠实现建议：**按音节/音量包络在 A1/A2 间切换**，而不是固定播 48 帧。
3. 呕吐、洗牌、鞠躬没有对口台词，乖乖配 SE 更自然。
4. 所有语音都是日文（游戏原声），桌宠若要做中文 TTS 需另配口型逻辑。
"""
open(os.path.join(A, "05_音频映射.md"), "w", encoding="utf-8").write(md5)
print("05 md", len(md5))
