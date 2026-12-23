<div align="center">

# ✚ Femme Soule · 群魔殿吧台

**把《酒鬼女神的酒诡》女主角「梵 · 醺儿」请进你的 Windows 桌面**  
*双形态切换 · 60fps 弹簧物理手感 · 哥特酒馆美学 · 三大模型 API & 订阅 CLI 双模伴生*

<p>
  <a href="https://github.com/BeforeG/FemmeSoule/releases"><img src="https://img.shields.io/badge/version-v0.3.0-ee3a8c?style=flat-square&logo=github" alt="Version v0.3.0"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-9fd8b6?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20%C2%B7%20Electron%2045-29242c?style=flat-square&logo=electron&logoColor=f5b3c6" alt="Windows Electron 45">
  <img src="https://img.shields.io/badge/AI-GPT%20%C2%B7%20DeepSeek%20%C2%B7%20Gemini-6e0e36?style=flat-square" alt="GPT DeepSeek Gemini">
  <img src="https://img.shields.io/badge/tests-19%2F19%20passing-4d4651?style=flat-square" alt="Tests Passing">
</p>

[视觉预览](#-v030群魔殿吧台实机预览) · [核心特性](#-四大核心特性) · [手势与热键](#%EF%B8%8F-手势与全局热键) · [本地素材管线](#-正版游戏本地素材一键生成管线) · [开发与打包](#%EF%B8%8F-开发测试与打包) · [版权与许可](#%EF%B8%8F-版权致谢与开源许可)

</div>

---

## ✨ v0.3.0「群魔殿吧台」实机预览

彻底告别“通用暗色圆角卡片”与呆板贴图。全套 UI 从原作《酒鬼女神的酒诡》提取**炭笔撕边纸、洋红胶带、铁艺卷草铭牌、十字瞳与十字缝线、酒柜霓虹**五大视觉母题，所有高频动作就地完成，面板收敛为 4 个 Tab 一步直达。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/showcase/m6_pet_2d_ring.png" alt="2D 立绘与右键十字星盘" width="100%">
      <br><sub><b>2D 原作立绘 + 右键十字星盘 + 铁艺酒馆铭牌</b></sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/showcase/m6_pet_chibi_quick.png" alt="Q 版小人与撕边纸快聊条" width="100%">
      <br><sub><b>Q 版常驻小人 + 撕边纸快聊条（一键读剪贴板）+ 灵魂十字星</b></sub>
    </td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/showcase/m6_panel_bar.png" alt="群魔殿 Tab 1：吧台" width="100%">
      <br><sub><b>Tab 1 · 吧台</b>｜五格酒杯额度 · 专注表盘 · 小本子 · 黑胶点唱</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/showcase/m6_panel_chat.png" alt="群魔殿 Tab 2：对话" width="100%">
      <br><sub><b>Tab 2 · 对话</b>｜四供应商胶带快切 · 撕边气泡 · 剪贴板/便签联动</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/showcase/m6_panel_archive.png" alt="群魔殿 Tab 3：典藏" width="100%">
      <br><sub><b>Tab 3 · 典藏</b>｜699 条原声 + 24Hz 波形 · 60 动作点播与姿势锁定</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/showcase/m6_panel_settings.png" alt="群魔殿 Tab 4：设置" width="100%">
      <br><sub><b>Tab 4 · 设置</b>｜三大模型 API / 订阅 CLI 双模接入 · 防丢热键</sub>
    </td>
  </tr>
</table>

---

## 🍸 四大核心特性

### 1. 双形态无缝变身：2D 原作立绘 ⇄ Q 版常驻小人
- **440ms 灵魂烟环变身**：右键呼出十字星盘一键切换 `2D / Q版`，附带玫瑰色灵魂烟环与 `✚` 粒子过渡特效。
- **Q 版小人常驻模式**：严格还原原作异色十字瞳、双色角、银铃哥特调酒服与黑兔设定，内置 **6 段 `512×512 @ 24fps` 无绿边透明 VP9 动画**（呼吸眨眼、蹦跳摇铃、拎起悬空晃腿、摇雪克杯调酒、抱黑兔打盹、空闲自动沿桌面/窗口上沿小碎步巡逻转身）。
- **2D 活体物理手感**：升级双 `<video>` **140ms 无缝交叉淡化** + **60fps 平滑口型包络插值**；半隐式欧拉弹簧驱动光标微倾、头/角/脸分区瞬时挤压回弹、程序化银铃微音效、头顶支点拖拽摆动、松手甩抛重力反弹与**屏幕左右边缘 7° 侧倾半身吸边探头**。

### 2. 极简减负：就地交互 + 群魔殿 4-Tab 零迷宫面板
- **桌宠本体就地化**：
  - **右键十字星盘**：5 枚铸铁节点（快聊 / 专注进度环 / 打盹 / 锁定姿势 / 2D⇄Q版）环绕中心十字瞳。
  - **原地撕边快聊条**：双击角色或 `Ctrl+Alt+Space` 呼出，支持用户手动一键 `📋 读剪贴板`（仅点击时读取、绝不后台静默读取），发送后原地变形为回复气泡。
  - **铁艺酒馆铭牌底座**：悬停平滑展开 4 键 Dock（点唱 / 静音 / 勿扰 / 贴边探头）。
- **群魔殿面板（408×620 · 4 Tab 一步直达）**：
  - **吧台**：招牌带状态 + 五格小酒杯额度快切、内联专注计时（15/25/45/60/自定义）、内联手风琴小本子与定时提醒、底部粘性黑胶迷你点唱条及翻翻乐 / 点唱机滑出抽屉。
  - **对话**：顶部洋红胶带分段快切四供应商，支持流式输出与「读剪贴板 / 记入便签 / 设为待办 / 复制」一键联动。
  - **典藏**：解锁全量 **699 条官方原声**（8 大分类 + 剧透折叠 + 52px 虚拟滚动 + 24Hz 实时声波）、**60 项 2D+Q版透明缩略图动作点播与跨形态锁姿**、封面切换与相遇印章。
  - **设置**：手风琴折叠卡片，首屏即达三大模型配置，支持物理手感档位、`prefers-reduced-motion` 全局降级与自定义全局热键。

### 3. 三大模型 API + 订阅 CLI 双模直连 & 灵魂十字星联动
- **GPT (Codex) · DeepSeek · Gemini 全覆盖**：
  - **API Key 模式**：原生 HTTPS 流式直连，密钥经 Electron `safeStorage` 加密落盘。
  - **订阅 CLI / 本地网关模式**：自动探测本机 `codex.exe`、`dsh`、`gemini` CLI（非交互安全调用 + 一键打开终端登录），同时兼容 `http://127.0.0.1` / `localhost` 本地订阅网关（如 CC Switch）。
  - **本地原声兜底**：断网或无 Key 时仍可离线匹配 699 条官方原声互动，永不冷场。
- **五格小酒杯额度胶囊**：统一可视化展示 DeepSeek 官方 `/user/balance` 实时 `¥` 余额、API 速率头 / 每日配额，以及订阅模式下的 **5 小时滑动窗口剩余比例与重置倒计时**。
- **7 态灵魂十字星（Soul Cross）**：AI 思考、流式输出、调用工具、等待确认、完成、报错，或本机前台运行 `codex` / `dsh` / `claude` 编码智能体时，角色头顶自动浮现 3 缕灵魂微光轨道景深动效并切换至摇雪克杯伴生工作态。

### 4. 纯净轻量化架构
- **零前端重型框架**：纯 Electron + 原生 ES Modules + 精简 CSS Token 体系（`theme.css`），常驻内存低、启动快、动画全程 60fps。
- **防丢与无打扰设计**：全屏应用自动隐藏、会议/游戏静音感知、置顶自由停靠，以及 `Ctrl+Alt+P` 一键切换鼠标穿透与 `Ctrl+Alt+F` 一键召回。

---

## ⌨️ 手势与全局热键

| 触发方式 | 行为 |
|---|---|
| **左键单击（头 / 角 / 脸）** | 触发对应部位弹簧挤压回弹、银铃微音效与原声互动 |
| **长按头部** | 摸摸头（持续微压 + 随光标轻摆） |
| **双击角色 / `Ctrl+Alt+Space`** | 原地弹出撕边纸快聊条（支持一键读剪贴板） |
| **右键角色** | 弹出哥特十字星盘（快聊 / 专注 / 打盹 / 锁姿 / 2D⇄Q版 / 群魔殿） |
| **拖拽 / 甩抛 / 贴边** | 头顶支点摆动；快速松手触发惯性甩抛反弹；拖近屏幕左右边缘自动半身吸边探头 |
| **滚轮** | 无级缩放角色大小（铭牌实时显示像素尺寸） |
| **`Ctrl+Alt+F`** | 全局召回 / 收起桌宠（在屏幕外时自动复位） |
| **`Ctrl+Alt+P`** | 全局一键开关**鼠标穿透**（写代码/打游戏防误触救星） |
| **`Ctrl+Alt+M`** | 全局快速静音 |

---

## 📦 正版游戏本地素材一键生成管线

> [!IMPORTANT]
> **版权合规说明（BYO Assets）**  
> 本公开仓库遵循 MIT 协议，**仅包含桌宠程序源码、UI 样式、测试脚本与本地素材处理管线**，**不包含**任何从商业游戏解包的原始音视频、立绘或贴图资源（`.gitignore` 已屏蔽 `export/`、`app/assets/video/`、`app/assets/voice/`、`app/assets/music/` 等目录）。  
> 请确保你已在 Steam 购买正版游戏《酒鬼女神的酒诡》，再在本地运行管线生成运行期素材。

### 环境准备
- Windows 10 / 11 (x64)
- [Node.js](https://nodejs.org/) >= 20（含 `npm`）
- [Python](https://www.python.org/) >= 3.10 与 `ffmpeg`（用于本地音视频转码与缩略图抽帧）

### 本地素材生成步骤

1. **克隆仓库并安装应用依赖**：
   ```powershell
   git clone https://github.com/BeforeG/FemmeSoule.git
   cd FemmeSoule\app
   npm install
   ```
2. **解包本地正版游戏素材到 `export/FemmeSoule/`**：
   使用 `tools/` 中的提取工具（`repak` / `FModel` / `vgmstream` / `binka`）从你本地 Steam 游戏目录提取立绘视频、语音、原声音乐与 GUI 贴图至 `export/FemmeSoule/`。
3. **运行本地转换与切片管线**（产出至 `app/assets/`）：
   ```powershell
   # 在仓库根目录执行（按需生成立绘视频、原声语音与口型包络、UI 贴图与动作缩略图）
   python tools\pipeline\build_clips.py
   python tools\pipeline\build_voice.py
   python tools\pipeline\build_ui.py
   powershell -NoProfile -ExecutionPolicy Bypass -File tools\pipeline\build_ui6_thumbs.ps1
   # 若需构建 Q 版透明 WebM 与命中遮罩：
   node tools\pipeline\build_chibi.cjs
   ```
   > 关于 `app/assets/ui6/` 官方贴图切片规范与完整目录结构说明，请参阅 [docs/M6_UI与审美设计规范.md](docs/M6_UI与审美设计规范.md) §1.6 与 [docs/M6_Phase1_调研盘点.md](docs/M6_Phase1_调研盘点.md)。

---

## 🛠️ 开发、测试与打包

所有应用命令在 `app/` 目录下执行：

```powershell
cd app

# 1. 开发模式启动 Electron 桌宠
npm start

# 2. 运行单元测试（19 项核心逻辑测试：存档兼容 / 密钥加密 / 三模型路由 / 5h 额度窗口 / 虚拟列表）
npm test

# 3. 运行 Electron 桌面端全链路集成测试
npm run test:desktop

# 4. 导出 v0.3.0 实机 QA 渲染截图（用于视觉走查）
npm run capture:m6

# 5. 构建便携打包版（位于 release/）并同步桌面快捷方式（完整保留用户存档 .userdata）
npm run preview
npm run preview:desktop
```

---

## 📚 设计与工程文档

- 升级总览与质量验收：[docs/M6_v0.3.0_升级完成报告.md](docs/M6_v0.3.0_升级完成报告.md)
- UI 与哥特酒馆审美规范：[docs/M6_UI与审美设计规范.md](docs/M6_UI与审美设计规范.md)
- 代码架构与资产盘点：[docs/M6_Phase1_调研盘点.md](docs/M6_Phase1_调研盘点.md)
- 宣传 PV 分镜与潮流视觉脚本：[docs/M7_宣传PV分镜与潮流视觉脚本.md](docs/M7_宣传PV分镜与潮流视觉脚本.md)

---

## ⚖️ 版权致谢与开源许可

- **开源代码许可**：本仓库中的所有自研代码、交互架构、动画物理引擎与构建管线脚本均采用 **[MIT License](LICENSE)** 开源发布。
- **原作版权声明**：角色 **Femme Soule（梵·醺儿）** 形象、原声语音、音乐与游戏美术设定之版权均归 Steam 游戏 **《酒鬼女神的酒诡》** 官方（Alliance Arts 及原作者）所有。本项目为粉丝向非商业开源桌面端程序，严禁利用本项目公开分发任何受版权保护的游戏原始素材。
