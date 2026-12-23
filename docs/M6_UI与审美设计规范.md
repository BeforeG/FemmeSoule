# M6 UI 与审美设计规范（群魔殿吧台 · v1）

> 作者：Opus（审美与交互架构）　日期：2026-12-23
> 读者：Astra（前端落地）、Carbon（主指挥）、大肥鱼（素材与核对）
> 依据：[M6_Phase1_调研盘点.md](file:///D:/FemmeSoule/docs/M6_Phase1_调研盘点.md) §1.4/§1.5/§2.4/§3.5；当前源码 [index.html](file:///D:/FemmeSoule/app/renderer/index.html)、[pet.css](file:///D:/FemmeSoule/app/renderer/pet.css)、[panel.html](file:///D:/FemmeSoule/app/renderer/panel.html)、[panel.css](file:///D:/FemmeSoule/app/renderer/panel.css)、[geometry.js](file:///D:/FemmeSoule/app/lib/geometry.js)；官方设定 p01/p02/p45；官方 GUI 贴图 `export\FemmeSoule\art\ui_gui_atlas\`、`ui_common\`。
> 本文所有数值都可以直接写进代码。"P0/P1/P2" 是落地优先级（见 §9）。

---

## 0. 气质定调：从“暗色圆角卡片”到“群魔殿吧台”

### 0.1 从原作里提取的 6 个视觉母题（后面所有组件只能从这里取材）

| # | 母题 | 原作出处 | 在 UI 里的用法 |
|---|---|---|---|
| M1 | **炭笔撕边纸板**：深炭灰烟雾纹理，边缘不规则撕裂，外沿一圈浅灰细边 | `DialogueBox.png`（1970×660）、`MessageObi.png` | 对话气泡、Toast 横带、抽屉底板 |
| M2 | **荧光洋红撕边胶带**：带毛边的品红色胶带条 | `Fam_Obi.png`（872×72） | 角色名签、当前 Tab 指示、强调标签 |
| M3 | **铁艺卷草框**：黑灰铸铁边框，两端是带刺卷草 | `FRAME_HEADING_SERIF.png`（1844×472） | 桌宠底座铭牌、面板标题装饰 |
| M4 | **十字瞳 ✚ / 十字缝线**：她左眼的黑底白十字；衣服上 `+—+—+` 的缝线；胸口与腰封的十字 | p01 封面、p02 三视图 | 菜单中心按钮、加载动效、分割线、开关滑块 |
| M5 | **酒柜霓虹**：紫黑场景里，酒柜透出洋红/紫粉色的光，壁灯是暖橙色 | p45 吧台彩图 | 面板背景的光晕、智能体工作时的辉光 |
| M6 | **骷髅与玫瑰徽**：画框底部中间的骷髅卷草徽章 | p02 底部徽章、p01 画框 | 空状态插画位、"关于"卡片、印章 |

**禁止**：通用圆角渐变卡片、大面积粉紫渐变、玻璃拟态和 iOS 毛玻璃、emoji 图标、纯圆角胶囊按钮（撕边或切角才是原作语言）。
**克制**：洋红色只用在强调处，**任一视口里洋红面积不超过 8%**。主体保持黑灰色调，粉色是头发的颜色，霓虹是酒柜漏出来的光。

### 0.2 三条设计原则

1. **就地、轻量、一步到位**：高频动作不离开桌宠本体（右键星盘 / 底座 / 快聊条）；进面板后，任何功能**最多点 1 次 Tab + 1 次控件**就能用。
2. **一个功能只有一个主入口**：桌宠本体最多给 1 个快捷入口，面板给 1 个主入口，托盘作为兜底。不再出现 4–6 处重复（§2.4 去重矩阵）。
3. **质感来自官方贴图 + 克制的动效**：装饰元素只取官方切图和十字母题；动效统一采用"弹簧 + 短时长"，在 `reduced` 模式下全部降级。

---

## 1. 设计 Token（新建共享文件 `app/renderer/theme.css`）

`index.html` 与 `panel.html` 都要在自身 CSS **之前**引入：`<link rel="stylesheet" href="theme.css">`。CSP 为 `default-src 'self'`，**禁止使用 `data:` 图片**，所有纹理必须是本地文件（见 §1.6）。

### 1.1 色彩 Token

```css
:root {
  /* —— 炭黑层级（取自 DialogueBox 烟雾纹 + 原作服装黑灰） —— */
  --fs-void:      #0c0a0e;   /* 最底层/外描边 */
  --fs-ink:       #151217;   /* 面板底 */
  --fs-char-1:    #1e1a21;   /* 卡片 L1 */
  --fs-char-2:    #29242c;   /* 浮起 L2 / 输入框 */
  --fs-char-3:    #36303a;   /* hover 面 */
  --fs-iron:      #4d4651;   /* 铁艺描边 */
  --fs-iron-hi:   #8e8692;   /* 铁艺高光 / 禁用文字 */
  --fs-ash:       #a39ca5;   /* 官方灰按钮 Normal / 次级文字 */
  --fs-edge:      #d8d3d8;   /* 撕边纸外沿浅灰细线 */

  /* —— 文字 —— */
  --fs-bone:      #efe9ed;   /* 正文（对 --fs-ink 对比 15.2:1） */
  --fs-dim:       #b5aab6;   /* 次级（对 --fs-ink 8.3:1） */
  --fs-faint:     #857b88;   /* 三级/占位（对 --fs-ink 4.6:1，仅用于 ≥12px） */
  --fs-paper:     #fff4f7;   /* 浅底上的纸白 */

  /* —— 粉/红（头发 → 胶带 → 官方按钮） —— */
  --fs-rose:      #f5b3c6;   /* 头发浅粉：主强调文字、图标 */
  --fs-rose-deep: #e07796;   /* 头发阴影：描边强调、进度 */
  --fs-magenta:   #ee3a8c;   /* Fam_Obi 胶带：选中/名签（面积≤8%） */
  --fs-crimson:   #ea0b55;   /* AcceptButton Hovered：主按钮 hover/危险确认 */
  --fs-crimson-2: #c9074a;   /* 主按钮常态 */
  --fs-wine:      #6e0e36;   /* 主按钮底影 / 选中底 */
  --fs-blood:     #b3123d;   /* 错误 */

  /* —— 场景光（p45） —— */
  --fs-violet:    #2a1838;   /* 酒馆紫黑环境色 */
  --fs-neon:      #ff52d4;   /* 酒柜霓虹：只用于辉光 glow，不填色 */
  --fs-lantern:   #ff8a57;   /* 壁灯暖橙：警告/等待用户 */
  --fs-soul:      #fff0f6;   /* 灵魂光核心 */

  /* —— 语义 —— */
  --fs-ok:        #9fd8b6;   /* 已连接（低饱和薄荷，唯一的冷色例外） */
  --fs-warn:      var(--fs-lantern);
  --fs-err:       var(--fs-blood);
  --fs-focus-ring: var(--fs-rose);

  /* —— 供应商识别色（仅 6px 圆点/微标使用） —— */
  --fs-p-codex:    #e9e4ea;
  --fs-p-deepseek: #7d8fdc;
  --fs-p-gemini:   #b892ff;
  --fs-p-local:    var(--fs-rose);
}
```

**对比度硬性要求**：正文 ≥ 7:1；12px 小字 ≥ 4.5:1；洋红底（`--fs-magenta`）上只能放 `--fs-void` 色文字（对比 5.9:1），**不能放白字**（对比仅 3.5:1）。

### 1.2 排版 Token

```css
:root {
  --ff-ui:      "Microsoft YaHei UI", "Segoe UI", sans-serif;
  --ff-display: "FS Blackletter", Georgia, "Times New Roman", serif;  /* 拉丁展示字，P2 才本地化字体 */
  --ff-num:     "Bahnschrift SemiCondensed", "Bahnschrift", "Segoe UI", sans-serif; /* Win 自带，计时/额度 */

  --fz-10: 10px; --fz-11: 11px; --fz-12: 12px; --fz-13: 13px;
  --fz-14: 14px; --fz-16: 16px; --fz-20: 20px; --fz-28: 28px;
  --lh-tight: 1.25; --lh-ui: 1.5; --lh-read: 1.7;
  --ls-cjk-title: .18em;   /* 中文小标题字距 */
  --ls-latin:     .02em;
}
```

- **中文标题**：YaHei UI 600，字距 `.18em`，配色 `--fs-rose`。示例："群魔殿""专注看店"。
- **拉丁展示字**（`Femme Soule`、`Pandæmonium`）：使用 Georgia italic 700，字距 `-0.02em`。P2 再在 `app/assets/fonts/` 放一套 OFL 授权的哥特体（如 *Pirata One* / *UnifrakturCook*），通过 `@font-face{font-family:"FS Blackletter";src:url(../assets/fonts/xxx.woff2)}` 加载。**中文永远不用哥特体。**
- **数字**（计时、额度、次数）：使用 `--ff-num` 并设 `font-variant-numeric: tabular-nums`。
- 面板**最小字号 12px**（只有 10–11px 的角标例外）；桌宠气泡正文 15–17px。

### 1.3 形状 · 描边 · 层级

```css
:root {
  --r-0: 2px; --r-1: 4px; --r-2: 6px; --r-panel: 10px;
  --cut: 7px;                         /* 切角尺寸 */
  --line: 1px solid var(--fs-iron);
  --hair: inset 0 0 0 1px rgba(245,179,198,.10);       /* 内衬粉色细线 */
  --inlay: inset 0 0 0 2px var(--fs-void), inset 0 0 0 3px rgba(245,179,198,.08); /* 双层内衬 */
  --sh-1: 0 1px 0 rgba(255,255,255,.03), 0 4px 12px rgba(6,2,8,.45);
  --sh-2: 0 10px 28px rgba(6,2,8,.6);
  --glow-neon: 0 0 10px rgba(255,82,212,.35);
}
/* 哥特切角：左上 + 右下切角（呼应 #talk 原来的 4px/13px 不对称圆角，改成锐利切角） */
.notch { clip-path: polygon(var(--cut) 0,100% 0,100% calc(100% - var(--cut)),calc(100% - var(--cut)) 100%,0 100%,0 var(--cut)); }
/* 十字缝线分割线（衣服上的 +—+—+） */
.seam { height: 7px; background:
  linear-gradient(var(--fs-iron),var(--fs-iron)) center/100% 1px no-repeat,
  repeating-linear-gradient(90deg, transparent 0 14px, var(--fs-iron-hi) 14px 15px, transparent 15px 28px) center/100% 7px no-repeat; opacity:.7; }
```

> `clip-path` 会裁掉 `box-shadow`。带切角的卡片阴影用外层 `filter: drop-shadow(...)`，或者干脆不加阴影，靠描边分层。

### 1.4 动效 Token

```css
:root {
  --ease-out:    cubic-bezier(.22, 1, .36, 1);     /* quint-out：进入、位移 */
  --ease-in:     cubic-bezier(.55, 0, 1, .45);     /* 退出 */
  --ease-spring: cubic-bezier(.34, 1.56, .64, 1);  /* 轻微回弹：弹出、缩放 */
  --ease-snap:   cubic-bezier(.5, -0.4, .3, 1.4);  /* 棘轮/开关：先回拉再到位 */
  --t-1: 90ms;  --t-2: 140ms; --t-3: 220ms; --t-4: 320ms; --t-5: 480ms;
}
.reduced *, .reduced *::before, .reduced *::after { animation-duration: 1ms !important; animation-iteration-count: 1 !important; transition-duration: 1ms !important; }
@media (prefers-reduced-motion: reduce) { :root { --t-1:1ms; --t-2:1ms; --t-3:1ms; --t-4:1ms; --t-5:1ms; } }
```

| 场景 | 时长 | 曲线 |
|---|---|---|
| hover 换色 / 描边 | `--t-2` 140ms | `--ease-out` |
| 按下 | `--t-1` 90ms | linear，`translateY(1px)` |
| 浮层弹出（星盘、气泡、popover） | 200–260ms | 透明度用 `--ease-out`，缩放用 `--ease-spring` |
| 浮层收起 | 110–140ms | `--ease-in`，不回弹 |
| Tab 切换内容 | `--t-3` 220ms | `--ease-out` |
| 抽屉 / 面板开合 | `--t-4` 320ms | `--ease-out` |
| 视频交叉淡化 | 140ms（睡/醒 260ms） | linear |

### 1.5 图标规范

- 自绘内联 SVG（继续沿用 `ui.js` 里的 icon 工厂），`viewBox 0 0 24 24`，`stroke-width: 1.6`，`stroke-linecap: square`，`stroke-linejoin: miter`。不用圆头，要锐利，贴合哥特气质。
- 尺寸：dock 16px、星盘 18px、Tab 18px、行内 14px。
- 不使用 emoji 作图标（文中出现的 emoji 只是示意）。
- 需要新增的图标：`cocktail`（吧台）、`speech-cross`（对话）、`record`（典藏）、`gear-cross`（设置）、`mask-swap`（形态切换）、`pin-lock`（锁定姿势）、`moon-z`（打盹）、`hourglass`（专注）、`edge-peek`（探头）、`clipboard`、`quill`（记入便签）、`eye-cross`（十字瞳）。

### 1.6 官方贴图切片（放到 `app/assets/ui6/`）

`export\` 在 `app\` 之外，打包后无法访问，所以要先切成小图。下面的脚本已在 scratch 目录实测通过，产出的 13 张图约 680KB：

```powershell
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File make_ui6.ps1
param([string]$dst = 'D:\FemmeSoule\app\assets\ui6')
Add-Type -AssemblyName System.Drawing
$art = 'D:\FemmeSoule\export\FemmeSoule\art'
New-Item -ItemType Directory -Force $dst | Out-Null
function Cut($in, $out, $w, $h, $cx = 0, $cy = 0, $cw = 0, $ch = 0) {
  $img = [System.Drawing.Image]::FromFile($in)
  if (-not $cw) { $cw = $img.Width }; if (-not $ch) { $ch = $img.Height }
  $bmp = New-Object System.Drawing.Bitmap $w, $h
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.InterpolationMode = 'HighQualityBicubic'; $g.PixelOffsetMode = 'HighQuality'; $g.SmoothingMode = 'HighQuality'
  $attr = New-Object System.Drawing.Imaging.ImageAttributes
  $attr.SetWrapMode([System.Drawing.Drawing2D.WrapMode]::TileFlipXY)
  $g.DrawImage($img, (New-Object System.Drawing.Rectangle 0, 0, $w, $h), $cx, $cy, $cw, $ch, [System.Drawing.GraphicsUnit]::Pixel, $attr)
  $bmp.Save((Join-Path $dst $out), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose(); $img.Dispose()
}
$gui = "$art\ui_gui_atlas"; $com = "$art\ui_common"
Cut "$gui\Bacchus_GUI_01_DaialogueBASE-01_DialogueBox.png" 'talk_box.png' 788 264
Cut "$gui\Bacchus_GUI_01_DaialogueBASE-01_DialogueBox.png" 'smoke.png' 512 512 200 120 1570 440
Cut "$gui\Bacchus_GUI_01_DaialogueBASE-02_Fam_Obi.png" 'obi_fam.png' 436 36
Cut "$gui\Bacchus_GUI_01_DaialogueBASE-01_DialogueBox_Obi.png" 'obi_dark.png' 436 36
Cut "$gui\Bacchus_GUI_05_AcceptBUTTON_Base_Button_Normal.png" 'btn_normal.png' 470 82
Cut "$gui\Bacchus_GUI_05_AcceptBUTTON_Base_Button_Hovered.png" 'btn_hover.png' 470 82
Cut "$gui\Bacchus_GUI_05_AcceptBUTTON_Base_Button_Pressed.png" 'btn_pressed.png' 470 82
Cut "$com\FRAME_HEADING_SERIF.png" 'frame_plate.png' 922 130 0 0 1844 260
Cut "$com\line_0316.png" 'line.png' 906 4
Cut "$com\fam_serif_Wait_icon.png" 'wait.png' 38 18
Cut "$gui\Bacchus_GUI_28_MessageObi.png" 'msg_obi.png' 960 120 0 420 1920 240
Cut "$gui\Bacchus_GUI_10_CoinFlip_coin_back.png" 'coin_back.png' 128 128
Cut "$com\HELP_ICON.png" 'help.png' 64 64
```

| 切片 | 尺寸 | 用途 | `border-image` 参数 |
|---|---|---|---|
| `talk_box.png` | 788×264 | 桌宠气泡、对话页里她的消息、Toast（备选） | `slice 30 fill / width 14px / stretch` |
| `smoke.png` | 512×512 | 面板底和卡片底的烟雾纹理（无撕边） | `background` 平铺或 cover，叠 85–92% 炭黑 |
| `obi_fam.png` | 436×36 | 角色名签、Tab 选中胶带、徽标 | `background-size:100% 100%` |
| `obi_dark.png` | 436×36 | 暗色胶带：分组标题 | 同上 |
| `btn_normal/hover/pressed.png` | 470×82 | 主按钮三态（Normal 是灰色，Hover 是绯红） | `slice 20 20 30 20 fill / width 7px 7px 10px 7px` |
| `frame_plate.png` | 922×130 | **底座铭牌**（铁艺卷草框） | `slice 30 125 26 125 fill`，宽度按高度等比换算（§3.2） |
| `line.png` | 906×4 | 细分割线 | `background` 100% 宽 |
| `wait.png` | 38×18 | 气泡的"还有下一页"标记 | `<img>` |
| `msg_obi.png` | 960×120 | Toast 横带 | `background-size:100% 100%` |
| `coin_back.png` | 128×128 | 翻翻乐牌背、额度"金币"图标 | — |

> **交互语义说明**：官方按钮 Normal 态是**灰色**，Hover 态才变**绯红**。桌宠里主按钮需要一眼认出来，所以这样处理：主按钮常态用 `btn_hover` 加 `filter: saturate(.82) brightness(.9)` 压暗，悬停时恢复原色；次按钮直接用官方灰色 `btn_normal`（见 §4.4）。

---

## 2. 信息架构（IA）减负与去重

### 2.1 总体结构

```mermaid
flowchart LR
  subgraph PET["桌宠本体（就地）"]
    L["左键：分区互动"]
    D["双击：快聊条"]
    R["右键：十字星盘"]
    B["底座铭牌：点击开群魔殿"]
    K["底座 dock 4 键"]
    E["贴边探头"]
  end
  subgraph RING["十字星盘"]
    R1["快聊"]; R2["专注"]; R3["打盹"]; R4["锁定姿势"]; R5["形态 2D/Q"]; HUB["中心十字瞳 = 群魔殿"]
  end
  subgraph PANEL["群魔殿 408×620 · 4 Tab"]
    T1["吧台"]; T2["对话"]; T3["典藏"]; T4["设置"]
  end
  R --> RING
  HUB --> T1
  B --> T1
  R1 -->|"↗ 展开"| T2
  D --> R1
  K -->|"⇤"| E
```

### 2.2 桌宠本体的手势表（新版）

| 手势 | 新行为 | 与旧版差异 |
|---|---|---|
| 左键单击（命中 mask） | 分区互动（保留） + 分区专属挤压反馈（§6.2） | 新增物理反馈 |
| 双击 | **快聊条**（就地输入，§3.4） | 原来是开整个面板的聊天页 |
| 长按头部 520ms | 摸头（保留） | — |
| **右键** | **十字星盘**（§3.1） | 原来直接弹 408×600 面板 |
| 滚轮 | 缩放 ±16px（保留）。缩放时铭牌显示 `272px`，持续 900ms | 新增数值反馈 |
| 拖拽 | 弹簧倾斜 + 甩抛 + 落地挤压；松手时靠近屏幕左右边缘就吸边探头 | 新增 |
| 悬停 | 角色加柔和描边 + 微微倾向光标；底座 dock 显现 | 新增角色反馈 |
| 点击底座铭牌 | 打开群魔殿的 **吧台** Tab；专注中则打开吧台并定位到专注卡 | 统一成一个落点 |

### 2.3 群魔殿面板（408×620）

```
┌──────────────────────────────────────┐  ← 1px --fs-iron 外框 + 双层内衬，圆角 10px
│ ✚ 群魔殿 Pandæmonium      ✦  📌  ✕ │  标题栏 40px（拖动区）
│━━━━━━━━━━━━━━ line.png ━━━━━━━━━━━━│
│  🍸吧台    💬对话    📀典藏    ⚙设置   │  Tab 栏 42px（选中项下方是洋红胶带）
├──────────────────────────────────────┤
│                                      │
│          内容区 538px                │  每个 Tab 自己记住滚动位置
│                                      │
└──────────────────────────────────────┘
```

- **删掉**：返回按钮、齿轮按钮、155px 的大 hero、home 页四宫格、8 个子页面路由、页脚的"静音/收起/退出"。
- **保留**：固定（📌）、关闭（✕）、Esc 关闭。
- 标题栏的 `✦` 是**灵魂十字星微标**（§5）：智能体空闲时隐藏，工作时出现，14px。
- 面板高度：`panelNear()` 改成 `Math.min(620, area.height - 16)`。高度 < 560 时进入紧凑模式（§4.9）。
- 失焦关闭规则修订（P1）：**如果失焦是因为点击了桌宠窗口，不关闭面板**（主进程在 `blur` 时判断光标是否落在 pet bounds 内）。这样"开着面板摸她"时面板不会消失。

### 2.4 去重矩阵（唯一主入口 + 至多 1 个桌宠快捷入口 + 托盘兜底）

| 功能 | 面板主入口 | 桌宠快捷入口 | 托盘 | **删除**的入口 |
|---|---|---|---|---|
| 打开面板 | — | 点底座铭牌 / 星盘中心 | 群魔殿 | dock `menu` 键、右键直开 |
| 聊天 | 对话 Tab | 双击 = 星盘·快聊 → 快聊条（可"↗展开"进对话 Tab） | 和她说话 | dock `chat`、home"和她聊聊"、聊天页"对话设置"跳转（改为供应商芯片深链） |
| 专注 | 吧台·专注卡 | 星盘·专注（一键开始默认时长 / 暂停 / 继续） | 专注 | focus 子页、home 专注行与圆钮二选一 |
| 小本子 | 吧台·小本子卡（内联展开全部） | 对话页「记入便签」 | 小本子 | notes 子页、home 四宫格 |
| 音乐 | 吧台·迷你点唱条 + 点唱抽屉 | dock ♪（播放/暂停；长按=下一首） | — | music 子页、home 四宫格 |
| 静音 | 设置·声音卡 首行"总静音" | dock 🔇 | 静音 | home 页脚、music 页静音键 |
| 勿扰 | 设置·声音卡 第二行 | dock ☾ | 勿扰 | home 快捷"勿扰" |
| 打盹/叫醒 | — | 星盘·打盹；睡着时点身体唤醒 | 打盹 | home"打个盹" |
| 锁定姿势 | 典藏·动作页顶部开关 | 星盘·锁定 | — | 新功能 |
| 形态 2D/Q | 设置·形态卡 | 星盘·形态 | — | 新功能 |
| 摸摸头 | — | 直接长按头部 | — | home"摸摸头"按钮（这是身体互动，不该做成按钮） |
| 原声/表情/画集 | 典藏 Tab | — | — | library 子页 + home 四宫格 |
| 翻翻乐 | 吧台·底部"翻翻乐"抽屉 | — | — | game 子页 + home 四宫格 |
| 设置 | 设置 Tab | — | 设置 | 面板常驻齿轮 |
| 收起到托盘 | — | 全局热键 `Ctrl+Alt+F` | 左键 / 菜单 | dock `hide`（改为 ⇤ 探头）、home 页脚"收起" |
| 退出 | 设置·关于卡 | — | 退出 | home 页脚"退出" |
| 穿透恢复 | 设置·形态卡 | 全局热键 `Ctrl+Alt+P` | 鼠标穿透 | — |
| 大小 | 设置·形态卡滑杆 | 滚轮 | 子菜单 | — |
| 停靠 | 设置·形态卡 | 拖拽 / 探头 | 子菜单（**补上"自由摆放"**） | — |

**托盘菜单精简建议**（从 17 项减到 12 项）：叫她回来/收起 · 群魔殿 · 和她说话 ─ 专注（含结束子项）· 小本子 · 打盹 ─ 静音 ☑ · 勿扰 ☑ · 鼠标穿透 ☑ · 位置与大小 ▸（"置顶"挪进这个子菜单）─ 找回桌宠 · 设置 · 退出。

### 2.5 全局热键（新增，可在设置·形态卡里修改）

| 热键 | 动作 |
|---|---|
| `Ctrl+Alt+F` | 召回 / 收起（召回时如果在屏幕外，就重置到右下角） |
| `Ctrl+Alt+P` | 切换鼠标穿透（开启时气泡提示一次"按 Ctrl+Alt+P 恢复"） |
| `Ctrl+Alt+Space` | 打开快聊条 |
| `Ctrl+Alt+M` | 静音 |

---

## 3. 桌宠本体：就地交互组件

### 3.1 十字星盘（右键快捷环）

**概念**：以她的十字瞳为中心，5 枚铸铁徽章环绕成一圈，像吧台上转动的酒杯托盘。半径小，开合快，在最小窗口（318×300）里也放得下。

**几何**

| 项 | 值 |
|---|---|
| 中心 hub | 46px 圆形，十字瞳造型 |
| 节点 node | 38px，共 5 枚，圆心半径 `R = 62px` |
| 节点角度 | `θ_i = -90° + i·72°`（i=0 在正上方，顺时针排列） |
| 总占地 | `2R + 38 = 162px` 见方，外加底部标签 26px |
| 定位 | 圆心 = 右键点，按 `[85, W-85] × [85, H-111]` 夹紧到窗口内 |

**节点分配**（按使用频率，最常用放在最好够到的位置）

| i | 位置 | 节点 | 图标 | 状态呈现 |
|---|---|---|---|---|
| 0 | 上 | **快聊** | `speech-cross` | — |
| 1 | 右上 | **专注** | `hourglass` | 专注中：节点外圈是 2px conic 进度环（`--fs-rose-deep`）；点击 = 暂停/继续；**长按 450ms** = 结束（二次确认） |
| 2 | 右下 | **打盹 / 叫醒** | `moon-z` | 睡眠中图标换成"太阳"，标签"叫醒她" |
| 3 | 左下 | **锁定姿势** | `pin-lock` | 锁定中：节点底色 `--fs-wine` + 洋红描边常亮 |
| 4 | 左上 | **形态 2D ⇄ Q** | `mask-swap` | 角标显示当前形态 "2D" / "Q" |
| hub | 中心 | **群魔殿** | 十字瞳 | 点击开面板吧台 |

**DOM 结构**

```html
<nav id="ring" hidden>
  <button class="hub" data-ring="panel" aria-label="群魔殿"></button>
  <button class="node" style="--i:0" data-ring="chat"  aria-label="快聊">…svg…</button>
  <button class="node" style="--i:1" data-ring="focus" aria-label="专注"><svg/><i class="prog"></i></button>
  <button class="node" style="--i:2" data-ring="sleep" aria-label="打盹">…</button>
  <button class="node" style="--i:3" data-ring="lock"  aria-label="锁定姿势">…</button>
  <button class="node" style="--i:4" data-ring="form"  aria-label="形态"><svg/><em>2D</em></button>
  <output class="ring-label">快聊</output>
</nav>
```

**CSS**

```css
#ring { position:absolute; left:var(--cx); top:var(--cy); width:0; height:0; z-index:20; pointer-events:auto; }
#ring::before {                              /* 铁艺圆环 + 十字缝线刻度 */
  content:""; position:absolute; left:-62px; top:-62px; width:124px; height:124px; border-radius:50%;
  border:1px solid var(--fs-iron);
  background: repeating-conic-gradient(from -90deg, var(--fs-iron-hi) 0 1.2deg, transparent 1.2deg 12deg);
  -webkit-mask: radial-gradient(circle, transparent 58px, #000 58.5px 61px, transparent 61.5px);
  opacity:0; scale:.6; transition: opacity var(--t-3) var(--ease-out), scale var(--t-4) var(--ease-spring);
}
#ring.open::before { opacity:.9; scale:1; animation: ringSpin 24s linear infinite; }
@keyframes ringSpin { to { rotate: 360deg; } }

#ring .hub { position:absolute; left:-23px; top:-23px; width:46px; height:46px; border-radius:50%;
  background: radial-gradient(circle, #050405 0 56%, var(--fs-rose-deep) 57% 62%, var(--fs-void) 63%);
  box-shadow: 0 0 0 1px var(--fs-iron), var(--sh-1);
  scale:.4; opacity:0; transition: scale 200ms var(--ease-spring), opacity 140ms var(--ease-out); }
#ring .hub::before, #ring .hub::after {     /* 白色十字瞳 */
  content:""; position:absolute; left:50%; top:50%; background:var(--fs-bone); translate:-50% -50%; }
#ring .hub::before { width:2px; height:16px; } #ring .hub::after { width:12px; height:2px; translate:-50% -90%; }
#ring .hub:hover { box-shadow: 0 0 0 1px var(--fs-rose), var(--glow-neon); }

#ring .node { --a: calc(-90deg + var(--i) * 72deg);
  position:absolute; left:-19px; top:-19px; width:38px; height:38px; border-radius:50%;
  display:grid; place-items:center; color:var(--fs-rose);
  background: radial-gradient(circle at 35% 30%, var(--fs-char-3), var(--fs-char-1) 70%);
  box-shadow: inset 0 0 0 1.5px var(--fs-iron), inset 0 0 0 3px var(--fs-void), inset 0 0 0 4px rgba(245,179,198,.12), var(--sh-1);
  translate: 0 0; scale:.3; opacity:0;
  transition: translate 260ms var(--ease-spring), scale 220ms var(--ease-spring), opacity 140ms var(--ease-out),
              background-color var(--t-2), color var(--t-2);
  transition-delay: calc(var(--i) * 18ms); }
#ring.open .hub { scale:1; opacity:1; }
#ring.open .node { translate: calc(cos(var(--a)) * 62px) calc(sin(var(--a)) * 62px); scale:1; opacity:1; }
#ring .node:hover, #ring .node:focus-visible { color:var(--fs-paper); scale:1.12;
  background: radial-gradient(circle at 35% 30%, #ff3d7c, var(--fs-crimson) 55%, var(--fs-wine)); }
#ring .node.on { box-shadow: inset 0 0 0 1.5px var(--fs-magenta), inset 0 0 0 3px var(--fs-void), var(--glow-neon); background: var(--fs-wine); }
#ring .node em { position:absolute; right:-4px; bottom:-3px; font:700 9px/1 var(--ff-num); font-style:normal;
  padding:2px 3px; color:var(--fs-void); background:var(--fs-rose); clip-path:polygon(3px 0,100% 0,100% 100%,0 100%,0 3px); }
#ring .prog { position:absolute; inset:-3px; border-radius:50%;
  background: conic-gradient(var(--fs-rose-deep) var(--p, 0%), transparent 0);
  -webkit-mask: radial-gradient(circle, transparent 20px, #000 20.5px); }
#ring .ring-label { position:absolute; left:50%; top:84px; translate:-50% 0; white-space:nowrap;
  padding:3px 14px 4px; font:600 12px/1.2 var(--ff-ui); letter-spacing:.12em; color:var(--fs-void);
  background:url(../assets/ui6/obi_fam.png) center/100% 100% no-repeat; rotate:-1.5deg;
  opacity:0; transition: opacity var(--t-2); }
#ring.open .ring-label { opacity:1; }
#ring.closing .node, #ring.closing .hub { transition-duration:110ms; transition-delay:0ms; transition-timing-function:var(--ease-in); }
```

> 三角函数 `cos()/sin()` 在 Chromium 111+ 可用（Electron 45 支持）。如果要兼容更老的版本，可以直接写死 5 组 `translate` 值：`(0,-62)`、`(59,-19.2)`、`(36.4,50.2)`、`(-36.4,50.2)`、`(-59,-19.2)`。

**行为**
- 打开时调用 `desk.interactive(true)` 并保持住，直到关闭。关闭条件：按 Esc、点击星盘外、光标离开星盘 162px 区域超过 700ms、执行任意动作后。
- 悬停节点时，`.ring-label` 显示节点名和快捷键提示（如"快聊 · 双击"）。悬停 hub 显示"群魔殿"。
- 打开时角色播放一个 `SUGGEST_A_TYPEA` 或待机 04 的"等你点单"姿势（如果姿势已锁定则不切换）。
- 气泡显示中右键时，先把气泡淡出（110ms），避免与星盘重叠。

### 3.2 底座 `#base` → 酒馆铭牌（Tavern Plate）

**结构**：铁艺卷草框 `frame_plate.png` 作 border-image；中间黑底上写 `Femme Soule`（专注中显示倒计时）；底缘内侧是一道洋红"酒液"进度线。

```css
#base {
  --L: var(--lip);                                  /* 24–45px，来自 layout() */
  width: min(calc(100vw - 20px), max(220px, calc(var(--h) * 1.12)));
  height: var(--L); bottom: 1px;
  border-style: solid; border-color: transparent;
  border-width: calc(var(--L) * .23) calc(var(--L) * .96) calc(var(--L) * .20);
  border-image: url(../assets/ui6/frame_plate.png) 30 125 26 125 fill / calc(var(--L) * .23) calc(var(--L) * .96) calc(var(--L) * .20) / 0 stretch;
  background: none; box-shadow: none; border-radius: 0;
  filter: drop-shadow(0 3px 4px rgba(6,2,8,.55));
  transition: translate var(--t-3) var(--ease-out), opacity var(--t-3);
}
#base::before, #base::after, .inlay { display:none; }         /* 删掉旧的 ✧ 和内嵌线 */
#badge { background:none; padding:0; color:var(--fs-rose);
  font: italic 700 clamp(12px, calc(var(--L) * .5), 18px)/1 var(--ff-display); letter-spacing:.04em;
  text-shadow: 0 0 6px rgba(238,58,140,.35); transition: opacity var(--t-2), translate var(--t-2); }
#badge::before, #badge::after { width:3px; height:3px; background:var(--fs-rose-deep); }   /* 保留小菱形 */
.timing #name { font: 600 calc(var(--L) * .5)/1 var(--ff-num); color: var(--fs-bone); letter-spacing:.08em; }

/* 酒液进度线：贴在框内底缘 */
#progress { top:auto; bottom:calc(var(--L) * -.02); height:2px; left:0; border-radius:1px;
  background: linear-gradient(90deg, var(--fs-wine), var(--fs-magenta)); box-shadow: 0 0 6px var(--fs-neon); }
#progress::after { content:""; position:absolute; right:-2px; top:-2px; width:6px; height:6px; border-radius:50%;
  background: radial-gradient(circle, var(--fs-soul), var(--fs-magenta) 60%, transparent 70%); }   /* 液滴高光 */
```

**dock：从 5 键收敛为 4 键，每个键只管一件事**

```
悬停前：  ❦[      Femme Soule      ]❦
悬停后：  ❦[ ♪   🔇   ✚   ☾   ⇤ ]❦     ← 中间的 ✚ 是分隔符，点击它 = 开面板
```

| 键 | 职责 | 状态 |
|---|---|---|
| ♪ 点唱 | 播放 / 暂停；长按 400ms = 下一首 | 播放中图标换成 4 根 eq 跳动条 |
| 🔇 静音 | 原声和音乐一起静音 | 静音时图标加斜杠，颜色 `--fs-rose` |
| ☾ 勿扰 | 暂停主动搭话和提醒 | 开启时颜色 `--fs-lantern` |
| ⇤ 探头 | 吸附到最近的左右屏幕边缘（§3.3） | 探头中图标翻转成 ⇥，表示"出来" |

```css
#dock { inset: 0; transform:none; background:none; padding:0 2px; gap:0;   /* 位于铭牌内芯（border 之内） */
  justify-content: space-between; opacity:0; translate: 0 3px; transition: opacity var(--t-2), translate var(--t-2) var(--ease-out); }
#dock button { width: clamp(26px, calc(var(--L) * 1.15), 40px); height:100%; border-radius:2px; color:var(--fs-ash); }
#dock button:hover { color:var(--fs-paper); background: linear-gradient(180deg, transparent, rgba(234,11,85,.55)); }
#dock button[aria-pressed=true] { color: var(--fs-rose); }
#dock .sep { width:9px; height:9px; position:relative; opacity:.7; }                      /* ✚ 分隔/开面板 */
#dock .sep::before,#dock .sep::after { content:""; position:absolute; inset:0 4px; background:var(--fs-rose-deep); }
#dock .sep::after { inset:4px 0; }
.hover #dock { opacity:1; translate:0 0; pointer-events:auto; }
.hover #badge { opacity:0; translate:0 -3px; visibility:visible; }      /* 改成淡出，不再用 visibility 硬切 */
```

- hover 离开后隐藏 dock 的延迟从 340ms 改为 **220ms**。
- 极简底座（`.simple`）：不悬停、不计时的时候，铭牌缩成一条宽 `h×0.6`、高 3px 的洋红细线，并加 `--glow-neon` 辉光；悬停时用 220ms 展开回完整铭牌（transition 作用在 height/width 上）。

### 3.3 贴边探头（吸边半身态）

**触发**：①拖拽松手时，窗口内角色的外缘距离屏幕工作区左右边缘 ≤ 28px；②dock ⇤；③甩抛时撞墙且水平速度 > 600px/s（彩蛋）。

**几何**（`geometry.js` 新增 `peekRect(cfg, area, side)`，**不经过 `fit()` 夹紧**）

```
figW = h * 1.2833
visible = figW * 0.42                     // 露出 42% 的身体
左侧：x = area.x - (W/2 + figW/2 - visible)
右侧：x = area.x + area.width - (W/2 - figW/2 + visible)
y 保持不变（以底边锚定）
```

**视觉**

| 属性 | 值 |
|---|---|
| 角色倾斜 | 左边缘 `rotate: 7deg`，右边缘 `-7deg`；`transform-origin: 50% 100%`，作用在 `#rig` 上 |
| 下沉 | `translate: 0 calc(var(--h) * .03)` |
| 底座 | `opacity:0; translate: 0 6px`（220ms） |
| 气泡 | 探头时**不在原位弹气泡**：只要有台词，就先滑出到完全可见，说完 1.2s 后再缩回 |
| 星盘 | 右键时先滑出再开星盘 |
| 智能体状态 | 灵魂十字星贴在露出侧的头顶边缘，不被屏幕裁掉 |

**滑入 / 滑出动画**（主进程 `setBounds` 驱动）
- 用弹簧插值：`k = 220`，`c = 26`（ζ≈0.88，几乎不过冲），16ms 一步，|Δ|<0.5px 且 |v|<5 时停止。
- 进入探头：约 320ms；悬停露出部分 260ms 后滑出到完全可见；光标离开 1500ms 后缩回。
- 探头状态写入 `cfg.peek = 'left'|'right'|null`；`dock` 改为 `'free'` 并记录锚点，重启后恢复探头状态。
- 全屏前台时：P2 选项"全屏时改为探头而不是隐藏"。
- P1：底部"冒头"态（只露出上半身 46%，铭牌隐藏），从任务栏上沿探出。

### 3.4 快聊条（双击 / 星盘·快聊 / `Ctrl+Alt+Space`）

**外观**：和对话气泡同一张撕边纸，原地出现在气泡的位置；名签胶带写"对她说…"。

```
        ┌ 对她说… ┐ ← obi_fam 胶带
   ╭~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~╮
   │ ▌今天有点累……               ↵ │  ← 输入框 36px（透明底，下划线 1px --fs-iron）
   │ [📋 读剪贴板] [↗ 展开到对话]  ✚GPT │  ← 芯片行 24px；右下角是当前模型微标
   ╰~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~╯
                  ▼
```

- 宽度 `clamp(240px, 80vw, 340px)`；`Enter` 发送，`Shift+Enter` 换行（最多 3 行），`Esc` 关闭。
- 发送后快聊条直接变形为回复气泡（同一个 DOM，内容区淡入淡出 120ms），流式回复期间名签里显示灵魂十字星（§5）。
- **读剪贴板**：仅在用户点击时调用主进程 `clipboard.readText()`，截断到 2000 字。读到后芯片变为 `📋 已附 128 字「开头 12 字…」 ✕`，内容作为上下文附在消息里一起发送。不读取图片，也不在后台读取剪贴板。
- 打开时主进程需要 `pet.setFocusable(true); pet.focus()`，关闭后恢复 `setFocusable(false)`（当前 pet 窗口不可聚焦，没法打字）。
- 失焦 5 秒且输入为空时自动收起；有输入草稿时只是降低透明度到 0.6，不收起。

---

## 4. 群魔殿面板：4 Tab 扁平化

### 4.1 面板骨架

```html
<main>
  <header id="bar">                       <!-- 40px，-webkit-app-region:drag -->
    <i class="crest"></i><h1>群魔殿 <em>Pandæmonium</em></h1>
    <span class="space"></span>
    <span id="soulMini" class="soulcross" data-state="idle"></span>
    <button class="icon" id="pin">…</button><button class="icon" id="close">…</button>
  </header>
  <nav id="tabs" role="tablist">           <!-- 42px -->
    <button role="tab" data-tab="bar"     aria-selected="true">…吧台</button>
    <button role="tab" data-tab="chat">…对话</button>
    <button role="tab" data-tab="archive">…典藏</button>
    <button role="tab" data-tab="settings">…设置</button>
    <i id="tabInk"></i>                    <!-- 洋红胶带指示器 -->
  </nav>
  <section id="view" data-tab="bar"></section>   <!-- 538px -->
  <div id="sheet" hidden></div>            <!-- 底部抽屉：点唱 / 翻翻乐 / 记忆管理 -->
  <output id="toast" hidden></output>
  <dialog id="dialog"></dialog>
</main>
```

**路由**：`state.tab ∈ {bar, chat, archive, settings}`，记入 `cfg.lastTab`；每个 Tab 用 `Map<tab, scrollTop>` 保存滚动位置。深链格式为 `open('settings#models')`、`open('bar#focus')`、`open('archive#voices')`，打开后滚动到对应锚点，并让该卡片描边闪烁一次（`--fs-rose`，600ms）。旧的 `open('chat'|'notes'|'focus'|'music'|'library'|'game')` 按下表映射：

| 旧 | 新 |
|---|---|
| home | bar |
| focus | bar#focus |
| notes | bar#notes |
| music | bar + 打开点唱抽屉 |
| game | bar + 打开翻翻乐抽屉 |
| chat | chat |
| library | archive |
| settings / ai | settings#models |

### 4.2 面板外壳样式

```css
main {
  height:100vh; display:grid; grid-template-rows: 40px 42px 1fr; position:relative; overflow:hidden;
  border:1px solid var(--fs-iron); border-radius: var(--r-panel);
  background:
    radial-gradient(120% 55% at 50% -8%, rgba(255,82,212,.10), transparent 62%),   /* 酒柜霓虹从上方漏下来 */
    radial-gradient(90% 50% at 100% 105%, rgba(110,14,54,.22), transparent 70%),    /* 右下角酒红暗角 */
    linear-gradient(rgba(21,18,23,.90), rgba(21,18,23,.94)),
    url(../assets/ui6/smoke.png) center/cover,
    var(--fs-ink);
  box-shadow: var(--inlay);
  color: var(--fs-bone); font: 14px/var(--lh-ui) var(--ff-ui);
  animation: panelIn 200ms var(--ease-out);
}
@keyframes panelIn { from { opacity:0; translate:0 8px; scale:.985; } }
main.closing { animation: panelOut 120ms var(--ease-in) forwards; }   /* 主进程等 130ms 再 hide() */
@keyframes panelOut { to { opacity:0; translate:0 6px; } }

#bar { -webkit-app-region:drag; display:flex; align-items:center; gap:8px; padding:0 10px 0 14px; position:relative; }
#bar::after { content:""; position:absolute; left:12px; right:12px; bottom:0; height:2px;
  background:url(../assets/ui6/line.png) center/100% 100% no-repeat; opacity:.55; }
#bar h1 { font: 600 14px/1 var(--ff-ui); letter-spacing: var(--ls-cjk-title); color: var(--fs-rose); }
#bar h1 em { font: italic 700 13px/1 var(--ff-display); letter-spacing:.02em; color: var(--fs-dim); margin-left:6px; font-style:italic; }
#bar .crest { width:16px; height:16px; border-radius:50%; background:#050405; box-shadow:0 0 0 1px var(--fs-rose-deep); position:relative; }
#bar .crest::before,#bar .crest::after { content:""; position:absolute; left:50%; top:50%; translate:-50% -50%; background:var(--fs-bone); }
#bar .crest::before { width:1.5px; height:9px; } #bar .crest::after { width:7px; height:1.5px; translate:-50% -110%; }
#bar .icon { width:28px; height:28px; border-radius:var(--r-1); color:var(--fs-ash); background:transparent; border:1px solid transparent; }
#bar .icon:hover { color:var(--fs-paper); border-color:var(--fs-iron); background:var(--fs-char-2); }
#bar #pin[aria-pressed=true] { color:var(--fs-magenta); }
```

### 4.3 Tab 栏

```css
#tabs { display:grid; grid-template-columns:repeat(4,1fr); padding:0 12px; position:relative; }
#tabs button { height:42px; flex-direction:column; gap:2px; color:var(--fs-faint); font:600 12px/1 var(--ff-ui); letter-spacing:.14em; border-radius:0; }
#tabs button svg { width:18px; height:18px; transition: translate var(--t-2) var(--ease-spring), color var(--t-2); }
#tabs button:hover { color:var(--fs-rose); background:none; }
#tabs button[aria-selected=true] { color:var(--fs-bone); }
#tabs button[aria-selected=true] svg { color:var(--fs-magenta); translate:0 -1px; }
#tabInk { position:absolute; bottom:3px; left:12px; width:calc((100% - 24px) / 4); height:7px; pointer-events:none;
  background:url(../assets/ui6/obi_fam.png) center/62% 100% no-repeat;
  translate: calc(var(--ti, 0) * 100%) 0; transition: translate 300ms var(--ease-spring); }
#tabs::after { content:""; position:absolute; left:12px; right:12px; bottom:0; height:1px; background:var(--fs-iron); opacity:.6; }
```

**内容切换**：切换时 `#view` 先设置 `--dir: ±1`（目标 Tab 下标减当前下标的符号），然后播放：

```css
#view { overflow-y:auto; padding:12px 14px 14px; scrollbar-gutter:stable; }
#view.enter { animation: viewIn 220ms var(--ease-out); }
@keyframes viewIn { from { opacity:0; translate: calc(var(--dir, 1) * 12px) 0; } }
```

键盘：`Ctrl+1..4` 切换 Tab；`←/→` 在 tablist 内移动焦点。

### 4.4 通用组件

**卡片（L1）**

```css
.card { position:relative; padding:12px 14px; background: linear-gradient(180deg, rgba(41,36,44,.92), rgba(30,26,33,.96)), url(../assets/ui6/smoke.png) 0 0/256px;
  border:1px solid var(--fs-iron); border-radius: var(--r-1); box-shadow: var(--hair);
  transition: border-color var(--t-2), translate var(--t-2) var(--ease-out); }
.card:hover { border-color: #6b5f70; }
.card > h3 { display:flex; align-items:center; gap:8px; margin:0 0 10px; font:600 13px/1 var(--ff-ui); letter-spacing:var(--ls-cjk-title); color:var(--fs-rose); }
.card > h3::before { content:""; width:7px; height:7px; rotate:45deg; background:var(--fs-rose-deep); box-shadow:0 0 0 2px var(--fs-void), 0 0 0 3px var(--fs-iron); }  /* 菱形钉 */
.card > h3 .more { margin-left:auto; font:500 12px var(--ff-ui); letter-spacing:0; color:var(--fs-dim); }
/* 四角十字铆钉（只在"重点卡片"上用，例如吧台的专注卡和设置的大模型卡） */
.card.riveted::before { content:""; position:absolute; inset:4px; pointer-events:none;
  background:
    linear-gradient(var(--fs-iron-hi),var(--fs-iron-hi)) 0 3px/7px 1px, linear-gradient(var(--fs-iron-hi),var(--fs-iron-hi)) 3px 0/1px 7px,
    linear-gradient(var(--fs-iron-hi),var(--fs-iron-hi)) 100% 3px/7px 1px, linear-gradient(var(--fs-iron-hi),var(--fs-iron-hi)) calc(100% - 3px) 0/1px 7px,
    linear-gradient(var(--fs-iron-hi),var(--fs-iron-hi)) 0 calc(100% - 3px)/7px 1px, linear-gradient(var(--fs-iron-hi),var(--fs-iron-hi)) 3px 100%/1px 7px,
    linear-gradient(var(--fs-iron-hi),var(--fs-iron-hi)) 100% calc(100% - 3px)/7px 1px, linear-gradient(var(--fs-iron-hi),var(--fs-iron-hi)) calc(100% - 3px) 100%/1px 7px;
  background-repeat:no-repeat; opacity:.55; }
```

**按钮三级**

```css
/* 撕边按钮公共结构 */
.btn-primary, .btn-secondary { height:36px; padding:0 18px; font:700 13px/1 var(--ff-ui); letter-spacing:.12em;
  border:solid transparent; border-width:7px 7px 10px 7px; border-radius:0;
  border-image: url(../assets/ui6/btn_hover.png) 20 20 30 20 fill / 7px 7px 10px 7px stretch;
  transition: filter var(--t-2), translate var(--t-1); }
.btn-primary:active, .btn-secondary:active { border-image-source:url(../assets/ui6/btn_pressed.png); translate:0 1px; }
/* 主按钮：官方绯红，常态压暗、悬停原色（每个视口最多 1 个） */
.btn-primary { color:var(--fs-paper); filter: saturate(.82) brightness(.9); }
.btn-primary:hover { filter:none; }
/* 次按钮：官方灰撕边，深色字 */
.btn-secondary { border-image-source:url(../assets/ui6/btn_normal.png); color:var(--fs-void); filter:brightness(.82); }
.btn-secondary:hover { filter:brightness(.95); }
/* 文字按钮 / 芯片 */
.chip { height:26px; padding:0 10px; gap:5px; font:500 12px/1 var(--ff-ui); color:var(--fs-dim);
  background:var(--fs-char-2); border:1px solid var(--fs-iron); border-radius:var(--r-0);
  clip-path: polygon(5px 0,100% 0,100% calc(100% - 5px),calc(100% - 5px) 100%,0 100%,0 5px); }
.chip:hover { color:var(--fs-rose); border-color:var(--fs-rose-deep); background:var(--fs-char-3); }
.chip[aria-pressed=true], .chip.active { color:var(--fs-void); background:var(--fs-rose); border-color:var(--fs-rose); }
```

**开关：十字滑块**

```css
.switch { width:38px; height:20px; border-radius:2px; background:var(--fs-char-3); box-shadow:inset 0 0 0 1px var(--fs-iron); position:relative;
  clip-path: polygon(4px 0,100% 0,100% calc(100% - 4px),calc(100% - 4px) 100%,0 100%,0 4px); }
.switch::after { content:""; position:absolute; top:3px; left:3px; width:14px; height:14px; background:var(--fs-ash);
  clip-path: polygon(40% 0,60% 0,60% 40%,100% 40%,100% 60%,60% 60%,60% 100%,40% 100%,40% 60%,0 60%,0 40%,40% 40%);   /* 十字 */
  transition: left 200ms var(--ease-snap), background-color var(--t-2), rotate 200ms var(--ease-snap); }
.switch[aria-checked=true] { background:var(--fs-wine); box-shadow:inset 0 0 0 1px var(--fs-magenta); }
.switch[aria-checked=true]::after { left:21px; background:var(--fs-rose); rotate:45deg; }   /* 开 = 十字转成 ×，像落锁 */
```

**输入框 / 下拉 / 滑杆**

```css
input, select, textarea { height:34px; padding:0 10px; color:var(--fs-bone); background:var(--fs-void);
  border:1px solid var(--fs-iron); border-radius:var(--r-0); box-shadow: inset 0 1px 2px rgba(0,0,0,.5); }
input:focus, select:focus, textarea:focus { border-color:var(--fs-rose-deep); box-shadow: inset 0 1px 2px rgba(0,0,0,.5), 0 0 0 2px rgba(224,119,150,.18); outline:none; }
input[type=range] { -webkit-appearance:none; height:16px; background:transparent; border:0; box-shadow:none; }
input[type=range]::-webkit-slider-runnable-track { height:3px; background: linear-gradient(90deg, var(--fs-rose-deep) var(--v,50%), var(--fs-iron) 0); }
input[type=range]::-webkit-slider-thumb { -webkit-appearance:none; width:12px; height:12px; margin-top:-4.5px; rotate:45deg; background:var(--fs-rose); box-shadow:0 0 0 2px var(--fs-void), 0 0 0 3px var(--fs-rose-deep); }
:focus-visible { outline: 2px solid var(--fs-focus-ring); outline-offset: 2px; }
::-webkit-scrollbar { width:5px } ::-webkit-scrollbar-thumb { background:var(--fs-iron); border-radius:0 } ::-webkit-scrollbar-thumb:hover { background:var(--fs-rose-deep) }
```

**Toast**：`msg_obi.png` 横带，宽 100%，高 44px，位于面板底部 18px 处；文字 `--fs-bone` 13px 居中；入场从 `scaleX(.6)` 展开到 1（220ms `--ease-out`），像胶带被拉开；停留 2.2s。

**底部抽屉 `#sheet`**：`position:absolute; left:0; right:0; bottom:0`（不占 grid 行，`#toast` 同理），高度 `72%`，背景 `--fs-char-1` + smoke 纹理；上缘 1px `--fs-iron` 加一个 32×3 的拖拽把手（`--fs-iron-hi`）；`translateY(100%) → 0`，320ms `--ease-out`；遮罩 `rgba(8,4,10,.55)` 淡入 200ms；Esc、点遮罩、下拉把手超过 80px 都可以关闭。

**额度胶囊 `.quota`**（吧台、对话、设置共用的组件）

```
┌─────────────────────────────────┐
│ ● GPT · Codex ✚ ▮▮▮▮▯  63% 订阅 │   高 28px
└─────────────────────────────────┘
```

```css
.quota { display:inline-flex; align-items:center; gap:7px; height:28px; padding:0 10px 0 8px; font:500 12px/1 var(--ff-ui); color:var(--fs-bone);
  background:var(--fs-void); border:1px solid var(--fs-iron); border-radius:14px 2px 14px 2px; }
.quota .dot { width:6px; height:6px; border-radius:50%; background:var(--p, var(--fs-ash)); box-shadow:0 0 6px var(--p); }
.quota .cups { display:inline-flex; gap:2px; }
.quota .cups i { width:4px; height:10px; background:var(--fs-iron); clip-path:polygon(0 0,100% 0,80% 100%,20% 100%); }  /* 小酒杯 */
.quota .cups i.on { background:var(--q, var(--fs-rose)); }
.quota .pct { font:600 12px/1 var(--ff-num); font-variant-numeric:tabular-nums; }
.quota[data-level=low]  { --q: var(--fs-lantern); }      /* 15–40% */
.quota[data-level=crit] { --q: var(--fs-blood); animation: critPulse 1.6s ease-in-out infinite; }   /* <15% */
.quota[data-level=unknown] .pct::after { content:"—"; }
@keyframes critPulse { 50% { box-shadow: 0 0 0 2px rgba(179,18,61,.35); } }
```

规则：5 个酒杯格，每格代表 20%，向上取整；数据未知时 5 格全灰，显示 "—"；API Key 计次模式显示"今日 12/50"，CLI 订阅模式显示"剩 63%"或"重置 2h"。

### 4.5 Tab ① 吧台（总览）

```
┌ 吧台 ──────────────────────────────────── 538px ┐
│╔══════════════════════════════════════════════╗│
│║ [封面图右侧斜切渐隐]                         ║│ 招牌带 84px
│║ 梵 · 醺儿 ── 正在擦杯子                      ║│ 身份 + presence
│║ ● GPT·Codex ✚ ▮▮▮▮▯ 63%  ▾     DSH 41 · Gem — ║│ 当前模型胶囊 + 其他供应商微标
│╚══════════════════════════════════════════════╝│
│┌◆ 专注看店 ─────────────────────── 今日 50 分 ┐│ 专注卡 108px（riveted）
││ ◯24:59   [15][25][45][60][⋯]                ││ 56px 小表盘 + 档位芯片
││          任务：写周报________  [▶ 开始]     ││ 任务输入（聚焦后展开）+ 主按钮
│└─────────────────────────────────────────────┘│
│┌◆ 小本子 ───────────────────── 全部 7 条 ▾ ┐│ 小本子卡 ~150px
││ [记一笔……____________] [🕘] [＋]          ││
││ ☐ 18:30 取快递                          ✎ ││ 今日 3 条（到点的排前面）
││ ☑ 交水费                                   ││ "全部"在卡片内展开（手风琴，不跳页）
││ ☐ 每天 22:00 喝杯水                         ││
│└─────────────────────────────────────────────┘│
│ 今日：摸头 12 · 对话 8 · 翻翻乐 2   [🂠 翻翻乐] │ 统计行 32px
├─────────────────────────────────────────────────┤
│ ◉ 夜曲 No.3   0:42/3:10   ⏮ ⏯ ⏭   ⋯         │ 迷你点唱条 56px（sticky，在滚动区外）
└─────────────────────────────────────────────────┘
```

- **布局**：吧台的 `#view` 本身不滚动，改为 `display:flex; flex-direction:column`：上面是 `.scroll`（flex:1）放卡片，下面固定迷你点唱条。其他 3 个 Tab 由 `#view` 直接滚动。
- **招牌带**：封面 `cfg.cover` 作右侧背景（`background-position: right 30%`，宽 60%），加 `linear-gradient(90deg, var(--fs-ink) 35%, transparent)` 遮罩；底边接 `.seam` 缝线。presence 文案沿用现有逻辑。整条 `-webkit-app-region:drag`。
- **模型胶囊**：点击弹出 popover（宽 240，列出 4 个供应商及额度，点击切换当前模型；底部"管理接入 ›"深链 `settings#models`）。右侧其他供应商只显示名称缩写 + 百分比，12px `--fs-dim`。
- **专注卡**：表盘 56px，`conic-gradient(var(--fs-rose-deep) var(--value), var(--fs-iron) 0)`，中心炭黑，数字用 `--ff-num` 13px；档位芯片选中 = `.chip.active`；`⋯` 展开为 `[__] 分钟` 数字输入（1–180）。专注中主按钮变为"暂停"，旁边出现 `■ 结束`（文字按钮，二次确认）。专注中卡片描边改为 `--fs-rose-deep` 并有 3s 周期的呼吸辉光。
- **小本子卡**：输入框回车直接记下；🕘 是时间选择 popover（HH:MM + 每天）；列表最多显示 3 条，`全部 N 条 ▾` 在卡内展开（`max-height` 过渡 260ms），最多显示 8 条，超出部分卡内滚动。完成项划线 + `--fs-faint`。编辑在行内完成。
- **迷你点唱条**：唱片 40px 旋转（复用 `.disc`，纹路换成 `repeating-radial-gradient(#2a252c 0 1px, #0c0a0e 1px 3px)`）；`⋯` 打开点唱抽屉（完整列表、进度、循环、音乐音量）。音乐静音不在这里重复（归 dock / 设置）。
- **翻翻乐**：统计行右侧的芯片按钮，打开翻翻乐抽屉；牌背换成 `coin_back.png` 居中 60% 叠在炭黑底上，翻开动画用 `rotateY` 180°（280ms `--ease-out`，`backface-visibility:hidden`）。

### 4.6 Tab ② 对话

```
┌ 对话 ───────────────────────────────────────────┐
│ [●GPT·Codex 63%][●DeepSeek 41/50][●Gemini —][●原声] │ 供应商分段 36px（横向，选中 = 洋红胶带底 + 深色字）
├─────────────────────────────────────────────────┤
│  (她) ╭~撕边炭纸~~~~~~~~~~~~~~~╮               │
│       │ 欢迎光临，今天想喝点什么？│ ▶原声  🔒   │ 她的消息：talk_box 撕边、左侧 2px 玫瑰色竖线
│       ╰~~~~~~~~~~~~~~~~~~~~~~~~╯               │
│                    ┌──────────────────┐        │
│                    │ 有点累，来杯甜的 │ (我)    │ 我的消息：纸白底、深色字、切角
│                    └──────────────────┘        │
│  (她) ╭~~~~~~~~~~╮                             │
│       │ ✦ ⟳ …   │  ← 流式输出：灵魂十字星 + ✚ 光标 │
├─────────────────────────────────────────────────┤
│ [📋读剪贴板] [✎记入便签] [☐设为待办] [⧉复制]     │ 快捷联动芯片 30px（作用于最后一条回复）
│ [说点什么……_____________________________] [➤] │ 输入 44px + 主按钮
└─────────────────────────────────────────────────┘
```

- **供应商分段**：4 段等宽，每段显示"名称 + 额度微标"（`.quota` 的缩小版：只有 dot 和数字）。**未配置**的段灰显，点击时弹出 Toast"还没接入 Gemini → 去设置"，并深链 `settings#models`（对应卡片闪烁）。切换时在消息流插入一条居中的系统行：`── 换成 DeepSeek 招待你 ──`（12px `--fs-faint`，两侧是 `.seam`）。
- **本地原声**模式：不调用 API，从 709 条原声中按关键词或分类匹配播放，回复气泡带 ▶ 原声。
- **她的消息**：

```css
.msg.her p { padding:10px 14px 10px 16px; line-height:var(--lh-read); color:var(--fs-bone);
  border:solid transparent; border-width:10px; border-image:url(../assets/ui6/talk_box.png) 30 fill / 10px stretch;
  position:relative; }
.msg.her p::before { content:""; position:absolute; left:2px; top:6px; bottom:6px; width:2px; background:var(--fs-rose-deep); opacity:.8; }
.msg.mine p { padding:9px 13px; color:#2a1520; background:var(--fs-paper); border-radius:0;
  clip-path: polygon(0 0,calc(100% - 8px) 0,100% 8px,100% 100%,8px 100%,0 calc(100% - 8px)); }
.msg .caret { display:inline-block; width:8px; height:12px; margin-left:2px; vertical-align:-1px;
  background: linear-gradient(var(--fs-rose),var(--fs-rose)) 50% 0/2px 100% no-repeat, linear-gradient(var(--fs-rose),var(--fs-rose)) 0 35%/100% 2px no-repeat;
  animation: caret 900ms steps(2) infinite; }    /* 十字光标 */
@keyframes caret { 50% { opacity:0; } }
.msg { animation: msgIn 220ms var(--ease-out); }
@keyframes msgIn { from { opacity:0; translate:0 6px; } }
```

- 头像：32px 圆形，2px `--fs-void` 加 1px `--fs-rose-deep` 双环；等待回复时头像外圈显示灵魂十字星环绕（§5 `thinking`）。
- 消息右侧的悬浮操作：▶ 重播原声、🔒 **把这条回复的表情锁定为当前姿势**（联动典藏·锁定）。
- **快捷联动芯片**：`记入便签` 把最后一条回复（或选中的文字）写进小本子，Toast"记下了"；`设为待办` 弹出时间 popover；`读剪贴板` 和快聊条行为一致。
- 输入框：单行自动增高，最多 4 行；发送键用 `.btn-primary` 的方形版本（36×36，只放图标）。

### 4.7 Tab ③ 典藏

```
┌ 典藏 ───────────────────────────────────────────┐
│ [原声 709] [动作 21] [收藏 ♥12] [画册·印章]        │ 子分段 34px（chip 组）
├─────────────────────────────────────────────────┤
│ 🔍 [搜索中文 / 日文台词……______________]  ⇅      │
│ [全部][吧台闲谈 200][对决 236][事件 178][往事 26]→ │ 分类芯片，横向滚动
│ ┌────────────────────────────────────────────┐ │
│ │ ▶ 欢迎回来，今天也要喝到吐吗？     2.4s  ♡ │ │ 52px 行（虚拟列表）
│ │   おかえり……                               │ │ 日文 12px --fs-faint
│ │ ▮▮▯▮▮▮▯▮ ← 播放中：env 能量条波形           │ │
│ └────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────┘
```

- **原声**：放开全部 709 条（不再只有 128 条精选）。分类中文名：`BAR_TALK 吧台闲谈 / BATTLE 对决 / EVE 事件 / BAR 酒馆 / PAST 往事 / SYS 系统 / END 结局 / EPILOGUE 尾声`。剧透保护（P1）：`END/EPILOGUE` 默认折叠，显示"含结局剧透，点开查看"。列表**必须虚拟化**（行高 52px，可视区约 9 行，上下各缓冲 6 行）。播放中的行左侧显示 2px 洋红竖条，底部用 `voice.env` 画 24Hz 能量条（`<canvas>` 高 10px，`--fs-rose-deep`）。
- **动作**：顶部是锁定条

```
┌─────────────────────────────────────────────┐
│ 🔒 锁定姿势  [STANDBY 05 · 托腮]   [十字开关] │  锁定中整条描边 = --fs-magenta
│    时长：[直到解锁][30 分钟][本次启动]        │
└─────────────────────────────────────────────┘
```

  下方是 3 列姿势卡（高 88px）：缩略图取视频首帧，离线生成 96×96 webp 放到 `assets/thumbs/`，标签放在下方。点击 = 点播；**长按 = 点播并锁定**。锁定时停止待机链，说话结束后回到锁定姿势（`stage.js` 的 `reset()` 里优先返回 `lockedPose`）。

- **收藏**：与原声同样的行样式，空状态用 p02 底部的骷髅徽章剪影 + "还没有珍藏的话"。
- **画册·印章**：封面 2 列（高 96px，选中项 2px `--fs-magenta` 内描边 + 右上角 `obi_fam` 小胶带"当前"）；印章 5 列圆形 56px，未得到的显示铁灰剪影，得到的是玫瑰色 + 盖章动画（`scale 1.4→1` + `rotate -12deg→-4deg`，260ms `--ease-spring`）。

### 4.8 Tab ④ 设置（折叠卡片化）

顶部是 sticky 索引条（32px）：`[大模型] [形态] [声音] [关于]`，点击后平滑滚动到对应卡片并展开。卡片是手风琴，**默认只展开第一张**，可以同时展开多张；展开状态记入 `cfg.openCards`。

```
┌◆ 大模型与订阅接入 ───────────────────────── ▾ ┐  riveted
│ ┌ ● GPT · Codex ─────────── [API|订阅CLI] ● 已连接 ┐ │  供应商行（折叠 52px / 展开约 200px）
│ │ 额度  ▮▮▮▮▯ 63%  · 5 小时后重置                │ │
│ │ CLI   C:\…\codex.exe   [重新检测] [终端登录]      │ │  订阅模式
│ │ 模型  [gpt-5-codex ▾]                           │ │
│ │                          [测试连接]               │ │
│ └──────────────────────────────────────────────┘ │
│ ┌ ● DeepSeek ────────────── [API|订阅CLI] ● 未设置 ┐ │
│ │ Key   [••••••••••••] [保存]   [移除]            │ │  API 模式
│ │ 模型  [deepseek-flash]  每日上限 [50]             │ │
│ └──────────────────────────────────────────────┘ │
│ ┌ ● Gemini ……  ┐  ┌ ● 本地原声（始终可用） ┐       │
│ 默认对话模型 [GPT·Codex ▾]   失败时回退 [本地原声 ▾]   │
│ 对话记忆 [十字开关]  [管理记忆 ›]（打开抽屉）          │
└──────────────────────────────────────────────────┘
┌◆ 角色形态、物理与防丢热键 ──────────────── ▸ ┐
│ 形态 [2D 立绘|Q 版小人]   大小 ──◆──── 272px      │
│ 停靠 [自由▾]  显示器 [主屏▾]   贴边探头 [开关]     │
│ 物理手感 [关|轻柔|标准|活泼]  减少动态 [开关]       │
│ 置顶 · 全屏时收起 · 极简底座 [开关×3]              │
│ 鼠标穿透 [开关]  （恢复：Ctrl+Alt+P 或托盘）       │
│ 热键  召回 [Ctrl+Alt+F]  穿透 [Ctrl+Alt+P]  快聊 [Ctrl+Alt+Space] │
│ [找回桌宠]                                         │
└──────────────────────────────────────────────────┘
┌◆ 声音、情境感知与提醒 ──────────────────── ▸ ┐
│ 总静音 · 勿扰 [开关×2]                               │
│ 原声音量 ──◆──   音乐音量 ──◆──   日文字幕 [开关]    │
│ 主动搭话 [关|偶尔|经常|活泼]                         │
│ 会议/视频/游戏时安静 [开关]  ⓘ 只判断前台应用类别     │
│ 喝水 [60 分▾]  起身 [50 分▾]  生日 [MM-DD]           │
└──────────────────────────────────────────────────┘
┌◆ 关于与数据 ─────────────────────────────── ▸ ┐
│ Femme Soule 0.3 · 骷髅徽章 · [打开数据目录] [退出]   │
└──────────────────────────────────────────────────┘
```

- **供应商行状态点**：已连接 `--fs-ok`、未设置 `--fs-faint`、错误 `--fs-blood`（附一行错误摘要）、检测中显示灵魂十字星 `working`。
- `[API|订阅CLI]` 是分段 chip，切换后行内表单用 160ms 交叉淡化替换。
- 多选项（3 档以上）统一用**分段 chip** 代替下拉，下拉只留给停靠、显示器、模型这类长列表。
- 行布局：`.option { min-height:40px; display:grid; grid-template-columns: 96px 1fr auto; gap:10px; }`，标签 13px `--fs-dim`，值或控件靠右。
- 卡片展开动画：`grid-template-rows: 0fr → 1fr` 过渡 260ms `--ease-out`，箭头 `rotate 0→90deg`。
- 鼠标穿透开关打开前仍然二次确认，确认框里大字显示热键。

### 4.9 紧凑模式（面板高度 < 560）

招牌带 84→56px（隐藏 presence）；专注卡隐藏表盘，只保留一行数字和芯片；小本子默认只显示 2 条；Tab 栏只显示图标（高 36px）。

---

## 5. 智能体工作状态：灵魂十字星 Soul Cross

**概念**：白龙用"三圆旋转"，我们用**她左眼的十字星**作核心，外面 3 缕**灵魂微光**（p32 灵魂球的意象）沿倾斜的椭圆轨道环绕，前后有景深（在十字星前面时大而亮，绕到后面时小而暗、被遮挡）。纯 CSS 实现，不用图片。

**出现位置（同一时刻只出现一处主实例）**
1. 桌宠：气泡未显示时，悬浮在头顶右上，`left: calc(50% + var(--h) * .28); bottom: calc(var(--lip) + var(--h) * .86); --s: clamp(18px, calc(var(--h) * .11), 40px)`；气泡显示时**收进气泡名签胶带里**替换 `✦`（`--s:14px`）。
2. 面板：标题栏 `#soulMini`（14px）；对话 Tab 中正在生成的那条消息头像旁（20px）；设置供应商行（14px）。

**DOM**

```html
<span class="soulcross" data-state="thinking" style="--s:28px">
  <i class="sc-star"></i>
  <b style="--k:0"><u></u></b><b style="--k:1"><u></u></b><b style="--k:2"><u></u></b>
</span>
```

**CSS（完整可用）**

```css
.soulcross { --s:28px; --T:1.5s; --r:calc(var(--s) * .62); --ry:calc(var(--s) * .2);
  --core: var(--fs-rose); --halo: var(--fs-neon);
  position:relative; display:inline-block; width:var(--s); height:var(--s); flex-shrink:0; pointer-events:none;
  opacity:0; scale:.6; transition: opacity 200ms var(--ease-out), scale 260ms var(--ease-spring); }
.soulcross:not([data-state=idle]) { opacity:1; scale:1; }

/* 十字星：竖长横短的十字架形四芒星 */
.sc-star { position:absolute; inset:0; z-index:2;
  clip-path: polygon(50% 0, 57% 40%, 86% 50%, 57% 60%, 50% 100%, 43% 60%, 14% 50%, 43% 40%);
  background: radial-gradient(circle, var(--fs-soul) 0 14%, var(--core) 38%, var(--fs-magenta) 78%);
  filter: drop-shadow(0 0 calc(var(--s) * .12) var(--halo));
  animation: scBreathe 1.8s ease-in-out infinite; }
@keyframes scBreathe { 50% { scale:.84; opacity:.85; } }

/* 灵魂微光：外层 b 管 X 位移 + 前后层级；内层 u 管 Y 位移 + 景深缩放 */
.soulcross b { --d: calc(var(--T) * var(--k) / -3);   /* 3 缕微光等相位分布，T 变化时自动重算 */
  position:absolute; left:50%; top:50%; width:0; height:0;
  animation: scX calc(var(--T) / 2) ease-in-out infinite alternate, scZ var(--T) linear infinite;
  animation-delay: var(--d), var(--d); }
.soulcross u { position:absolute; width:calc(var(--s) * .2); height:calc(var(--s) * .2); margin:calc(var(--s) * -.1) 0 0 calc(var(--s) * -.1);
  border-radius:50%; background: radial-gradient(circle at 40% 38%, var(--fs-soul), var(--core) 45%, transparent 72%);
  box-shadow: 0 0 calc(var(--s) * .18) var(--halo);
  animation: scY calc(var(--T) / 2) ease-in-out infinite alternate;
  animation-delay: calc(var(--d) - var(--T) / 4); }
@keyframes scX { from { translate: calc(var(--r) * -1) 0; } to { translate: var(--r) 0; } }
@keyframes scY { from { translate: 0 calc(var(--ry) * -1); scale:.5; opacity:.4; } to { translate: 0 var(--ry); scale:1; opacity:1; } }
@keyframes scZ { 0%, 49.99% { z-index:3; } 50%, 100% { z-index:1; } }

/* —— 状态 —— */
/* thinking：等待首 token / 请求中 —— 默认配置 */
.soulcross[data-state=thinking] { --T:1.5s; }

/* streaming：输出中 —— 轨道加快、星芒随 token 闪烁
   JS 每收到一个 chunk：el.classList.remove('tick'); void el.offsetWidth; el.classList.add('tick');（节流到 ≥120ms 一次） */
.soulcross[data-state=streaming] { --T:.9s; }
.soulcross[data-state=streaming].tick .sc-star { animation: scFlare 180ms var(--ease-out); }
@keyframes scFlare { 40% { scale:1.25; filter: drop-shadow(0 0 calc(var(--s) * .3) var(--halo)); } }

/* working：在调用工具 / CLI 执行中 —— 十字以 45° 棘轮步进，像钟摆在拨动 */
.soulcross[data-state=working] { --T:2.2s; }
.soulcross[data-state=working] .sc-star { animation: scRatchet 1.6s var(--ease-snap) infinite; }
@keyframes scRatchet { 0%{rotate:0} 15%,25%{rotate:45deg} 40%,50%{rotate:90deg} 65%,75%{rotate:135deg} 90%,100%{rotate:180deg} }

/* waiting：需要用户确认 —— 壁灯暖橙、微光定格、轻轻上下浮动 */
.soulcross[data-state=waiting] { --core: var(--fs-lantern); --halo: #ff9b6b; }
.soulcross[data-state=waiting] b, .soulcross[data-state=waiting] u { animation-play-state: paused; }
.soulcross[data-state=waiting] .sc-star { animation: scBob 1.2s ease-in-out infinite; }
@keyframes scBob { 50% { translate: 0 calc(var(--s) * -.08); } }

/* done：完成 —— 一次性爆闪，微光向外飞散，700ms 后 JS 切回 idle */
.soulcross[data-state=done] .sc-star { animation: scDone 700ms var(--ease-out) forwards; }
.soulcross[data-state=done] u { animation: scScatter 600ms var(--ease-out) forwards; }
.soulcross[data-state=done]::after { content:""; position:absolute; inset:0; border-radius:50%; border:1px solid var(--fs-rose);
  animation: scRing 600ms var(--ease-out) forwards; }
@keyframes scDone { 30% { scale:1.5; rotate:45deg; } 100% { scale:0; rotate:90deg; opacity:0; } }
@keyframes scScatter { to { scale:1.6; opacity:0; translate: 0 calc(var(--s) * -.5); } }
@keyframes scRing { from { scale:.4; opacity:1; } to { scale:2.2; opacity:0; } }

/* error：失败 —— 变成血红色，横向抖两下，微光坠落；保留暗红静态星 3s 后 idle */
.soulcross[data-state=error] { --core: var(--fs-blood); --halo: rgba(179,18,61,.6); }
.soulcross[data-state=error] .sc-star { animation: scShake 360ms linear 2; }
.soulcross[data-state=error] u { animation: scFall 500ms var(--ease-in) forwards; }
@keyframes scShake { 25% { translate: -2px 0; } 75% { translate: 2px 0; } }
@keyframes scFall { to { translate: 0 var(--s); opacity:0; } }

.reduced .soulcross b, .reduced .soulcross u { display:none; }   /* 减少动态：只保留静态彩色星 */
```

**状态来源映射**（给 Carbon/Astra 对接数据流用）

| 状态 | 触发 | 桌宠同时做什么 |
|---|---|---|
| idle | 无任务 | — |
| thinking | 已发请求，尚未收到首 token | 切换到"托腮/思考"待机（无锁定时） |
| streaming | 正在收 token | 显示气泡，逐字浮现（28ms/字，单页上限 900ms） |
| working | CLI 智能体在执行工具/命令 | 铭牌名称换成 `调酒中…`（斜体 `--fs-dim`） |
| waiting | CLI 请求授权 / 需要用户输入 | 气泡："这杯要加冰吗？"并让 dock 微微发光 |
| done | 一轮完成 | 播放 1 次 `YES_A_*` 或待机 09 |
| error | 超时、额度耗尽或网络错误 | 气泡显示简短原因，30% 概率配一句吐槽原声 |

---

## 6. 桌宠演出视觉规范

### 6.1 对话气泡 `#talk` 升级

```css
#talk {
  min-width:160px; max-width:min(calc(100vw - 18px), 360px);
  padding: 2px 4px 0;                             /* 加上 14px 撕边 border，实际内边距 16/18/14，与旧版接近 */
  color: var(--fs-bone); background:none; outline:none; border-radius:0; box-shadow:none;
  border:solid transparent; border-width:14px;
  border-image: url(../assets/ui6/talk_box.png) 30 fill / 14px stretch;
  filter: drop-shadow(0 4px 10px rgba(8,2,10,.5));
  opacity:0; transform: translateY(6px) scale(.97); transform-origin: 50% 100%;
  transition: opacity 160ms var(--ease-out), transform 260ms var(--ease-spring);
}
#talk.show { opacity:1; transform:none; }
#talk.leaving { transition: opacity 130ms var(--ease-in), transform 130ms var(--ease-in); transform: translateY(3px) scale(.985); }
/* 尾巴：浅灰外沿 + 炭黑内芯的两层三角，和撕边纸的灰边对应 */
#talk::before, #talk::after { content:""; position:absolute; left:calc(50% - 9px); width:18px; height:13px; border:0; box-shadow:none; transform:none;
  clip-path: polygon(0 0, 100% 0, 40% 100%); }
#talk::before { bottom:-26px; background: var(--fs-edge); }
#talk::after  { bottom:-24px; left:calc(50% - 7.5px); width:15px; height:11px; background:#2c282c; }
/* 名签：洋红撕边胶带，略微倾斜 */
#caption { left:2px; top:-26px; padding:3px 14px 4px 12px; border-radius:0; box-shadow:none;
  background:url(../assets/ui6/obi_fam.png) center/100% 100% no-repeat; color:var(--fs-void);
  font: 700 11px/1.2 var(--ff-ui); letter-spacing:.2em; rotate:-2deg; display:flex; gap:6px; align-items:center; }
#zh { font-size: clamp(15px, 4.2vw, 17px); font-weight:500; line-height:1.6; letter-spacing:.02em; }
#ja { color:#d6b3c2; font-size:12px; margin-top:4px; }
/* 翻页：官方"等待"标记，有下一页时上下跳动 */
#pips { position:absolute; right:-2px; bottom:-8px; background:none; font:600 10px var(--ff-num); color:var(--fs-dim); letter-spacing:.06em; display:flex; gap:4px; align-items:center; }
#pips::after { content:""; width:19px; height:9px; background:url(../assets/ui6/wait.png) center/contain no-repeat; animation: waitBob 900ms ease-in-out infinite; }
@keyframes waitBob { 50% { translate: 0 2px; } }
```

- **翻页**：文字层交叉淡化 120ms，不重新播放整个气泡的入场动画。
- **气泡锚点**（2D）：`bottom = lip + h + 18px`（给尾巴和名签留空间）；水平居中于窗口；窗口宽 < 气泡宽 + 18 时按左右夹紧，尾巴的 `left` 改成指向 `figure` 中线（用 JS 写 `--tail-x`）。
- **气泡锚点**（Q 版）：见 §6.4。
- 点击粒子：字符从 `✦✧♥` 改为 `✚ ✦ •`，颜色在 `--fs-rose / --fs-bone / --fs-magenta` 中随机；数量保持 4，移动距离从 42 改为 36px。
- 睡眠 `z`：颜色 `--fs-bone`，描边阴影改为 `--fs-violet`，字体用 `--ff-display`。
- **悬停描边**：命中 mask 时给 `#figure` 加 `filter: drop-shadow(0 0 1.5px rgba(245,179,198,.6)) drop-shadow(0 0 6px rgba(255,82,212,.18))`，过渡 180ms。这是"可以互动"的唯一提示，强度不要再加。

### 6.2 2D 立绘模式：微动与物理参数

**图层结构**（新增 `#rig` 承载物理变换，避免和 `#figure` 已有的 `translateX(-50%)` 冲突）

```html
<div id="rig"><div id="figure">…video×2, mouth, dream…</div></div>
```

```css
#rig { position:absolute; inset:0; transform-origin: 50% calc(100% - var(--lip)); /* 支点：脚底中点 */
  rotate: var(--rot, 0deg); scale: var(--sx, 1) var(--sy, 1); translate: var(--tx, 0px) var(--ty, 0px); will-change: rotate, scale, translate; }
```

所有物理效果由 JS 写入 `--rot/--sx/--sy/--tx/--ty`，用 rAF 驱动的半隐式欧拉弹簧（dt 夹在 ≤ 1/30s）：
`v += (-k·(x − target) − c·v)·dt;  x += v·dt`

| 效果 | 目标值 | k | c | ζ | 说明 |
|---|---|---|---|---|---|
| **呼吸** | `sy: 1 ↔ 1.006`，`sx: 1 ↔ 0.997` | — | — | — | CSS 关键帧 3.8s ease-in-out，不走弹簧；`reduced` 时关闭 |
| **悬停倾向** | `rot = clamp((cursorX − cx)/figW × 2.4, −1.4, 1.4)°` | 90 | 16 | .84 | 只在 hover 时生效，离开后回到 0 |
| **单击·头** | 冲击 `sx 1.045 / sy 0.955` | 300 | 16 | .46 | 约 380ms 回稳，会有 1 次回弹 |
| **单击·角** | 冲击 `rot ±2.2°`（朝点击侧） | 260 | 12 | .37 | 像被弹了一下 |
| **单击·脸** | 冲击 `ty −4px` | 280 | 18 | .54 | 小幅向上一跳 |
| **摸头（长按）** | 持续 `sy 0.975`，并随光标左右移动 `rot ±1°` | 140 | 20 | .85 | 松开后回弹 |
| **拿起（拖拽开始）** | 预备动作：90ms 内 `sx .97 / sy 1.04` | 260 | 22 | .68 | 再进入拖拽弹簧 |
| **拖拽倾斜** | `rot = clamp(−vx × 0.018, −10, 10)°`，支点改为**头顶** `50% 8%`（像被拎着） | 170 | 16 | .61 | vx 取窗口在最近 48ms 内的速度（px/s） |
| **拖拽拉伸** | `sy = 1 + clamp(speed/2600, 0, .07)`，`sx = 1 − (sy−1)·.6` | 260 | 26 | .81 | — |
| **落地挤压** | 冲击 `sx 1 + .10a / sy 1 − .10a`，`a = clamp(vy/1800, .25, 1)` | 320 | 18 | .50 | 约 450ms；同时扬起 3 个尘埃粒子（`--fs-ash` 30% 透明，横向散开 ±18px） |
| **甩抛** | 松手速度 > 1100px/s 时触发：窗口惯性 `v *= 0.90`/16ms；不是贴底停靠时施加重力 `g = 2600px/s²`；地面反弹系数 0.32，墙面 0.40；`|v| < 40` 时停止；最大位移 = 工作区宽的 60% | — | — | — | 由主进程 `setBounds` 驱动 |

**物理手感档位**（设置·形态卡）：所有冲击幅度乘以 `关 0 / 轻柔 0.6 / 标准 1 / 活泼 1.35`；"关"等同于 `reduced` 下的物理部分。

**视频交叉淡化**（解决 §2.4 第 2 条"硬切"）

```css
video { opacity:0; transition: opacity 140ms linear; }
video.front { opacity:1; }
.sleep-fade video { transition-duration: 260ms; }
```

- `stage.js` 的 `swap()`：给新 channel 加 `.front` 后，**旧 channel 继续播放**，等 `transitionend`（或 160ms 兜底）后再 `pause()`、移除 `src`。两个 video 叠在一起时，新的放上层（`z-index:2`）。
- 淡化期间隐藏口型 `#mouth`（opacity 0，80ms），新片首帧就绪后再显示。
- 时长规则：待机 ↔ 待机 140ms；动作 → 待机 180ms；入睡/醒来 260ms；`reduced` 模式 100ms（淡化不算运动，保留）。
- 待机间隔从 `11s × (0.7~1.7)` 调整为 **`7–12s` 均匀分布**；同一姿势至少隔 3 次才会再出现。

### 6.3 形态切换动效（2D ⇄ Q 版）

总时长 ~440ms，全程角色不可点击：

| 阶段 | 时间 | 动作 |
|---|---|---|
| 收 | 0–180ms | 当前形态 `scale 1 → .62`、`opacity 1 → 0`，`--ease-in`；胸口位置（`bottom: lip + h·.45`）出现一圈灵魂烟环：`border:2px solid var(--fs-rose)` 圆环，`scale .3 → 1.6` 同时淡出，再加 6 个 `✚` 粒子 |
| 换 | 180ms | 切换资源，调用 `layout()` 重算窗口尺寸（底边锚点不变） |
| 出 | 180–440ms | 新形态 `scale .4 → 1.08 → 1`、`opacity 0 → 1`，`--ease-spring`；落地时触发一次小幅"落地挤压"（a = .35） |

### 6.4 Q 版小人模式：舞台规范（素材待 Google Flow 产出）

**素材要求（给美术管线）**：透明 WebM（VP9 alpha）或 animated WebP，**统一画布 512×512，24fps**；脚底基线固定在 `y = 450`（87.9%），角色水平中心 `x = 256`；头顶最高点 ≤ `y = 40`；每段循环片首尾 4 帧对齐中性待机姿势（借鉴白龙）。

| 舞台参数 | 值 |
|---|---|
| 舞台尺寸 `--q` | 默认 **168px**，范围 120–260（滚轮步进 8px） |
| 舞台 | 正方形 `--q × --q`，`object-fit: contain` |
| 地面线 | 舞台顶 + `0.879q` |
| 窗口 | 宽 `max(318, q·1.4 + 16)`，高 `q + lip_q + headroom`，其中 `lip_q = max(20, round(q·.11))`、`headroom = clamp(116, q·.7, 156)` |
| 投影 | 椭圆 `width .46q / height .07q`，中心在地面线；`radial-gradient(closest-side, rgba(10,4,12,.5), transparent)`；跳起高度为 y 时 `scale = 1 − y/(q·.8)`、`opacity = .5·scale` |
| 底座 | 迷你铭牌：宽 `q·1.05`，高 `lip_q`，只显示 `✚` 加名字缩写 `F·S`；dock 键尺寸同比缩小，最小 24px |
| 气泡锚点 | 气泡底 = 舞台顶 + `0.10q`（头顶上方）；尾巴的 `--tail-x = 50% + facing·0.06q`（facing = ±1，跟随朝向）；气泡 max-width 300px |
| 灵魂十字星 | 头顶右侧：`left: 50% + .22q; bottom: lip_q + .92q; --s: clamp(16px, .14q, 32px)` |
| 星盘半径 | 与 2D 相同（62px），Q 版窗口宽度至少 318，放得下 |

**Q 版物理（比 2D 更"弹"）**

| 效果 | 参数 |
|---|---|
| 待机弹跳 | `ty: 0 ↔ −0.02q`，周期 1.4s，`ease-in-out`；与呼吸二选一（Q 版用弹跳） |
| 单击 | 起跳 `ty −0.12q`，滞空 320ms（抛物线）；起跳前预压 `sx 1.12 / sy .88`（70ms）；落地挤压 `sx 1.16 / sy .86` → 弹簧 k=340, c=16 (ζ .43) |
| 拖拽 | 倾斜上限 ±14°，k=150, c=12（更像钟摆）；拉伸上限 .10 |
| 落地 | 挤压 `1.18 / .82`，配 3 颗尘埃 |
| 走动（P2） | 速度 40px/s，每 2 帧一次 `ty` 2px 颠簸；碰到屏幕边缘转身（`scaleX −1` 翻转在 120ms 内完成，期间 `sx` 先缩到 .2） |

---

## 7. 动效节奏总表（速查）

| 元素 | 进入 | 退出 | 备注 |
|---|---|---|---|
| 气泡 | 160ms 淡入 + 260ms 弹簧 `scale .97→1, y 6→0` | 130ms | 翻页时文字交叉淡化 120ms |
| 星盘 | hub 200ms 弹簧；节点 260ms 弹簧，逐个延迟 18ms | 110ms，无延迟 | 外圈刻度 24s 一圈 |
| dock | 140ms 淡入 + `y 3→0` | 140ms | 隐藏延迟 220ms |
| 快聊条 | 同气泡 | 同气泡 | 发送后变形为回复气泡 |
| 探头滑动 | 弹簧 k220 c26（≈320ms） | 同 | 主进程驱动 |
| 面板 | 200ms `y 8→0, scale .985→1` | 120ms | 主进程延迟 130ms 再 hide |
| Tab 内容 | 220ms，`x ±12→0` | — | 胶带指示器 300ms 弹簧 |
| 抽屉 | 320ms `y 100%→0` | 220ms | 遮罩 200ms |
| 卡片展开 | 260ms `grid-rows 0fr→1fr` | 200ms | 箭头旋转 90° |
| Toast | 220ms `scaleX .6→1` | 160ms 淡出 | 停留 2.2s |
| 视频切换 | 140ms 交叉淡化 | — | 睡/醒 260ms |
| 印章获得 | 260ms 弹簧 `scale 1.4→1, rotate −12→−4°` | — | — |

**全局降级**：`.reduced` 或系统"减少动态"时，所有位移/缩放/旋转动画都关闭；保留 ≤100ms 的透明度过渡；灵魂十字星显示静态星；物理全部关闭；探头改为直接定位，不做滑动动画。

---

## 8. 可读性与可用性底线

- 点击热区：面板内 ≥ 28×28px；dock 键 ≥ 26×24px（lip 最小 24px）；星盘节点 38px。
- 所有图标按钮都要有 `aria-label` 和 `title`（标题里写快捷键）。
- 所有可聚焦元素都要有 `:focus-visible` 2px `--fs-rose` 焦点环；Tab 栏用 `role=tablist`，支持方向键。
- 撕边纹理只用在**容器**上，文字永远落在纯色区域（`talk_box` 的内芯是均匀的炭灰，已验证）。
- 气泡最多 4 行，超过就分页；中文单行最多约 20 个字（360px / 17px）。
- 面板内不出现水平滚动条（分类芯片行除外，它用 `overflow-x:auto` + 两端 16px 渐隐遮罩）。
- 数字（计时、额度、次数）一律等宽数字，避免跳动。

---

## 9. 落地优先级与验收清单（给 Astra）

### P0（本轮必须完成）
1. 新建 `theme.css`（§1）；运行切片脚本生成 `app/assets/ui6/`（§1.6）；删除死文件 `style.css` 的引用（它本来就没被引用）。
2. 面板 4 Tab 骨架与路由映射（§4.1–4.3），删除旧的 8 页导航、返回、齿轮、页脚；吧台/对话/典藏/设置先迁移现有功能，**不丢功能**。
3. 右键 → 十字星盘（§3.1），dock 收敛为 4 键 + 铭牌换装（§3.2）。
4. 气泡换装（§6.1）+ 视频交叉淡化（§6.2）。
5. 灵魂十字星组件（§5），先接到 DeepSeek 对话的请求/流式/完成/错误 4 个状态上。
6. 全局热键 `Ctrl+Alt+F / P`。

### P1
- 快聊条 + 读剪贴板（§3.4）；`#rig` 物理：悬停倾向、单击挤压、拖拽倾斜、落地挤压（§6.2）；贴边探头（§3.3）；锁定姿势；709 条原声虚拟列表；额度胶囊与供应商分段（数据先用占位，等 Carbon/Codex 的接入层）；面板"点桌宠不失焦关闭"。

### P2
- 甩抛物理；Q 版模式与形态切换动效（等素材）；底部冒头；本地哥特字体；全屏改为探头；姿势缩略图离线生成；剧透折叠。

### 验收清单
- [ ] 从桌宠出发，任何功能 ≤ 2 次点击可达（星盘或底座 1 次 + Tab/控件 1 次）。
- [ ] §2.4 矩阵中标为"删除"的入口全部消失；同一功能在桌宠本体上最多 1 个入口。
- [ ] 视频切换不再出现"定格→跳帧"（逐帧录屏可以看到 140ms 的交叠）。
- [ ] 洋红面积 ≤ 8%（截图取色统计），正文对比度 ≥ 7:1。
- [ ] 最小窗口（size=160，窗口 318×300）里星盘、气泡、快聊条都不被裁切。
- [ ] `reduced` 开启后没有任何位移动画，CPU 占用不高于当前版本。
- [ ] 面板高度 520 时进入紧凑模式，内容不溢出。
- [ ] 所有新增贴图只从 `app/assets/ui6/` 加载，CSP 无报错。

---

## 10. 待 Carbon 决策 / 依赖项

1. **Q 版素材来源与时间**：规格已定（512 画布、基线 450），需要确认由谁通过 Google Flow 产出、首批动作有哪些（建议：待机、眨眼、被点、拎起、落地、睡觉、开心、思考 8 段）。
2. **智能体状态数据源**：GPT(Codex CLI) / Gemini CLI 的 `thinking/working/waiting` 怎么从子进程输出里解析出来，需要接入层给出统一事件 `agent:state {provider, state, detail}`。
3. **额度数据**：各 CLI 订阅模式能不能拿到剩余额度？拿不到时胶囊显示"—"加"重置时间未知"，UI 已兼容这种情况。
4. **快聊/读剪贴板的隐私文案**：建议首次使用时弹一次说明"只在你点击时读取，不会保存"。
