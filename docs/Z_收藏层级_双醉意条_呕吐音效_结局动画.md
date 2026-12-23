# Z · 收藏层级 / 双醉意条 / 呕吐音效 / 结局动画补全

这轮把你说的 4 点补完了，顺手把上一轮遗留的收藏定位问题一起修了。

## 1. 收藏层级 / 半透明黑底

根因有两个：
- `#collection` 没有 `position: absolute`，`left/top` 定位一直没生效，面板实际在文档流里从左上角铺开，和角色、背景叠在一起；
- 面板沿用 `.official-panel` 的 `::after` 半透明黑底，角色会从面板里透出来。

修复：
- `#collection` 补 `position: absolute`，现在按窗口居中，`width:430px`、`max-width/height: calc(100% - 16px)` 自适应；
- 面板内部改成**完全不透明**的官方深色底（`#17131b` + 同色 `::after`），不再透出角色；
- `z-index:62` 高于角色/气泡，CG 大图（70）和结局演出（72）仍在其上；
- 收藏打开时不会再有“角色压在面板上 / 面板半透明一坨黑”的情况。

## 2. CG 结局配音 + 漏掉的动画

- **配音**：每个结局一打开就先播 `END_*_VOICE` 结局卡语音（11 条全部存在），再按官方序列播 `EVE_END*` 剧内台词；原作本身无配音的 6 条（`EVE_END02_045`、`EVE_END03_020`、`EVE_END10_001~004`）保留文本、标注无音频。
- **动画**：把官方 `DA_ComicMovie_*` 对应的 MP4 从 pak 导出并转码进 app（720p H.264，约 4.9MB）：
  - END_020：Corrido / Title / EV030_030
  - END_030：PlayerBloodVomit / Corrido / PukeyCorrido
  - END_040：T_PRERENDER_TOILET_STAIRS_DEATH
  - END_060：SpecialArt030
- 结局播放器现在遇到 `clip` 会切到 `<video>` 播放官方漫画片段，播完自动接下一张图/下一段；失败时才回退黑场。
- 每个结局的 END 卡语音 + 剧内 EVE 语音 + 官方切图/片段按 `ending_cg.json` 的 `sequence` 顺序播放。

## 3. 双醉意条

- 角色右边现在并排两根**细竖条**：左边「你」，右边「梵」，上方直接写简称。
- 两根都用官方 ui4 元素（N2/N3 数字、官方波浪线、Femme 玫红液体、轨道/刻度），数值分别显示玩家醉意 / 玩家上限、她的醉意 / 她的上限（她的上限随关卡 46/80/125 变化）。
- 仍然只在酒桌对决显示；并排后总宽更窄，和酒架保持 9px 间距不重叠。
- 你的醉意值从酒架标题里移到独立条上；酒架标题只留「酒架 · 新手」。

## 4. 她呕吐的音效

从游戏 pak 里找到并导出了官方 SE：
- `PlayerVomit`、`PlayerVomit_Toilet`（普通呕吐/吐厕所）
- `LEVEL4_OVERKILL_PUKE_SE`（对决胜利用的 overkill 呕吐）
- `PaperPuke`、`KeyPuke`（结局里的纸呕/钥匙呕）

处理流程：CUE4Parse 找 SE → 导出 UEBA/binka → binka 解码 WAV → Opus 72k OGG，放在 `app/assets/se/`（180KB）。
接入：
- 普通 `pukeEvent` 随机播 `PlayerVomit` / `PlayerVomit_Toilet`；
- 对决胜利的 `PUKE_A_04 → PUKE_A_06` 收尾播 `LEVEL4_OVERKILL_PUKE_SE`；
- END_020 播 `PaperPuke`，END_030 播 `KeyPuke`。

## 5. 对决退出键与音乐轨道分开

上一版把回合/硬币/按钮都收进吧台，结果 ✕/收手落到了音乐进度条上方，点不到。这轮：
- 去掉顶部 HUD 里的 ✕，HUD 设为 `pointer-events:none`，不再挡音乐拖动；
- 新增独立“退出对决”按钮，放在吧台左上角（音乐轨道起点左侧），不再和音乐条重叠；
- 音乐控件/进度条/取消键互不抢点击。

## 6. CG 画面范围 / 偏移 / 缺页

- 结局演出舞台固定为窗口 92% × 68%，图片和视频统一 `max-width/max-height + object-fit:contain`，不再按原始 1920×1080 溢出窗口或偏到一边；
- CG 大图查看器改成完全不透明全屏、图片限制在 92% 宽 / 可用高内，保持原始比例居中；
- 结局序列里遇到 `black` / `black_image` / `movie_texture` / 没有 file 的图片帧，不再显示空页，而是**沿用上一张图**直到有新图；开头没有图时沿用结局封面；
- 视频播完/失败且下一步是图片时会自动隐藏 video，避免盖住下一张图。

## 7. 补充特殊 CG

新增 `app/assets/m3/special_cg.json` 和 4 个特殊 CG 条目（收藏 → 结局CG 底部「特殊 CG」）：
1. **色欲之罪**（她房间 / EVENT_090 / FamRoom）：官方 SpecialArt000 图 + EVE_090_000~060 台词语音 + 官方 SpecialArt000 动画；
2. **地狱绘卷·厕所**：SpecialArt010 图 + 动画；
3. **地狱绘卷·酒吧**：SpecialArt020 图 + 动画；
4. **潘多拉魔盒**：SpecialArt030 图 + 动画。
图片在 `app/assets/m3/specialcg/`，动画转码在 `endingclips/specialart*.mp4`；特殊 CG 和结局共用同一个播放器。

## 验证

- 收藏：居中、完全不透明、层级在角色之上；11 结局/24 CG 全开放可点。
- 结局播放：END_020 的 clip 实际播放测试 `video.src=corrido.mp4, paused=false, currentTime=1.64s`；11 个结局逐个打开无报错。
- 双条：玩家 0/40、梵 0/46 并排显示，细条；酒架不重叠。
- 音效：5 个官方 SE 已解码为 OGG。

![Z：双醉意条 / 收藏层级 / 结局动画](images/Z_round.png)

![特殊 CG：色欲之罪（她房间）](images/specialcg.png)
