# FemmeSoule 桌宠素材盘点与动作节奏分析（research/assets）

> 阶段目标：只做「素材盘点 + 动作节奏分析」，不写桌宠代码。
> 所有原始资产只读，未做任何修改；本目录只放分析产物（报告 / catalog / 截图 / 采样图 / 分析脚本）。

## 结论先行（数字都是实测）

1. **游戏内正式动画是 MP4 视频，不是 PaperFlipbook 序列**。`DA_FamAnim_*`（72 个）中 62 个的 `mediaSource` 指向 `/Game/Bacchus/Movie/Fam/T_FAM_*.mp4`；54 个 Fam 视频已从 pak 导出：**2560x1440 / H.264 / 24fps / 纯绿 #00FF00 背景**（例：STANDBY_A_TYPEA_01 = 48 帧 2.000s）。
2. **PaperFlipbook 是并行的第二套资产**：54 个 flipbook 里只有 **24 个属于 FemmeSoule**（Result A1/B1/C1、Puke 01/02、Win TYPEA、Cheers A、Standby C02、Trick 9 变体），其余 30 个是 GHOST / FIRE / TRICKEFFECT / COINFLIP / GLASS（别的角色或特效）。这 24 个的帧 PNG 本地 **100% 齐全（带 alpha）**。
3. **73 个官方 GIF 已全量解析**：56 个 FemmeSoule + 17 个 Darling（另一角色 / 玩家第一人称手部动作）。全部 **1280x720、无 alpha、白底**，GIF delay 为 40/50ms 两级量化，按 48 帧 = 2000ms 反推 **有效帧率 24fps**。
4. **GIF 与 MP4 是同一套动画的两个版本**：41 个 GIF 能逐帧对到游戏 MP4（掩码 MAD 一致性 std ≤0.4，`data/gif_mp4_match.json`）；6 个 GIF 只对应 flipbook（Puke_01, Puke_02, Result_A1, Result_B1, Result_C1, Standby_C02）；9 个 GIF 只有设定集版本（Cheers_A, Cheers_B, Cheers_C1, Drink_A_Base, Shuffle_A, Standby_C03, Standby_C05, Standby_C06, Standby_C07）。
5. **节奏全部是「关键姿态 + 停留」的纸片动画**，不是平滑 24fps：Standby_A01 在 48 帧里只有 **6 个关键姿态、每姿态停留 ~330-340ms**；Drink 类 9~32 个关键姿态，单次停留 80-340ms；游戏内 `T_FAM_PUKE_A_06.mp4` 例外（132 帧里 106 个内容关键帧，接近逐帧）。
6. **只用本地 PNG（alpha）能直接实现的动作**：Result A1/B1/C1、Puke 01/02、Win TYPEA、Cheers A、Standby C02、Trick 9 变体、2 张 STAND 立绘，以及 10 个 Standby 的口型（Mouth 24 张）。**idle A/B、Drink、大部分 Cheers、Bow、Proposal 等没有本地 alpha 帧**，需要走 MP4 绿幕抠像（已验证可行，见 `preview/chromakey_test.png`）。
7. **抠像质量可用**：`chromakey=0x00FF00:0.12:0.04` 后半透明像素仅 0.05%-0.17%，发丝边缘干净；但 54 个 Fam 视频里 **26 个含镜头切换/特写**（构图会跳），适合做「Cut-in 演出窗」，不适合当原地桌宠动画；28 个构图稳定（cuts=0）。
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
| `07_M3数据盘点.md` | **M3「酒桌对决」数据/素材盘点**：12 张酒诡卡（含 4 等级效果）、硬币正反面、35 成就、11 结局、24 张 CG、94 件对决 UI、19 条梵诡规则、4 个酒桌模板；产物在 `app/assets/m3/`，脚本 `tools/pipeline/build_m3_assets.py` |
| `09_M3对决流程表.md` | **M3 对决官方动作/语音/音乐流程表**：20 个 `CS_Battle_*` 事件 → bgm/me/se/movie/anim/voice；19 条梵诡规则 + 桌宠简化 effect 枚举；`ui_copy` 28 条提示。数据在 `app/assets/m3/battle_flow.json`，校验脚本 `tools/pipeline/check_battle_flow.py`（0 缺失） |
| `10_醉意值官方UI考据.md` | **官方醉意值 UI 考据 + 竖置醉意条素材包 ui4**：官方面板 = `WB_MainGame_Board_Score`（竖排 名/值/波浪线/上限，150 宽，UMG cooked dump 实证），官方没有填充条；ui4 用官方墨色面板+shakiri渐变+line_Dup_0+line_alcohol+Fam刷笔+N2/N3 数字+酒杯/呕吐贴纸重排出 84x280 竖条，产物 `app/assets/ui4/`、证据 `export/FemmeSoule/art/ui_drunk2/`、脚本 `tools/pipeline/build_ui4.py` |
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
