# Femme Soule 桌宠 · M1

《酒鬼女神的酒诡》女主 **Femme Soule（梵·醺儿）** 的 Windows 桌面宠物，M1 版本。

- 画面全部来自游戏官方素材（角色动作视频、吧台材质、对话框、酒杯、数字）
- 透明窗口：除了角色和吧台，其余区域完全透明、鼠标可穿透
- 右键**角色身上**才会呼出互动列表
- 台词用官方对话框贴图的气泡渐入，语音是官方原声 + 官方口型

## 运行

```bash
cd app
npm install     # 只需第一次
npm start       # 已带 --no-sandbox
# 正常桌面环境想开沙盒可以 npm run start:safe
```

要求：Windows 10/11，Node 18+。

> 开发备注：本机 Electron 45.5 用默认 userData 启动会崩（见 `research/tech/技术选型.md`），
> 所以 `main.js` 默认把 userData 放到 `app/.userdata`；可用环境变量 `FEMME_USERDATA` 覆盖。

## 操作

- **左键拖动**：移动她；松手靠近任务栏会自动吸附
- **左键单击**：摸头（上半身）/ 搭话（身体）
- **右键角色**：互动列表（说说话 / 陪我喝一杯 / 干杯 / 摸摸头 / 让她休息 / 位置 / 设置 / 收起）
- **托盘图标**：显示隐藏、位置、大小、设置、退出
- **Esc**：关闭菜单 / 设置

## 目前实现（M1）

| 功能 | 状态 |
|---|---|
| 54 个官方动作素材处理（绿幕抠像 → VP9 alpha WebM，含命中掩码/口型数据） | ✅ M0 |
| 709 条官方语音转 Opus + 日/中文本 + 口型能量曲线 | ✅ M0 |
| 官方 UI 素材整理（气泡/菜单/吧台/酒杯/数字/酒瓶） | ✅ M0 |
| 透明置顶窗口 + 像素级点击穿透 + 拖动 + 任务栏吸附 | ✅ |
| 待机循环（15 种官方待机随机）、眨眼、随机搭话 | ✅ |
| 右键互动列表（官方对话框样式） | ✅ |
| 渐入台词气泡 + 官方口型同步 | ✅ |
| 醉意值 HUD（官方酒杯 + 官方数字 + 官方波浪线） | ✅ |
| 陪她喝一杯 / 干杯 / 摸头 / 让她休息 | ✅ |
| 大小调节（260–720px）、音量、位置、总在最前 | ✅ |
| 酒桌对决 / 梵诡卡 / 成就 / CG 画廊 / DeepSeek 对话 | M2–M4 |

## 素材处理（M0 管线）

```
tools/pipeline/
  build_clips.py    绿幕 mp4 → 透明 WebM + clips.json + 命中掩码
  build_voice.py    wav → opus + voices.json（含口型能量）
  build_ui.py       官方 UI 贴图 → app/assets/ui
```

原始素材来源（本机拆包/官方画册）：
- 动作：`export/FemmeSoule/movies/`（pak 解出的 85 个 mp4）
- 语音：`export/FemmeSoule/voice_wav/`（709 条）
- 台词：`export/FemmeSoule/text/`（1444 条官方本地化文本）
- UI/场景图：`export/FemmeSoule/art/`

> 素材版权归 Alliance Arts / 作者所有，本工程仅作个人非商业使用；官方二创指南允许个人非商业二创、
> 禁止直接转载素材与用素材训练 AI。
