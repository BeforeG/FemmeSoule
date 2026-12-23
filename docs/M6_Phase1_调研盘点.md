# M6 Phase 1 调研盘点报告

> 调研时间：2026-12-23
> 调研范围：`D:\FemmeSoule` 工作区（**只读**）+ 本机参考桌宠 `dsh-pet` 与白龙桌宠（**只读**）+ 本机 CLI 环境
> 调研人：大肥鱼（deepseek-flash）
> 重要前提：**本报告一切以真实运行代码、真实运行时资产、磁盘实际文件为准**。仓库里的 `README.md`、`docs/`（M0–M5.2.1、R–Z 等）、`app/README.md` 与当前 `app/` 代码存在大量不一致，旧文档不可采信，详见 §1.6。

---

## 0. 一句话结论

- 当前真正在跑的 `app/` 是 **v0.2.0「NightShift」重写版**（约 2.6k 行有效代码），不是旧文档描述的 0.1.0 大而全版本；旧版源码仍在 `backup\before-nightshift\` 和 `release\FemmeSoule\`（0.1.0）里。
- 当前桌面表现 = **54 段官方预渲染透明 WebM 视频**（双 `<video>` 硬切）+ **24 张口型 PNG 叠层** + CSS 画出来的底座/气泡；没有 Q 版形象、没有骨骼/物理/次级运动、没有自主走动/视线/拖拽姿态/落地缓冲，所以「不够灵动」是结构性的，不是参数没调好。
- 当前 UI 入口存在明显的**多入口重复**（聊天、静音、音乐、大小、停靠、专注、勿扰、隐藏、设置各有 2–6 个入口）与**深层埋藏**（API Key、翻翻乐、留声册、画册、小本子、专注自定义、面板固定、穿透恢复）。
- 原作参考素材齐全且质量很高：**官方设定集 27 页（1600×900）**、**2 张 2220×4312 透明全身立绘**、**85 个原始 2560×1440/1920×1080 MP4**、**184 张透明序列帧**、**709 条 48kHz 语音**、根目录另有 4 个参考/生成语音文件。
- 两个参考桌宠的技术路线非常明确：`dsh-pet` = 115 段 640×360 VP9 透明 WebM + 物理/走位/事件池 + DSH 智能体状态联动；白龙 = 固定 720×720 画布透明动画（原版 WebM，增强版 animated WebP）+ 状态映射/Codex 联动 + 过渡帧/尺度校准。

---

## 1. 现有代码与 UI 入口全盘点

### 1.1 发行物与代码版本现状

| 位置 | 版本/内容 | 说明 |
|---|---|---|
| `D:\FemmeSoule\app\` | **0.2.0 NightShift（当前源码）** | 有效源码 ~2,660 行；`package.json` version 0.2.0，main `main.js` |
| `D:\FemmeSoule\release\FemmeSoule-0.2.0-Preview\` | 0.2.0 打包版 | 与 `app/` 源码一致（main.js 14178B、ai.js 6168B 等） |
| `D:\FemmeSoule\release\FemmeSoule\` | **0.1.0 旧版** | 旧大架构（main.js 112697B、renderer\app.js 259KB） |
| `D:\FemmeSoule\backup\before-nightshift\` | 旧版完整源码备份 | 与 0.1.0 同代，仅作历史参考 |
| 桌面快捷方式 `Femme Soule.exe.lnk` | 指向 `release\FemmeSoule-0.2.0-Preview\Femme Soule.exe` | 用户实际运行的版本 |
| 桌面快捷方式 `FemmeSoule.lnk` | 指向 `D:\FemmeSoule` 目录 | 仅打开文件夹 |

> 仓库**没有 git**（`git rev-parse` 报 not a repository），无法靠历史记录区分版本。

### 1.2 `app\` 源码文件清单与职责（行号为精确值）

| 文件（绝对路径） | 行数 | 字节 | 职责 | 状态 |
|---|---:|---:|---|---|
| `D:\FemmeSoule\app\main.js` | 331 | 14178 | 主进程入口：单实例、userData、状态快照、`patch/changed/sendLine/act/focus/chat/editNotes`、1 秒 `background()` 循环、电源锁、IPC 路由、托盘、冒烟测试 | 活跃 |
| `D:\FemmeSoule\app\preload.js` | 13 | 679 | 预加载，暴露 `window.desk`（`routes` 白名单 + `interactive` + `on`） | 活跃（含死路由 `nudge`） |
| `D:\FemmeSoule\app\ai.js` | 116 | 6168 | DeepSeek 对话：加密 Key/记忆文件、`manage()`、`chat()`（16s 超时、JSON 输出、每日限额、关键词过滤） | 活跃 |
| `D:\FemmeSoule\app\ai_persona.js` | 8 | 1633 | 单行 system prompt 人格卡（纯文本） | 活跃 |
| `D:\FemmeSoule\app\win32.js` | 113 | 4709 | Koffi 直调 user32/kernel32：`snapshot`（前台 hwnd/pid/类名/矩形/显示器/全屏判定）、`processName`、`leftDown`、`exStyle` | 活跃 |
| `D:\FemmeSoule\app\context.js` | 78 | 5618 | 仅一张 exe→类别映射表（code/office/meeting/media/game/browser/chat/sensitive/unknown） | 活跃（仅分类） |
| `D:\FemmeSoule\app\lib\geometry.js` | 50 | 2455 | `layout/fit/position/anchor/panelNear`：窗口尺寸、停靠坐标、面板定位 | 活跃 |
| `D:\FemmeSoule\app\lib\lines.js` | 80 | 5242 | 台词库：18 组精选语音 id（来自 `lib\voices.json`）、`written` 本地文案、`expressions` 姿势映射、`library()` 选句、`localChat()` 关键词规则 | 活跃 |
| `D:\FemmeSoule\app\lib\store.js` | 130 | 6333 | 配置默认值/校验、便签清洗、存档 v2 `nightshift.json`、旧 `config.json/notes.json` 迁移、原子写 | 活跃 |
| `D:\FemmeSoule\app\lib\time.js` | 69 | 2918 | 日期/时间/生日校验；`tick()`：跨天、专注结束、便签到点、生日事件入 `pending`；`changeFocus()` | 活跃 |
| `D:\FemmeSoule\app\lib\tray.js` | 46 | 2741 | 托盘图标与右键菜单（4 组、约 17 项 + 子菜单） | 活跃 |
| `D:\FemmeSoule\app\lib\windows.js` | 246 | 10636 | 窗口创建（pet/panel）、点击穿透、光标 52ms 轮询、拖动 16ms、停靠/跟随/全屏/类别 450ms 轮询、崩溃重载 | 活跃 |
| `D:\FemmeSoule\app\renderer\index.html` | 42 | 1714 | 宠物窗 DOM：双 video、气泡 `#talk`、底座 `#base`、浮动 dock 5 键、兔子、粒子层 | 活跃 |
| `D:\FemmeSoule\app\renderer\app.js` | 149 | 5948 | 宠物窗控制器：分区命中、点击/双击/长按/连点/拖动/滚轮/右键、dock、hover、粒子、事件订阅 | 活跃 |
| `D:\FemmeSoule\app\renderer\stage.js` | 276 | 10968 | 演出核心：双视频换源、像素 mask 命中、待机链、说话+语音+口型、分页气泡、睡眠/可见性 | 活跃 |
| `D:\FemmeSoule\app\renderer\sound.js` | 52 | 2094 | 音乐播放器（list/one/shuffle、duck、suspend、播放状态上报） | 活跃 |
| `D:\FemmeSoule\app\renderer\ui.js` | 44 | 3265 | 通用 DOM/转义/封面路径/SVG 图标/时长格式化 | 活跃 |
| `D:\FemmeSoule\app\renderer\pet.css` | 67 | 5956 | 宠物窗样式（透明、video、气泡、底座、dock、兔子、极简模式） | 活跃 |
| `D:\FemmeSoule\app\renderer\panel.html` | 33 | 1191 | 面板窗 DOM：header（返回/标题/固定/设置/关闭）、`#page`、toast、dialog | 活跃 |
| `D:\FemmeSoule\app\renderer\panel.js` | 229 | 13184 | 面板控制器：9 个页面路由、home/focus/music/chat 模板、聊天、刷新、事件 | 活跃 |
| `D:\FemmeSoule\app\renderer\pages.js` | 182 | 13178 | 面板子页：小本子 `journal`、留声册 `library`、翻翻乐 `matchGame`、设置 `options` | 活跃 |
| `D:\FemmeSoule\app\renderer\panel.css` | 181 | 13683 | 面板窗样式（暗色圆角卡片、粉紫主题、无官方贴图） | 活跃 |
| `D:\FemmeSoule\app\renderer\style.css` | **1527** | 43474 | 旧版 0.1.0 巨量样式 | **孤立死文件，未被任何 HTML 引用** |
| `D:\FemmeSoule\app\tests\look.cjs` | 31 | 1389 | 截图冒烟脚本（需 `FEMME_TEST=1` + `FEMME_USERDATA`） | 活跃 |
| `D:\FemmeSoule\app\package.json` | 21 | 497 | 依赖：electron 45.5.0、koffi ^2.16.4、resedit；`test`/`test:desktop` 脚本指向**不存在的测试文件** | 有缺陷 |
| `D:\FemmeSoule\app\start.bat` | 9 | 254 | 用 `node_modules\electron\dist\electron.exe . --no-sandbox` 启动 | 活跃 |
| `D:\FemmeSoule\app\README.md` | 64 | 2943 | 停留在 M1 的旧说明 | **过时** |

> 有效代码合计约 **2,660 行**（不含 `style.css` 1527 行与 README）。

### 1.3 运行时结构（基于代码）

- **两个 Electron 窗口**：`pet`（透明、无边框、置顶、不可聚焦、跳过任务栏）与 `panel`（408×600，可按需创建，失焦自动关闭除非 `cfg.pin`）。没有独立的三方子窗口；「小本子」「专注」「点唱机」「留声册」「翻翻乐」「设置」「聊天」全部是 `panel` 内的**页面**。
- **状态流**：主进程持有唯一状态 `data`（`nightshift.json` v2）；`changed()` 向 pet/panel 广播 `state`；panel 通过 `desk(config/act/focus/chat/note/ai/match/music)` 写回；pet 通过 `desk(mask/first/status/drag/playback)` 上报。
- **存档文件**：`<userData>\nightshift.json`（配置+便签+专注+统计+收藏+印章；原子写 + `.bak`）；旧 `config.json`/`notes.json` 仅作一次性迁移读取。
- **AI 文件**：`ai_key.bin`（`FSDKEY01` + `safeStorage` 加密）、`night-memory.bin`（`FSDBLOB1` 加密，含 items 与 history）。
- **userData 位置**：默认 `D:\FemmeSoule\app\.userdata`（可用 `FEMME_USERDATA` 覆盖）；当前 `.userdata` 里仍是旧版 `config.json`（新版本首次运行时才迁移出 `nightshift.json`）。
- **单实例锁**：第二实例会 `win.show()` 并打开 `home` 面板（`main.js:25`）。
- **IPC 安全**：`contextIsolation/sandbox` 开启、`nodeIntegration` 关闭、CSP `connect-src 'none'`、拒绝所有权限请求、禁用新窗口/导航/webview（`lib\windows.js:26-38`、`main.js:36`）。

### 1.4 全部用户操作入口（逐项，附代码位置）

#### A. 宠物悬浮窗（`renderer\index.html` + `renderer\app.js` + `stage.js`）

| 入口 | 触发 | 行为 | 代码位置 |
|---|---|---|---|
| 角色左键单击 | 命中 alpha mask 后延迟 285ms | 按分区触发 `act(zone)`：`horn/head/ear/face/chat` → 对应台词+姿势；`head` 按住 >520ms → `stroke`；3.6s 内第 4 次 → `repeat` | `renderer\app.js:38-50, 69-91` |
| 角色双击 | 290ms 内、位移 <14px | 打开聊天页 `open('chat')` | `renderer\app.js:79-81` |
| 角色长按（头区） | >520ms | `act('stroke')` 摸头 | `renderer\app.js:83-88` |
| 角色连点 | 3.6s 内 >3 次 | `act('repeat')` | `renderer\app.js:85-88` |
| 角色拖拽 | 左键移动 >6px | 主进程 16ms 跟随光标，限制在工作区，底部 14px 自动贴底；松手 `dock='free'` 并记锚点；40% 概率触发 `act('drag')` 台词 | `renderer\app.js:92-108`、`lib\windows.js:114-139` |
| 角色滚轮 | 滚轮在角色/底座上 | 每次 ±16px（范围 160–520，48ms 防抖） | `renderer\app.js:114-119` |
| 角色右键 | 命中 mask | 打开面板 `home`（**不是**原生右键菜单） | `renderer\app.js:109-113` |
| 底座 `#base` 左键 | 点击底座 | 专注中 → `open('focus')`；否则 → `open('home')` | `renderer\app.js:76` |
| 底座 hover | 光标进入角色/底座/兔子 | 显示/隐藏 5 键 dock（CSS `.hover`），离开 340ms 后隐藏 | `renderer\app.js:51-58`、`pet.css:50-57` |
| Dock 5 按钮 | 悬停后点 | `menu`→home、`chat`→chat、`music`→切换音乐、`mute`→切换静音、`hide`→收起到托盘 | `renderer\index.html:30-36`、`renderer\app.js:120-127` |
| 兔子 | 兔子出现后点击 | 隐藏兔子、播兔子台词、记 `bunny` 印章；出现 34s 后自动隐藏 | `renderer\index.html:38`、`renderer\app.js:77,136-140` |
| 点击粒子 | 每次点击 | 4 个 `✦/✧/♥` CSS 粒子飞散（`reduced` 关闭） | `renderer\app.js:59-68` |
| 首次引导 | 首次显示时 | 气泡「群魔殿开门啦。右键找我，双击聊聊？」并置 `welcomed` | `main.js:171-173`、`renderer\app.js:141-144` |
| 气泡 `#talk` | 台词显示 | 非交互：中文/日文/页码点；按高度自动分页、按时间翻页 | `renderer\stage.js:140-178` |

#### B. 系统托盘（`lib\tray.js:4-45`）

- 托盘左键：切换显示/隐藏（`tray.js:7`）。
- 右键菜单（每次状态变化重建，共约 17 项 + 子菜单）：
  1. 叫她回来 / 收起到托盘
  2. 群魔殿 · 互动面板（open home）
  3. 和她说话（open chat）
  4. — 分隔 —
  5. 专注看店 · N 分钟 / 继续专注 / 暂停专注
  6. 结束本次专注（仅专注中）
  7. 小本子（open notes）
  8. 让她打个盹 / 叫醒她（`act('sleep')`）
  9. — 分隔 —
  10. 静音（复选）
  11. 勿扰（复选）
  12. 鼠标穿透（复选）
  13. 置顶（复选）
  14. **位置与大小** 子菜单：左下/底部居中/右下/窗口上沿/跟随窗口（单选，**没有“自由摆放”项**）；移到各显示器；180/272/360/440 像素
  15. 找回桌宠（重置 dock=right、主屏、size=272、passthrough=false、alwaysOnTop=true、显示）
  16. 设置（open settings）
  17. — 分隔 —
  18. 退出 Femme Soule（`app.quit()`）

#### C. 面板窗（`renderer\panel.js` + `pages.js`）

**通用头部**（`panel.html:11-26`）：
- 返回（仅非 home 页显示）→ 回 home；标题；`固定面板`（`cfg.pin`，默认关）；`设置`齿轮（除 settings 页外一直显示）；`关闭`（隐藏面板，不退出）。
- 面板拖动：`nav` 与 home 的 `#hero` 设 `-webkit-app-region:drag`（`panel.css:37,47`）。
- 面板失焦自动关闭（除非 `pin`，`lib\windows.js:54-56`）；`Esc`：home 页关闭面板，其他页回 home；dialog 打开时 Esc 归原生。
- home 页封面图 `#photo` 取 `cfg.cover`（默认 13）。

**页面清单**（`panel.js:9-10`，共 8 个有效页 + 1 个死键）：

| 页面 | 进入方式 | 页面内操作 |
|---|---|---|
| `home` 群魔殿 | 右键角色 / dock menu / 托盘 / 第二实例 | 快捷：**和她聊聊**、**摸摸头**（`act('head')`）、**打个盹/叫醒她**、**勿扰**开关；**专注看店**行（进 focus）+ 计时圆按钮（开始/继续/暂停）；四宫格：**小本子 / 留声册 / 翻翻乐 / 点唱机**；迷你播放条（点封面进 music、上一首/播放暂停/下一首）；底部：**静音**、**收起**、**退出** |
| `focus` 专注看店 | home 专注行 / 托盘 | 预设 15/25/45/60 分；自定义 1–180；任务描述（≤48 字）；开始/继续/暂停；结束（二次确认）；今日专注分钟/次数 |
| `notes` 小本子 | tray / home 四宫格 | 顶部「今天完成 N 条便签 · 专注 M 分钟」；输入 ≤80 字 + 可选时间 + 每天复选；记下/保存/取消编辑；列表：完成勾选、编辑、删除（确认） |
| `chat` 和她说话 | dock chat / 双击 / home / 托盘 | 顶部模式（DeepSeek 开/关 + 今日次数/上限）+「对话设置」跳设置；消息流（头像、重播原声按钮、错误提示「已用本地回复」）；4 个快捷句（早上好/讲个故事/有点累/夸夸我）；输入 ≤300 字 + 发送；最多 80 条（内存，不持久化） |
| `library` 留声册 | home 四宫格 | 4 个 Tab（`cfg.lastTab` 记忆）：**原声**（搜索中文/日文、点播、收藏心形）、**收藏**、**表情**（21 个点播格：15 个待机 + BOW/眨眼/跳舞/伸手/洗牌/胜利）、**画集**（8 张封面切换 + 10 枚「相遇印章」展示） |
| `game` 翻翻乐 | home 四宫格 | 12 张牌（6 对，图样用成就图 A07/A10/A17/A29/A32/A35，牌背用兔子）；回合数统计；重来；翻到一对/全部触发 `match` 台词与统计 |
| `music` 点唱机 | home 四宫格 / 迷你播放条 | 封面旋转、曲名、进度条 seek、上一首/播放/下一首、循环模式（list/one/shuffle）、静音、音乐音量滑杆；22 首曲目列表（点击播放/暂停） |
| `settings` 设置 | 面板齿轮 / 聊天页「对话设置」/ 托盘 | **单页长滚动，无 Tab**，分 3 个标题块（详见 §1.5） |
| `ai` 对话设置 | — | **死键**：`titles.ai` 存在但 `handlers.ai` 不存在，且无任何入口调用；若被打开会抛异常（`panel.js:9-10,111`） |

#### D. 设置页控件全集（`pages.js:115-181`，单页长滚动）

**① 角色与桌面**
- 滑杆：大小（160–520，步进 4）
- 下拉：停靠位置（free 自由摆放 / left 左下角 / center 底部居中 / right 右下角 / follow 跟随窗口 / windowTop 窗口上沿）
- 下拉：显示器（仅 `screens.length>1` 时显示）
- 开关：保持置顶、全屏时自动收起、鼠标穿透（开启前弹确认，提示去托盘关闭）、极简底座、减少动态效果

**② 声音与陪伴**
- 滑杆：原声音量（0–1）、音乐音量（0–1）
- 开关：附日文字幕
- 下拉：主动搭话（关闭/偶尔/经常/活泼）
- 开关：会议、视频和游戏时静音（`sense`，说明「仅本机判断前台应用类别，不读取窗口标题」）
- 下拉：喝水提醒（关/30/45/60/90/120 分钟）、起身提醒（关/30/45/50/60/90/120 分钟）
- 输入：生日（MM-DD）

**③ DeepSeek 对话**
- API Key 输入（password）+ 保存按钮 + 状态文字（已保存/未设置 · 今日已请求 N 次）
- 开关：启用在线对话（无 Key 时禁用）
- 输入：模型（默认 `deepseek-flash`）、每日请求上限（1–200）
- 开关：保存对话记忆
- 按钮：管理记忆（弹窗：轮数/偏好列表/逐条忘记/导入旧版偏好/清空）、移除密钥（二次确认）

> **设置里没有的东西**：勿扰开关、静音开关、面板固定、皮肤/气泡/字号、透明度、开机自启、快捷键、重置存档、右键菜单顺序、情境共享（summary/detailed）、应用规则、每日小结。

#### E. 非点击触发的行为入口

- 启动/首次显示：引导或问候（`main.js:167-179`）。
- 每秒 `background()`（`main.js:181-223`）：跨天/专注结束/便签到点/生日 → `pending` 队列播报；`sense` 判断安静房间；离开/回来（`powerMonitor.getSystemIdleTime()>=300s`）；喝水/起身到点；按间隔随机主动搭话；24% 概率放兔子。
- 锁屏/解锁/休眠/唤醒：暂停/恢复（`main.js:224-238`）。
- 全屏前台窗口：自动隐藏/恢复（`lib\windows.js:200-225`）。
- 专注结束：`pending` 队列「叮——N 分钟到了…」并计入统计（`lib\time.js:21-32`）。
- 便签到点：`pending`「小本子上写着「…」」（`lib\time.js:33-45`）；每日重复次日自动重置；**没有“错过 10 分钟不补”的判断**（旧文档所写不成立；关程序期间到点的便签会在下次启动后补发）。
- 生日当天：`pending` 生日祝福（`lib\time.js:46-50`）。
- 睡眠中：主动搭话、提醒、便签全部暂停（`main.js:198`）。
- 音乐结束：`sound.js:47` 按循环模式续播/随机。
- 面板打开时：`background()` 不做便签/提醒/闲聊（`main.js:206`），专注仍走 `tick()`。

### 1.5 重复出现 & 藏得太深的功能

#### 重复入口矩阵（同一功能出现在哪）

| 功能 | 入口 1 | 入口 2 | 入口 3 | 入口 4+ |
|---|---|---|---|---|
| 和她说/打开聊天 | pet dock `chat` | 双击角色 | home「和她聊聊」 | 托盘「和她说话」；右键→home→chat；聊天页快捷句 |
| 隐藏/收起 | pet dock `hide` | 托盘左键切换 | 托盘菜单「收起到托盘」 | home 底部「收起」；面板关闭（只关面板） |
| 静音 | pet dock `mute` | home 底部「静音」 | music 页「静音」 | 托盘「静音」复选 |
| 音乐播放/暂停 | pet dock `music` | home 迷你播放条 | music 页大控制 | — |
| 大小 | 滚轮 ±16 | 设置滑杆 160–520 | 托盘子菜单 180/272/360/440 | — |
| 停靠位置 | 设置下拉 6 项 | 托盘子菜单 5 项（无 free） | 拖拽松手→`free` | 托盘「找回桌宠」重置 |
| 专注看店 | 托盘「专注看店」 | home 专注行 | home 计时圆钮 | focus 页预设/自定义/结束；专注中点击底座直达 focus |
| 勿扰 | home「勿扰」 | 托盘「勿扰」复选 | —（设置里没有） | — |
| 打盹/叫醒 | 托盘 | home「打个盹/叫醒她」 | 睡眠中点击身体任意命中区会**切换**睡眠状态（`main.js:96-104`） | — |
| 小本子 | 托盘「小本子」 | home 四宫格 | — | — |
| 设置 | 面板齿轮 | 聊天页「对话设置」 | 托盘「设置」 | 面板齿轮在所有页都常驻 |
| 退出 | 托盘「退出」 | home 底部「退出」 | — | — |
| 原声回放 | 留声册原声行 | 聊天记录「重播原声」 | 表情页点播（部分同为原声待机） | 对话框台词本身 |
| 打开面板 | 右键角色 | pet dock `menu` | 托盘「互动面板」 | 第二实例唤起 |
| 面板固定 | 仅面板头部 pin 图标 | — | — | — |

#### 藏得深 / 不好找的功能（按影响排序）

1. **DeepSeek API Key/模型/限额/记忆**：`设置` 是单页长滚动，DeepSeek 块在最底部；从宠物出发要「右键→齿轮→滚到底」三步；只有聊天页顶部有「对话设置」直达。
2. **鼠标穿透的恢复**：开启在设置里二次确认，关闭**只能在托盘右键菜单**（宠物此时不可点）。设置提示了，但容易忘。
3. **翻翻乐（唯一小游戏）**：只能从 home 四宫格进入；托盘、dock、右键均无入口。
4. **留声册 / 画集 / 表情点播**：只能从 home 四宫格进入；且「留声册」实际只展示 **128 条精选语音**（见 §2.2），不是 709 条全库。
5. **小本子**：dock 无快捷键；仅托盘与 home 四宫格。
6. **专注自定义（时长/任务）**：home 上只看到「专注看店」行和一个小圆图标按钮（默认 25 分钟直达）；要改时长/写任务必须点行进 focus 页。
7. **面板固定 `pin`**：只有面板头部一个小图钉，默认关；面板失焦即关，想开着面板跟宠物互动必须找到它。
8. **画集换封面**：藏在 留声册 → 画集 Tab（8 张图可点选），设置里没有。
9. **AI 记忆管理**：藏在设置底部「管理记忆」弹窗里。
10. **生日/喝水/起身/极简底座/减少动态/日文字幕/全屏自动收起**：只在设置长滚动中。
11. **右键角色不是菜单**：右键直接弹整个面板 home；想找旧版那种 13 项互动列表要改去托盘。
12. **表情页 21 个点播**：标签清晰，但很多是 `STANDBY` 姿势，且播放 3.6 秒后自动回到原姿势，没有“锁定表情”方式。
13. **帮助/说明**：没有任何帮助入口或快捷键说明；只有首次一句引导。

### 1.6 旧文档虚标 / 残留（**请勿采信 `README.md` 与 `docs\*.md`**）

| 旧文档说法（`docs\` / 根 `README.md` / `app\README.md`） | 当前真实代码/资产 |
|---|---|
| 右键角色弹出可自定义 13 项互动列表 | 右键仅打开面板 `home`；原生菜单只有托盘；无菜单顺序配置 |
| 酒桌对决（3 杯轮盘、双方喝、酒诡卡、硬币、胜负、Bunny 结局 CG、成就 35、结局 11、CG 画廊） | **完全不存在**。只有 12 张牌的记忆配对「翻翻乐」；`assets\m3` 里虽有旧卡牌/硬币/结局 CG 数据与图片，但代码零引用 |
| 醉意值、12 瓶酒、三档醉态、宿醉、呕吐 CG | **不存在**。`assets\drinks.json` 仍存在但无代码引用；`clips.json` 里 drink/cheers/puke 等动作仅存在于资源池，无任何 UI/逻辑触发它们 |
| 分部位：头/角/脸/尾/裙/酒杯/身体 7 种 | 只有 `horn/head/ear/face/chat` 五区 + 底座 + 兔子；无尾巴/裙摆/酒杯分区 |
| 设置分为多个 Tab（陪伴/陪伴小助手等，截图 M5.2_settings） | 单页长滚动，无 Tab；无陪伴小助手/应用规则/情境共享/每日小结/菜单顺序/音频场景联动 |
| 活动感知：读前台窗口**标题**、分类、双防抖、AI 情境摘要 off/summary/detailed、最近应用规则 | `context.js` 只有 exe→类别表；`win32.js` **完全不读标题**；无 `contextShare`/应用规则/摘要注入；`sense` 仅用于会议/视频/游戏时静音与搭话类别选择 |
| 离开自动睡、回来醒（M5） | 当前 `away` 只做静默与重置提醒，不会自动切睡眠姿势 |
| 音频场景联动（枚举播放器进程） | `win32.js` 无进程枚举（无 Toolhelp32），无 `mediaRunning` |
| 每日小结页签、今日统计分类分钟 | `notes` 页只有一行「今天完成 N 条便签 · 专注 M 分钟」；统计仅 5 个计数（touch/focus/sessions/matches/talk） |
| 11 个口型 clip × 官方嘴型逐帧对齐；709 条全库浏览 | 资产确实是 11 个带 mouth 的 clip、24 张嘴型 PNG；但留声册只暴露 128 条精选（`main.js:41` → `lib\lines.js:33-57`） |
| AI 可返回 voice/action/cg/memory_write、病情/记忆多类、主动 AI 搭话 | 当前只接受 `{say, emotion, memory}`；emotion→6 个待机姿势；记忆为单一偏好列表；无 AI 主动搭话（主动搭话全是本地台词库） |
| 小本子错过 10 分钟不补 | 代码无此判断，过期到点便签会在下次启动后仍触发 |
| 声音/窗口/音乐等 M0–M5 细节大量“演出窗/跨淡/关键姿势对齐” | 当前实现是双 video 硬切；无演出窗、无交叉淡入、无动画转场 |
| `README.md` 称当前进度 M5.2.1 完成 | 实际为 0.2.0 重写；docs 描述的是旧 0.1.0 → `backup\before-nightshift` 与 `release\FemmeSoule` |

> 旧文档并非全错，**M0 素材管线**相关的物理事实（54 clip、709 语音、1444 台词、口型坐标等）与磁盘资产基本对得上；但一切**功能/UI/交互描述**都已不可靠，必须以 `app\` 代码为准。

### 1.7 残留 / 死代码 / 缺陷清单

- `D:\FemmeSoule\backup\before-nightshift\`、`D:\FemmeSoule\release\FemmeSoule\`：旧 0.1.0 整套源码/打包，与当前并存，易混淆。
- `D:\FemmeSoule\app\renderer\style.css`（1527 行）：未被引用，纯遗留。
- `D:\FemmeSoule\app\assets\ui\`（34 文件）、`ui3\`（28）、`ui4\`（32）、`se\`（5）、`drinks.json`：当前代码零引用，属旧版/素材管线遗留。
- `D:\FemmeSoule\app\assets\m3\` 共 **294 文件**：仅 `cg\` 的 8 张封面 + `cg_19.png` 兜底、`achievements\` 的 6 张配对图、`ui\item_stuffed_bunny.png` 被引用；其余 `cards/coin/endingcg/endingclips/endings/fam_rules/specialcg/ui` 与全部 `m3\*.json` 均未被代码引用。
- `preload.js:4` 的 `nudge` 路由在主进程 `main.js:241-304` 中没有对应分支（死 IPC）。
- `panel.js:9` 的 `titles.ai` 无处理函数（潜在崩溃点）。
- `package.json:9-11`：`test` 指向 `tests/*.test.js`，`test:desktop` 指向 `tests/desktop.cjs`，均不存在，仅 `tests/look.cjs` 存在。
- `app\tests\look.cjs` 是截图脚本，不是断言测试；无单元测试覆盖 `store/lines/time/ai`。
- `stage.js:195/255`：`setSleep(false)` 固定回到 `STANDBY_A_TYPEA_01`，不恢复睡前姿势。
- `lines.js:46`：是否用官方语音是 `Math.random()<.64` 随机；同一本地事件可能在官方语音与手写文案之间跳。
- `main.js:105` 处 `win.pet('sleep',false)` 唤醒后立即 `sendLine`，与 `stage.setSleep(false)` 的 01 待机存在硬切。
- 所有窗口操作/主进程轮询频率：光标 52ms、前台 450ms、拖动 16ms；无事件驱动的前台窗口 hook。

---

## 2. 2D 表现、语音口型与桌面交互现状诊断

### 2.1 角色是怎么渲染的

**结论：不是 Q 版、不是序列帧/Canvas/Sprite Sheet，而是官方游戏预渲染视频的透明 MP4→VP9 WebM 抠像片段，经双 `<video>` 换源播放。**

- 资源规格（`D:\FemmeSoule\app\assets\clips.json` + `assets\video\`）：
  - 54 个 clip，全部 24fps，**37 个 `inplace`（约 922×720）** + **17 个 `full`（1280×720）**；文件均为 VP9 WebM，`alpha_mode=1`（透明 alpha）。
  - `clips.json` 每个 clip 带：`file / mode / group / loop / fps / frames / duration / w/size / mask / mouth / action`。
  - 分组：idle 15、blink 2、bow 1、cheers 5、drink 7、puke 4、result 3、cutin 1、shuffle 1、idle_b 2、idle_c 6、suggest 3、win 1、yes 3。
  - 54 个 clip 全部有像素命中遮罩（`assets\mask\*.json`，网格 64×50，逐帧位图）；**11 个有 official 口型数据**（10 个 STANDBY_A_TYPEA + `CHEERS_A_TYPEA_Still`）。
  - `stage.crop = {x:384,y:43,w:1792,h:1398}`，`inplaceOut:[924,720]`，`fullOut:[1280,720]`。
- 渲染节点（`renderer\index.html:10-16`）：`#figure` 内两个并列 `<video muted playsinline preload="auto">` + `#fallback`（`m3\cg\cg_19.png`）+ `#mouth` 叠层 + `#dream`（睡觉 z）。
- 换源流程（`renderer\stage.js:62-98`）：
  1. `swap(id, loop, hold)` 选择非当前 channel 作为 `next`，设置 `src/loop` 并 `load()`；
  2. 等 `loadeddata`（≤2300ms）→ `play()`（与 550ms 超时竞争）→ 等 `requestVideoFrameCallback` 或 115ms；
  3. 等 mask JSON（首次经 IPC 读盘+base64 解码）；
  4. 把 `next.classList.add('front')`、旧 channel 移除 `.front` 并 `pause()`。
- 样式（`pet.css:7-11`）：`video { opacity:0 }`，`video.front { opacity:1 }`，**没有 transition/animation** → 换源是**瞬间硬切**，旧视频定格在中途帧，新视频从第 0 帧开始。
- 待机逻辑（`stage.js:104-126`）：
  - 首次延迟 7.6s，之后间隔 `(reduced?26s : music&&!focus?5s : 11s) × (0.7~1.7 随机)`；
  - 从 15 个 `STANDBY_A_TYPEA_XX` 里随机挑一个（避开上一个）；音频播放中 42% 概率插播 `STANDBY_A_TYPEB_02`（0.5s 循环，跳舞感），否则 28% 概率插播 `STANDBY_A_TYPEA_MABATAKI`（2s 眨眼）；
  - `reduced`（减少动态效果）时 `hold=true`：待机视频**暂停在第 0 帧**。
- 说话/动作流程（`stage.js:187-234`）：
  - 目标 clip = `sleeping ? CLOSE : line.action || STANDBY_A_TYPEA_<pose>`；`pose` 来自台词库或 AI 的 `emotion`（1/2/4/5/9/10）；
  - 若行带 `text`：计算时长 `max(2800, voice.dur*1000+480, min(17000, 1550+字数*108))`；显示气泡；有官方 voice 则 `new Audio()` 播放并 duck 音乐；每 42ms 画口型；等时长结束；
  - 无 `text`（点播动作）：等 `clip.duration*1000+560` 或循环动作 3600ms；
  - `finally`：`reset()`，若当前 clip 非循环/无口型/为 `action`，切回 `STANDBY_A_TYPEA_<prevPose>`；恢复 idle 状态。
- 动画动作库现状：
  - **可用但未接入 UI** 的动作：CHEERS*、DRINK*、PUKE*、WIN、YES*、RULE_CUTIN、SUGGEST*（仅 `SUGGEST_A_TYPEA` 在表情页）、RESULT_A_TYPEB_02（表情页）等；
  - 真正可由用户触发的 pose 只有 `pages.js:37-38` 的 21 个；`act('pose')` 仅允许 group ∈ `idle/blink/bow/suggest/result/shuffle/idle_b` 且 `mode=inplace`（`main.js:110-112`）。
- 面板/宠物视觉风格：气泡与底座是 **手写 CSS**（`pet.css:17-40`），不是官方九宫格贴图；面板是通用暗色圆角卡片（`panel.css`），与游戏哥特官方 UI 割裂。

### 2.2 语音播放与口型同步

- 语音库（`app\assets\voices.json`）：**709 条**（数组），其中 `dur>0` 699 条、有中文 `zh` 692 条、有日文 `ja` 699 条、有 `env` 699 条；分类：BATTLE 236 / BAR_TALK 200 / EVE 178 / BAR 33 / PAST 26 / SYS 20 / END 11 / EPILOGUE 5。每条字段：`id/cat/dur/file/zh/ja/en/env`。
- `env` 是口型能量曲线：**24Hz、取值 0–9 的整数数组**（与 24fps 口型表对应）。
- 当前实际可点的「留声册」只包含 **128 条精选**：`main.js:41` 把全部 709 给 `library()`，`lib\lines.js:33-57` 用 `lib\voices.json` 里 18 个分组 id 建索引，`catalogue.voices` 只返回 index 里的 128 条。18 组：greet/head/horn/face/ear/laugh/encourage/rest/curious/music/lore/idea/tease/win/focus/wake/bunny/chat/written 备用。
- 播放链路（`stage.js:187-222`、`sound.js`）：
  - 语音 `new Audio('../assets/'+voice.file)`，`audio.env = voice.env`；先 `sound.duck(true)`（音乐音量 ×0.28），开始 `play()`（与 900ms 超时竞争）；结束后 `use reset()` 里 `sound.duck(false)`。
  - 音量由 `cfg.muted || quietRoom ? 0 : cfg.volume` 决定；`quietRoom` 由主进程 `sense` + 当前 exe 类别（game/meeting/media/sensitive）决定。
- 口型（`stage.js:127-139, 216-220`）：
  - 前提：`meta().mouth` 存在且非睡眠、非 `reduced`；
  - 定时器 42ms（≈23.8Hz）；`intensity = speech ? speech.env[floor(max(0, currentTime-0.03)*24)] : 固定 15 元素伪数组按 78ms 循环`；
  - `intensity >= 4` 用 `mouth.large`（A2 贴图），`1–3` 用 `mouth.small`（A1），0 隐藏；
  - 位置：`left = m.x*100%`、`width/height = m.w/m.h*100%`、`top = m.offY[当前视频帧] ?? ...`（逐帧 Y 偏移，来自 `clips.json`）；
  - 当前视频帧 `frame()` = `floor(active.currentTime * fps)`（`stage.js:42`）。
- 关键限制：
  - **只有 11 个 clip 有口型**（10 个待机 + 1 个干杯 Still），其他动作没有口型；`perform()` 后若目标无口型会被切回待机（`stage.js:226`）。
  - **AI 回复没有语音**：`ai.js` 只返回 `{text,pose}`，永远走本地 `catalogue.reply('chat', response)` 的 `options.text` 分支；voice 为 undefined，口型靠 78ms 伪数组“空气口型”，时长按字数估算。
  - 官方语音 `66%` 概率优先、否则手写文案（`lines.js:46`）；同一事件可能一次播官方原声、一次只出字。
  - 无 TTS、无流式、无预录语气词、无语音打断（`reset()` 直接 pause 并清空 `src`）。
  - `speech?.ended` 判定在 `drawMouth` 中，但 `speech` 在 `reset` 时已置空；不影响主要流程，属细节。

### 2.3 桌面交互能力现状

| 能力 | 现状 | 证据/细节 |
|---|---|---|
| 透明/无边框/置顶/跳过任务栏 | ✅ | `windows.js:27-33`；置顶可关（`cfg.alwaysOnTop`） |
| 像素级点击穿透 | ✅ 基本可用 | 渲染层用当前帧 mask 判定 → `interactive(bool)` IPC → 主进程 `setIgnoreMouseEvents(true,{forward:true})`；52ms 光标轮询；450ms 校验 `WS_EX_TRANSPARENT(0x20)` 并自愈（`windows.js:70-92,226-229`） |
| 拖动 | ✅ 基础 | 16ms 轮询光标 + `setBounds` 刚性跟随；限制在工作区；松手底部 14px 贴底；无惯性/抛掷/边缘吸附/落地缓冲（`windows.js:114-139`） |
| 停靠 | ✅ 6 种 | left/center/right/free/windowTop/follow（`geometry.js:20-39`）；拖动后自动变 `free`；跟随/窗口上沿靠 450ms 轮询前台窗口矩形（`windows.js:220-224`），**无平滑插值**；DPI 用 `screenToDipRect` 换算 |
| 全屏自动收起 | ✅ | 前台窗口覆盖所在显示器 + 无标题栏/弹窗样式；2 次（≈0.9s）滞回；仅外部进程（`windows.js:200-213`） |
| 悬停 | ⚠️ 仅底座显隐 | 光标命中时 body 加 `.hover` → dock 出现；角色本身无任何悬停反馈/视线跟随 |
| 点击/双击/长按/连点 | ✅ | 分区 + 285ms 延迟判定双击；长按 520ms 摸头；见 §1.4A |
| 滚轮缩放 | ✅ | 仅命中区有效，±16px，48ms 防抖（`app.js:114-119`） |
| 右键 | ⚠️ 行为变了 | 命中角色直接 `open('home')`，不是上下文菜单 |
| 托盘 | ✅ | 左键显隐 + 17 项菜单（§1.4B） |
| 多显示器 | ✅ | `displayList()`、托盘「移到 显示器」、设置下拉（多屏时）、`adjustDisplays()` 重排（`windows.js:104-113`） |
| 前台类别感知 | ✅ 但仅类别 | 450ms 轮询前台 exe → `context.js` 分类；仅用于 `quietRoom` 与搭话选类；不读窗口标题、不记录历史、不发给 AI |
| 离开/回来 | ✅ | `powerMonitor.getSystemIdleTime()>=300s`；回来重置喝水/起身计时并可能问候；不会自动睡 |
| 锁屏/休眠 | ✅ | `powerMonitor` lock/suspend → `lock()` 隐藏；专注自动暂停/恢复（`main.js:224-238`） |
| 专注 | ✅ | 状态存 `data.focus`，底部进度条 + 徽标倒计时 + focus 页；每秒 `tick` 结算；`pending` 播报 |
| 便签/提醒 | ✅ | 最多 60 条、80 字、HH:MM、每天；经 `pending` 队列由 `background` 播报 |
| 生日 | ✅ | MM-DD，当天入 `pending` |
| 喝水/起身提醒 | ✅ | `cfg.water`/`cfg.stretch` 分钟；在座且空闲/非勿扰/非专注/无面板时播报；文案为本地固定句 |
| 兔子 | ✅ | `nextAside` 时 24% 概率；34s 自动消失；点击播台词并计印章 |
| 睡眠 | ✅ 手动 | 托盘/home 或点睡着的身子唤醒；睡眠时所有主动行为暂停 |
| 面板 | ⚠️ | 固定 408×600，贴宠物左右侧；失焦即关（除非 pin）；可拖动 nav/hero |
| 快捷键 | ❌ | 无全局热键；仅面板内 Esc |
| 开机自启 | ❌ | 无 |
| 通知系统 | ❌ | 无系统通知，全靠气泡 |
| 多宠/自主移动/碰撞/物理 | ❌ | 只有单实例、单角色、静态停靠 |

### 2.4 为什么视觉和交互「不够灵动」（根因清单）

1. **素材层不是 Q 版，且动作是“有限动画”**：官方 Fam 动画本身就是 pose-to-pose（待机 2 秒里约 6 个关键姿势），缩到 160–520px 高后在桌面上更显“跳帧”；当前没有专门为桌宠做的 Q 版循环（无独立头部/尾巴/身体微动层）。
2. **换源硬切**：`pet.css:9-11` video 只有 `opacity:0/1` 无过渡；`stage.js:89-97` 解码完成后直接切 `.front` 并 `pause()` 旧片 → 旧姿势定格→新片首帧，视觉上就是“啪”地跳一下；没有交叉淡化、没有关键姿势对齐、没有首尾过渡帧（对比白龙：每段补 4 帧入/8 帧出过渡）。
3. **待机节奏稀疏且随机**：11–18.7s 才换一次姿势，眨眼只在 28% 的切换点插入一个 2s 的 `MABATAKI` 完整片，不是自然随机眨眼；`reduced` 模式直接冻在第一帧。
4. **完全没有程序化次级运动**：无 squash/stretch、无拖拽倾斜/摆动、无呼吸缩放、无落地缓冲/弹跳、无头/角/尾巴/裙摆物理；拖动窗口只是刚性平移，松手无落地动画；拖动过程中也没有专属 drag 姿态（`clips.json` 中没有 drag 动作）。
5. **没有自主移动与桌面空间感**：不走路、不攀爬、不吸附窗口边缘、不跳到另一个窗口；`follow/windowTop` 只是 450ms 轮询后用 `setBounds` 瞬移到新坐标（`windows.js:220-224`），看起来滞后且“飘移”感强；没有速度/缓动/弹簧。
6. **交互反馈单薄**：hover 只让底座 dock 出现，角色本身无反应；点击只有 4 个 CSS 粒子 + 换一个 2s 待机 + 气泡；没有按压回弹音效（当前连点击音效都没有，`assets\se` 未用）、没有表情叠层。
7. **命中区域粗略**：`zone()` 用归一化方框（horn/head/ear/face/chat）再查 mask，只有五区，无尾巴/裙摆/酒杯等；复杂姿态下分区边缘会“猜重心”。
8. **口型维度低**：2 张 PNG（小/大）按 0–9 阈值二值切换，42ms 更新，只有 11 个 clip 带口型；AI 回复无语音，用固定伪节奏；说话必须切回待机动作，动作与说话互斥（`stage.js:195,226`）。
9. **UI 与美术脱节**：气泡/底座/面板均为 CSS 手绘的通用暗粉风格，没有用官方对话框/按钮/哥特边饰；面板与桌宠是两套视觉语言；没有页面转场、收起/展开动画（`hide()` 立即隐藏）。
10. **等待感与延迟**：光标 52ms 采样；hover 离开 340ms 才隐藏 dock；双击要等 285ms 才判定单击；全屏隐藏约 0.9s 滞回；跟随窗口最长 450ms 延迟；换片还要等 `loadeddata`+rAF（最坏 2300+115ms），慢盘时会觉得“卡半拍”。
11. **面板失焦即关**：默认 `pin=false`，点宠物或别处面板就消失，连续操作有割裂感。
12. **状态触达面小**：会议/游戏静音只“闭嘴”，宠物姿态/表情不变；专注只有进度条；通知全靠头顶气泡（不显眼、会自动分页）。

### 2.5 参考桌宠里值得直接抄的点（详见 §4）

- 双缓冲 **blob 预取 + 首帧就绪才换源**（`dsh-pet` `animation.ts`）→ 比当前直接改 `src` 更稳。
- **统一动画池 + 权重随机链 + 事件池**（idle/turn/drag/clicks/impacts/moves/work/sleep/click 回应）。
- **拖拽弹簧 + 甩抛物理 + 落地挤压 + 倾斜**（`dsh-pet` physics，白龙 drag/landing）。
- **走位由视频时间驱动**（lead/tail 秒数，rAF 平移），非纯切换。
- **视频首尾过渡帧/统一待机基准**（白龙：4 帧入 + 8 帧出、固定 720 画布、渲染校准烘焙）。
- **按智能体/工具状态切换动作 + 文本气泡**（`dsh-pet` workStatus 6 档；白龙 work01–05）。
- **点击音效、多宠、吃白饭 HTML 物理小游戏**（dsh-pet）。
- **连续形变动效、DPI 对齐、全屏让位**（白龙增强版）。

---

## 3. 原作设定图、四视图与音频参考素材定位

### 3.1 官方设定集（提取页，最直接给 Google Flow 做画风参考）

**外部原始 PDF（仍在本机，只读参考）**：
`D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\Drunken_Goddess_Reflux_DigitalArtbook.pdf`
- 203,943,961 字节，66 页，3840×2160/页，无文本层（来源见 `D:\FemmeSoule\research\lore\sources.md`）。
- 同目录 `GIF\` 73 个、`Illust\Achievement` 35、`Item` 41、`Material` 4、`Other` 23。

**工作区已导出 27 页（全部 1600×900 PNG，RGB 8-bit，位于 `D:\FemmeSoule\research\lore\pdf_pages\`）**：

| 文件（绝对路径） | 内容 | 建议用途 |
|---|---|---|
| `D:\FemmeSoule\research\lore\pdf_pages\p02_design_threeview.png` | **设定三视图/四视图页：正面全身、侧面全身、披风背面、4 个头部表情（张嘴笑/坏笑/闭眼大喊/平淡）** | Q 版角色比例、双角/异色瞳/尾/服装还原的第一参考 |
| `D:\FemmeSoule\research\lore\pdf_pages\p03_outfit_parts.png` | 服装分解：上衣、裙、领结、铃铛、手套（含掌心眼嘴）、过膝袜、三只魔眼 | 服饰细节与配色 |
| `D:\FemmeSoule\research\lore\pdf_pages\p04_face_parts.png` | **Q 版大头脸设定 + 表情零件线稿**（睡眼、张嘴、闭眼线、耳、腿/尾） | 做 Q 版小人最贴近官方“Q 感”的参考 |
| `D:\FemmeSoule\research\lore\pdf_pages\p05_prototype_a.png` | 早期原型 A（红黑白 5 套方案） | 设计演变参考，不建议作为成品画风 |
| `D:\FemmeSoule\research\lore\pdf_pages\p06_prototype_b.png` | 早期原型 B | 同上 |
| `D:\FemmeSoule\research\lore\pdf_pages\p07_prototype_c.png` | 早期原型 C | 同上 |
| `p01_cover.png` | 封面 | 宣传/视觉基调 |
| `p09_equipment_bottle_axe.png` | 酒瓶道具设计 | 道具参考 |
| `p10_mascot_creatures.png` | 吉祥物/小生物 | 兔子/吉祥物参考 |
| `p30_still_laugh.png`、`p32_still_soul_orb.png`、`p36_still_gesture.png`、`p38_still_crucifixion.png`、`p39_still_crucifixion_compare.png`、`p41_still_hands.png` | 剧情 Still 与手部/灵魂/十字架设定 | 特殊 CG/演出参考（注意成人/猎奇分级） |
| `p43_bar_map.png`、`p44_bar_bg_mono.png`、`p45_bar_bg_color.png` | 吧台平面图/黑白/彩色背景 | 场景还原 |
| `p46_keys_rose_bunny.png` | 钥匙/玫瑰/兔子 | 道具 |
| `p48_bottles_2.png`、`p49_cards_1.png` | 酒瓶与技能卡 | 道具 |
| `p56_wishlist_500k_1m.png`、`p57_crossover_yunyun.png`、`p59_dark_hand.png`、`p62_cg_black_white.png`、`p64_cg_cyan.png`、`p66_credits.png` | 贺图/联动/暗手/黑白与青色 CG/制作人员 | 彩蛋参考 |

### 3.2 透明全身立绘原图（**立绘**）

| 文件（绝对路径） | 格式/尺寸 | 说明 |
|---|---|---|
| `D:\FemmeSoule\export\FemmeSoule\sprites\Texture\T_FAM_STAND\T_FAM_STAND1_I_TYPEA.png` | PNG RGBA 8-bit，**2220×4312**，858,104B | 官方透明全身立绘 1（正面站姿，alpha） |
| `D:\FemmeSoule\export\FemmeSoule\sprites\Texture\T_FAM_STAND\T_FAM_STAND2_I_TYPEA.png` | PNG RGBA 8-bit，**2220×4312**，855,330B | 官方透明全身立绘 2（alpha） |

> 另有 6 张游戏画面单帧缩略图 1280×720 在 `D:\FemmeSoule\research\_scratch\FemmeSoule_*.png`（Standby_A01 / Cheers_A / Drink_A1 / ProposalAccepted_A / Puke_03 / Result_A1），可作姿势速览。

### 3.3 表情/口型图集

- 口型贴图 24 张 PNG：`D:\FemmeSoule\export\FemmeSoule\sprites\Mouth\T_FamMouth_*.png`（与 `D:\FemmeSoule\app\assets\mouth\` 相同，116×44 起，最大 196×160）；`D:\FemmeSoule\export\FemmeSoule\asset_map\mouth_table.json`（15KB，4K 画布坐标 + 逐帧 Y 偏移）。
- 表情参考：`p02_design_threeview.png` 的 4 个头部表情 + `p04_face_parts.png` 的 Q 版脸与零件；`research\assets\preview\mouth_atlas.png`（1460×680）、`mouth_overlay_demo.png`（1300×550）为对齐验证图。
- 待机/表情动作（视频，非图片）：15 个 `STANDBY_A_TYPEA_01..15` + `MABATAKI` + `TYPEB_02`，位于 `D:\FemmeSoule\app\assets\video\inplace\`；原始绿幕 mp4 在 `D:\FemmeSoule\export\FemmeSoule\movies\Content\Bacchus\Movie\Fam\`。

### 3.4 动作原始素材与序列帧

- 原始 MP4（85 个）：
  - `D:\FemmeSoule\export\FemmeSoule\movies\Content\Bacchus\Movie\Fam\` 54 个 H.264 2560×1440 24fps 绿幕（**角色动作**）
  - `...\Event\` 14 个 1920×1080 特殊 CG/过场（`T_SPECIALART_000/010/020/030`、`T_PRERENDER_*`、`T_EVENT_*`）
  - `...\Player\` 14 个 1920×1080 第一人称手部动画（铃/硬币/冰锤/冰锥/打火机/祈祷/双持/兴奋剂/重置/呕血/PukeyKiss 等）
  - `...\Logo\` 3 个 OP
- 透明序列帧（flipbook）：`D:\FemmeSoule\export\FemmeSoule\sprites\Texture\` 共 160 张 PNG（29 组：CHEERS_A_TYPEA、STAND、WIN_A_TYPEA FRONT/BACK、PUKE_A_01/02 FRONT/BACK、RESULT_A_*、STANDBY_A_TYPEC_02、TRICK 各型等），1920×1080 或 2220×4312。
- 关键帧/对比联系表：`D:\FemmeSoule\research\assets\contactsheets\*.png`（14 张，如 `mp4_fam_1.png` 1342×2000、`gif_standby_1.png` 1430×1906、`gif_detail_cheers.png` 2430×660）。
- 抠像/透明验证图：`D:\FemmeSoule\research\assets\preview\chromakey_test.png`、`flipbook_vs_gif_composite.png`、`sprites_overview.png`。

### 3.5 场景/UI/道具贴图

- `D:\FemmeSoule\export\FemmeSoule\art\`（343 张 PNG，见 `_textures_manifest.csv`）：
  - `bar_env\` 136 张吧台/场景贴图（C 颜色/N 法线）
  - `bar_props_art\` 122 张：12 瓶酒（`T_BOTTLE_I_*`）、技能卡（`T_CARD_I_*` ×4 级）、钥匙、硬币翻转帧、酒杯序列帧、规则图标
  - `ui_gui_atlas\` 29 张：官方对话框（`Bacchus_GUI_01_DaialogueBASE-01_DialogueBox.png` 1970×660）、按钮三态、金币、棋盘样式
  - `ui_common\` 33、`ui_ending_title\` 11（`T_ENDING_000..100.png` 1708×960）、`ui_drunk\` 6、`ui_drunk2\` 29、`ui_main\` 5、`drunk_ui\` 1、`endingcg_raw\` 51
- 运行时相关（当前 app 用到的一小部分）：`D:\FemmeSoule\app\assets\m3\cg\` 24 张（`cg_01..24`，18 张 jpg + 19/20 png，含头像封面用 10/13 等）、`m3\achievements\` 35 张、`m3\ui\item_stuffed_bunny.png`。

### 3.6 语音参考素材

**根目录参考/生成语音（最可能用于给主指挥做声线参考）**：

| 文件（绝对路径） | 格式 | 时长 | 参数 |
|---|---|---:|---|
| `D:\FemmeSoule\femme_reference.mp3` | MP3 | **9.654s** | 24kHz 单声道，~64.5kbps，77,805B |
| `D:\FemmeSoule\Femme_想你_日语.wav` | WAV PCM s16le | **4.207s** | 24kHz 单声道，201,974B |
| `D:\FemmeSoule\Femme_温柔撒娇_日语.wav` | WAV PCM s16le | **16.141s** | 24kHz 单声道，774,794B |
| `D:\FemmeSoule\Femme_自然撒娇_日语.wav` | WAV PCM s16le | **14.497s** | 24kHz 单声道，695,916B |

**游戏原始语音库**：
- `D:\FemmeSoule\export\FemmeSoule\voice_wav\` 共 709 个 WAV（48kHz 单声道 PCM s16le），按 8 类子目录：`BAR` 33 / `BAR_TALK` 200 / `BATTLE` 236 / `END` 11 / `EPILOGUE` 5 / `EVE` 178 / `PAST` 26 / `SYS` 20；另有 `_manifest.csv`（含时长/字节/校验）。
- `D:\FemmeSoule\export\FemmeSoule\voice_raw\`：2841 个拆包原始文件（中间产物）。
- 对白文本：`D:\FemmeSoule\export\FemmeSoule\text\` 22 个 CSV（日中英）；`D:\FemmeSoule\export\FemmeSoule\asset_map\voice_text.csv`（143KB）、`voices.csv`（60KB）。
- 运行时 Opus 语音：`D:\FemmeSoule\app\assets\voice\` 709 个 `.ogg`（21.9MB），`D:\FemmeSoule\app\assets\voices.json`（363KB，含 `env` 口型曲线）。

> 画风建议：给 Google Flow/生图模型做 Q 版基准图时，优先喂 `p02_design_threeview.png` + `p04_face_parts.png` + `T_FAM_STAND1_I_TYPEA.png`（高分辨率干净立绘）三张，再配 `p03_outfit_parts.png` 的服饰细节；原型页（p05–p07）仅是旧方案，画风偏离，不建议混入参考。

---

## 4. 本机参考桌宠只读调研 + 本机 CLI 环境探测

> 以下只读观察，**未修改任何 `D:\FemmeSoule` 以外文件，未读取任何凭据/密钥文件**（`~/.dsh/.credentials.yaml`、`~/.codex/auth.json`、`~/.codex/config.toml` 等均未读取内容）。

### 4.1 `dsh-pet`（DeepSeek Harness 插件）

**位置与组成**
- 插件源码/构建包：`C:\Users\ASUS\.dsh\profiles\desktop\node_modules\dsh-pet\`（**v0.4.14**，TypeScript 源码在 `src\`，构建产物在 `lib\`，桌面辅助在 `runtime\electron-helper\`）。
- 用户配置：`C:\Users\ASUS\.dsh\dsh-pet\main-config.jsonc`（当前 1 只宠物 `main`「蓝毛小女仆」，`size:462`，`balanceEnabled/whisperEnabled/workStatusEnabled:true`，`fixedEnabled:false`，`display:"desktop"`，`corner:"top-right"`，`marginX:24, marginY:100`）。
- 运行数据：`C:\Users\ASUS\.dsh\dsh-pet\memory.json`、`logs.txt`；桌面 helper 的 Electron userData：`C:\Users\ASUS\AppData\Roaming\dsh-pet-electron-helper\`。
- 另有独立 CLI：`package.json` 的 `bin.dsh-pet-standalone -> lib/standalone.js`（未在 PATH）。

**渲染方式（核心亮点）**
- **105+ 段透明 VP9 WebM**：`assets\webm\` 共 **115 个 .webm，合计 55.5MB**，规格 **640×360、24fps、VP9（alpha）**；另 `assets\pic` 8 张、`memes` 27 张、`sound\click-duck.wav`、字体 1 个。
- **双 `<video>` A/B 缓冲**（`src\client\pet\animation\animation.ts`）：`fetch + blob` 一次拉全文件避免流媒体卡顿；`loadeddata` 后才切 `.is-front`；换下台暂停并清 `onended/onerror`；镜像用 `transform: scaleX(-1)`；播放结束由 `decideEndedCue` 决定下一段（工作状态档内轮换/续播/回随机链）。
- 姿势与运动（`src\client\pet\motion\`）：
  - `walk.ts`：自主走位不是换位置，而是**按走路视频的 `currentTime`** 在 `leadSec/tailSec` 之间用 rAF 插值 `left/top`，走完提交归一化坐标；
  - `squash.ts`：落地/冲击 Q 弹挤压（squashScale，尊重 `prefers-reduced-motion`）；
  - `drag.ts`/`flight.ts`/`drag-follow.ts`/`drag-release.ts`/`tilt.ts`/`touch-press.ts`：弹簧跟手拖拽、甩抛速度采样、重力/碰撞/反弹、飞行倾斜；
  - `pet-collision.ts`：多宠碰撞（质量 ∝ size²）。
- 动作池（`assets\config.jsonc`）：
  - `idle`（待机呼吸休闲）、`turn`（东张西望）、`drag`（被鼠标拖拽悬空反馈）、`clicks` 5 个（开心跃动/害羞惊讶/傲娇生气/挠痒咯咯笑/元气挥手）、`impacts`（碰撞回应-眩晕扶额）、`moves` 3 个（螃蟹走路、原地漂浮踏步、原地左转奔跑，含距离/首尾静止秒数）；
  - 随机分类权重：小动作 20（18 个）、玩耍 20（27 个）、吃什么 16（12 个，含吃白饭/吃 Token）、时节 14（21 个）、文字 10（2 个）；顶层 idle 10 / turn 5 / move 5；
  - 事件池：`balance` 6 档（余额 0–100% 分档动画）、`whisper` 3 个碎碎念、`workStatus` 6 档（thinking/working/result/waiting/success/error）、`sleep` 套（start/loop/end 各随机）、`baifan`（5 段：跑向底部/侧跑/等开饭/碗饭/饭团）。
- 物理（`physics`）：`gravity:1400`、`restitution:0.78`、`groundFriction:2.5`、`ceilingBounce`、`throwPower`、`petCollision`、`dragSpring`、`flightTilt`、`hapticEnabled`、`impactAnimEnabled`、`tiltGravity`（手机）、`shakeThrow`（摇一摇抛）。
- 桌面形态（`runtime\electron-helper`）：Electron 透明窗 + 托盘 + 多显示器/DPI + 任务栏/置顶 watchdog + pointer-target 命中 + `main\windows.js` 每宠物一窗；`display` 可选 `web`（DSH 页面 overlay）/`desktop`（仅桌面透明窗）/`both`/`none`。
- 小玩法「吃白饭」（`src\client\baifan\`）：DOM `<img>` 米饭掉落 + rAF 物理 + 分数气泡 + WebM 演出状态机（跑向底部→期待→追饭→吃）；不是 Canvas 绘图。

**互动与大模型/智能体联动**
- **工作状态联动**（宿主 `src\host\plugin\session-watch.ts`、`work-status.ts`）：监听 DSH `session/event`：`turn/start`、`tool/call`、`tool/result`、`approval/asked`、`turn/end (completed/error/max-tokens)`、`agent/error`；映射 6 档 `workStatus` + 气泡文案（每档多句随机）；显示工具具体任务摘要（`tool-detail`）；通知/待办/审批等待也走同一状态总线。
- **碎碎念**：按 `eventsRefreshSec.whisper`（默认 300s）调用当前模型生成一句 20 字内人设台词，可选随机表情包配图；`sleepTalk` 60s 说梦话；入睡/醒来台词可配。
- **对话**：右键「对话」/ 聊天面板；记忆轮数默认 10（`chatMemoryRounds`），`memory.json` 全量保存；长期记忆可切换 `native` / 第三方 provider（PowerContext）；`chatAnimationEnabled` 允许模型从可表演动作清单里挑一个当场演；`chatImageEnabled` 允许模型选表情包；`voiceEnabled` 走 edge-tts（`zh-CN-XiaoyiNeural` 默认）；有语音输入 provider。
- **余额/环境/音效**：余额按已用百分比驱动 6 档余额动画 + 气泡；点击音效 `click-duck.wav`；`balanceProvider` 可切换。
- **菜单/设置**：一级右键菜单可自定义（anim/meme/display/more/balance-list 等），设置页分卡片（外观字体、物理、动作、语音、对话模型、长期记忆、通知、快捷方式、位置、多宠）。

### 4.2 白龙桌宠（原版 v0.5.1 + 本地增强版 v0.7.2）

**两套安装位置**
1. 原版/增强启动入口：`C:\Users\ASUS\AppData\Local\Programs\BailongCodexChat\`（`BailongChat.exe` + `BailongChat.cs` 16KB 启动器；`BailongPet-0.5.1\BailongPet\` 为 PySide6/PyInstaller 打包的 0.5.1 原版，`BailongPet.exe` 3.4MB，内含 `_internal`、`outputs\白龙桌宠素材\透明WebM`）。
2. 增强版安装目录：`C:\Users\ASUS\AppData\Local\Programs\BailongEnhanced\versions\0.7.2-20261214-205023\`（`BailongEnhanced.exe` 5.2MB + 大量中文说明 txt + `payload-manifest.json` + `outputs` + `app`）；公共素材缓存 `C:\Users\ASUS\AppData\Local\Programs\BailongEnhanced\shared-assets\`（26 个内容哈希 `.webp`）；用户数据：`C:\Users\ASUS\AppData\Local\BailongEnhanced\`。
- 桌面两个快捷方式都指向 `BailongChat.exe`（「白龙桌宠增强版」与「白龙桌宠增强版-本地聊天」）。
- 技术栈：Python 3.13 + PySide6 6.9.2（Qt 透明窗/QPainter/QPixmap）+ Pillow + psutil + PyInstaller；`outputs` 里还带了 `tools\ffmpeg.exe`（WebM 导入转换用）。未见可编辑 Python 源码（只有 exe，源码未随包分发；增强版说明 txt 与 `原始动作逻辑与质量基准.txt` 描述了内部模块名 `pet.py/enhanced.py/desktop.py/stream_player.py`）。

**渲染方式**
- **v0.5.1 原版**：**35 段透明 WebM**（`BailongPet\outputs\白龙桌宠素材\透明WebM\`，**720×720、24fps、VP9**），清单 `素材清单.json` 定义每段 `durationMs / renderScale / renderOffset / renderAnchor:"bottom-center" / playbackFile`。
- **增强版 v0.7.x**：改为 **animated transparent WebP 逐帧流播放**（`outputs\白龙桌宠素材\*.webp` + `quality-v1/v2/v3\*.webp`，`webp_anim`，**720×720、24fps、ARGB**，如 `quality-v3\17.webp` 139 帧、50MB；`quality-v2` 11 段/446MB、`quality-v3` 10 段/484MB）。`StreamPlayer` 后台线程读 WebP 帧，**最多 6 帧缓冲 + 至多 20 个首帧缓存**，主线程 `QPixmap` 绘制；不常驻全部帧。
- **首尾过渡帧**：每段普通动作在原帧前后补 **4 帧入场 + 8 帧（约 333ms）退场**，末帧精确落回统一主待机基准（预乘 Alpha 双向运动估计变形）；主待机 104 帧/4333ms，普通动作 108 帧/4500ms，落地 56 帧/2333ms，拖拽 102 帧/4250ms。
- **固定画布**：720×720 统一基准地面与角色尺度；`renderScale/renderOffset` 的固定相机校准在增强版里**烘焙进画布**（播放时 `renderScale=1`），避免低分辨率二次缩放；放大/DPI 变化时按物理像素重开读取并保留帧进度。
- **画质处理**：清理橄榄色边缘污染与漂浮碎点（保护灯泡/彩纸/问号等独立特效）、透明像素 RGB 归零、发丝/翼缘软边保留、只在绘画内部做轻度线条反差恢复（Alpha 不锐化）；不改角色比例与动作帧序。

**动作/交互设计**
- 原版动作池：`idle` 主待机（呼吸、眨眼、轻衣发/翼尾随动）、`idle2` 第二待机、5 个新增待机单次动作（翻绘本/贴枕头/玩掌机/贴尾巴 4–7s）、15 个表情变体（招呼/灵感/得意/贴贴/傲娇/小生气/困倦/偷吃/庆祝/比心/龙族契约/眷属印记/宝藏收藏/幼龙吐息/逆鳞信任）、`drag` 拖拽悬空循环、`landing` 落地 2s、`quota` 查额度、`work01–05`（收到任务/处理任务/整理归档/翻阅资料/放大镜）、`movement` 3 组共 6 方向（`move01left/right` 走 5s、`move02left/right` 跑 9–11s、`move03left/right` 飞 9.1s，带 `moveStartMs/moveStopMs/sourceFacing/movementAngleRange/movementSpeed` 驱动位移）。
- 增强版新增 5 段工作动作 + 5 段互动（偷吃/比心/龙族契约/宝藏收藏/逆鳞信任），工作动作不混入普通随机池。
- 交互：单击互动（版本不同：原版单击/双击查额度；增强版右键菜单更完整），拖拽可移动、**左右屏幕边缘吸边**（贴边只循环默认/idle2，单击展开、双击查额度）；拖动→抛→落地；无人互动 15 秒后随机待机/移动交替，动作完整播完；工作期间不自动触发新待机/移动；自动动作静音、主动点击有音效。
- 状态优先级（据增强说明）：`idle < turn/walk < variant < click/quota < task < landing < throw < drag`；用户主动动作可强制覆盖；任务完成用庆祝，拖拽/抛出时排队等安全边界补播。

**与大模型/Codex 联动**
- 不额外起模型任务地读取本机 Codex 公开记录：`Codex状态联动说明.txt` 描述监听本地 Codex 日志/任务进展、上下文压缩状态（经 Codex 桌面版本机通道）、`codex://threads/` 会话跳转。
- 工作动作映射：阅读/研究→翻资料；编辑/整理/压缩→文件动作；执行命令→敲电脑；检查/验证/失败排查→放大镜；新回合队列「收到任务」；完成→庆祝；等待输入/审批不持续工作动作；历史恢复/子会话不冒充新任务。
- 附加功能：额度进度条/圆环（6 项连接健康检查）、Token 今日 24 小时曲线/日报、重置公告、独立闲聊（自己的模型服务/密钥、流式聊天记录）、本地 Windows 加密密钥（不随包迁移）。
- 动画状态与面板 UI：进行中三圆旋转扩张动画（16×16，2.4s闭环/3.6s一圈）；面板/胶囊/详情/聊天/设置**同一主体连续形变**（参考 WWDC23 连续容器动效），窗口回弹过渡、缩放物理像素对齐；Firefox/全屏视频让位隐藏；托盘兜底恢复。

### 4.3 两个参考桌宠与当前项目的差距一览

| 维度 | FemmeSoule 0.2.0 现状 | dsh-pet | 白龙 0.7.2 增强版 |
|---|---|---|---|
| 动画格式 | VP9 透明 WebM（54） | VP9 透明 WebM（115，640×360） | animated WebP（720×720，约 25 段+） |
| 换源/加载 | 双 video 直接改 src，loadeddata+play+rAF | 双 video + **fetch blob 全量预取** | 后台线程流式读 WebP，6 帧缓冲/首帧缓存 |
| 切换观感 | 硬切、无过渡帧 | 播完按链路选下一段；切换同 wait 首帧 | **首尾 4/8 帧过渡**，统一待机基准 |
| 次级运动 | 无 | Q 弹挤压、飞行倾斜、弹簧、碰撞 | 首尾衔接、拖拽/落地、边缘吸附 |
| 物理/拖拽 | 16ms 刚性跟随、贴底 | 过阻尼弹簧、抛掷重力/反弹/摩擦/互撞 | 拖拽悬空循环 + 落地缓冲 + 吸边 |
| 自主移动 | 无（只静态停靠） | 3 种走位由视频时间驱动 + 转向 | 走/跑/飞 6 方向 + 移动窗口/吸边 |
| 点击/互动 | 5 区 + 气泡/粒子 | 5 种点击回应池 + 音效 + 拖拽反应 | 单击互动、双击额度、手动动作菜单 |
| 状态联动 | 仅静音/搭话类别选择 | DSH 事件 → 6 档工作动画+文案；余额分档；待办/审批通知 | Codex 任务进度 → 5 工作动作；额度/Token/会话链接；连续形变 UI |
| 对话/语音 | DeepSeek 文本 + emotion；无语音 | 碎碎念/聊天/记忆/表情包/动作标记/edge-tts/语音输入 | 独立闲聊配置；流式；本地加密 |
| 角色形态 | 游戏原比例立绘裁剪 | Q 版蓝发女仆（WebM） | Q 版白龙娘（WebP） |
| 设置/入口 | 单页长滚动、入口少 | 多卡片设置、右键菜单自定义、多宠 | 设置分区+草稿+未保存计数，右键/托盘/设置齐全 |

### 4.4 本机 CLI 环境探测结果（只读）

| 命令 | 路径 | 版本/状态 | 非交互调用方式（据 `--help`） |
|---|---|---|---|
| `codex` | **不在 PATH**；实际二进制 `C:\Users\ASUS\AppData\Local\OpenAI\Codex\bin\5449c1f0f26f1f98\codex.exe` | `codex-cli 0.167.0-alpha.3.2` | `codex exec <prompt>`（别名 `codex e`）；`codex review`；交互式 `codex [PROMPT]`。注意需自行加 PATH 或写全路径 |
| `dsh` | `C:\Users\ASUS\AppData\Roaming\npm\dsh.ps1` → `@deepseek-ai/dsh` | `0.1.5-rc.1` | `dsh --profile headless "<task>"`（帮助示例；**本机未安装 headless profile**，现有 profile：`desktop`/`acp`/`web`/`dsh-tui`）；`dsh --profile web ...`；`dsh plugin ...`；`dsh --dump-config` |
| `claude` | `C:\Users\ASUS\AppData\Roaming\npm\claude.ps1` | `2.1.337 (Claude Code)` | `claude -p "prompt"` / `--print` 非交互输出；支持 `--bg` 后台、`--agents`、`--allowedTools` 等（见 `claude --help`） |
| `agy` | `C:\Users\ASUS\AppData\Local\agy\bin\agy.exe`（约 318MB） | 无版本信息；`agy --help` 退出码 1 且无输出 | **未能确认可用 CLI 参数**，更像桌面程序/打包壳；Antigravity 桌面快捷方式指向 `C:\Users\ASUS\AppData\Local\Programs\antigravity\Antigravity.exe` |
| `gemini` | **未找到**（PATH 与 npm 全局均无） | — | — |
| `antigravity` / `ag` | 未找到 | — | — |
| `node` | `D:\node.exe` | v24.21.0 | — |
| `npm` | `D:\npm.ps1` | — | 全局包：@anthropic-ai、@deepseek-ai、@deepseek-harness-tui、agent-desktop、pnpm |
| `python` | WindowsApps 占位（`C:\Users\ASUS\AppData\Local\Microsoft\WindowsApps\python.exe`） | 未验证 | 可能为 Store 别名，调用前先 `python --version` 确认 |
| `ffmpeg` / `ffprobe` | `C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\` | 9.1 full build | 可用（本次用于探测媒体规格） |
| `dsh-pet-standalone` | 未在 PATH；包内有 `lib\standalone.js` | dsh-pet 0.4.14 | 若需可用 `node <上述插件路径>\lib\standalone.js` |

> 未读取 `~/.dsh/.credentials.yaml`、`~/.codex/auth.json`、`~/.codex/config.toml`、`~/.claude.json` 等任何凭据文件；对 `~/.dsh/dsh-pet/main-config.jsonc` 只读取了宠物外观/开关配置（无密钥）。

---

## 5. 对 M6 的初步建议（按收益排序，供主指挥排期）

1. **先把“入口收敛”列成清单**：合并静音/音乐/勿扰/隐藏的重复入口；把右键菜单恢复为就地菜单（或明确保留“右键=面板”但给 dock 加设置直达）；给 API Key、小本子、专注自定义、留声册、翻翻乐加一级入口或快捷键。
2. **Q 版素材替换**：以 `p02/p04/T_FAM_STAND` 为参考，用 Google Flow 生成 Q 版待机循环、点击回应 5 连、拖拽悬空、落地、走/跑/飞、工作/倾听/打盹等新动作集（固定 720 或 640×360 画布、透明背景、首尾对齐并预留过渡帧）。
3. **播放层升级**（可照 `dsh-pet` + 白龙）：统一动作池与权重链；A/B 预取 + 首帧就绪换源；首尾过渡/交叉淡化；拖拽弹簧与抛掷物理；落地挤压；走位由视频时间驱动；边缘吸附；点击音效。
4. **口型/语音升级**：给新 Q 版待机集补口型或改为口型帧序列/遮罩驱动；为 AI 回复接入 TTS（通用声线，**不用官方语音训练**）；加逐字气泡与语音打断；保留官方原声作为动作配音。
5. **状态联动**：把当前 `workStatus`-style 事件层接到 DSH/Codex（思考/执行/等待/完成/出错/额度）驱动姿态+气泡；保留现有本地专注/便签/提醒，但补上打开入口与可见反馈。
6. **清理**：归档/移除 `style.css`、旧 `backup/`、旧 `release/FemmeSoule`、未用 `assets/ui*`/`se`/`m3` 大部，更新或删除旧 `docs/` 说明，修复 `package.json` 测试脚本与 `nudge`/`ai` 死路由。

---

## 6. 关键证据行号索引（当前代码）

- 入口/分区/点击：`app\renderer\app.js:38-50`（zone）、`69-91`（end 点击/双击/长按/连点）、`92-108`（pointerdown/move）、`109-119`（右键/滚轮）、`120-127`（dock）、`136-144`（事件）。
- 换源/待机/口型：`app\renderer\stage.js:42`（frame）、`43-49`（hit mask）、`62-98`（swap）、`104-126`（startIdle）、`127-139`（drawMouth）、`187-234`（perform）、`249-265`（setSleep/init）。
- 主进程：`app\main.js:52-63`（state/changed）、`73-85`（patch）、`86-122`（sendLine/act）、`123-166`（focus/notes/chat）、`167-238`（visibility/background/锁）、`241-304`（IPC desk）、`323-329`（tray/timer/testing）。
- 窗口/停靠/穿透：`app\lib\windows.js:26-59`（create）、`70-92`（hit/cursor）、`114-139`（drag）、`162-185`（panel）、`200-230`（watch 全屏/跟随/类别/穿透校验）。
- 托盘：`app\lib\tray.js:4-45`。
- 面板/设置：`app\renderer\panel.js:9-10`（页面表）、`35-59`（home）、`60-124`（focus/music/chat/render）、`172-198`（click）；`app\renderer\pages.js:3-35`（journal）、`37-68`（library/poses/art/stamps）、`70-113`（matchGame）、`115-181`（options）。
- 资产：`app\assets\clips.json`（54 clip 元数据）、`app\assets\voices.json`（709 条）、`app\lib\voices.json`（128 精选 18 组）、`app\assets\music.json`（22 首）。

*（报告完）*
