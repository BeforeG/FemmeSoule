# -*- coding: utf-8 -*-
import json, os

# 1) 补 SYS 中文
p = r"app/assets/voices.json"
ZH = {
    "SYS_STARTUP_000": "契约成立。",
    "SYS_STARTUP_010": "欢迎来到地狱。",
    "SYS_NEWGAME_000": "跨过此门者，将一切绝望都舍弃吧。",
    "SYS_CONTINUE_000": "一直、一直在等你哦。",
    "SYS_CONTINUE_010": "刚才一直在谁那里？",
    "SYS_CONTINUE_020": "比起现实，跟我在一起的地狱更好，对吧？",
    "SYS_SETTINGS_000": "设置。",
    "SYS_SETTINGS_010": "随你喜欢哦？",
    "SYS_SETTINGS_020": "按你的喜好来。",
    "SYS_SETTINGS_030": "想动哪里呢？",
    "SYS_EXIT_000": "……我就不行吗……？",
    "SYS_EXIT_010": "……还会再来陪我玩吧……？",
    "SYS_EXIT_020": "……我在地狱等你哦……？",
    "SYS_POSE_000": "怎么怎么？",
    "SYS_POSE_010": "怎么了？",
    "SYS_POSE_020": "好啊，我等你。",
    "SYS_POSE_030": "这是小休息呢。",
    "SYS_POSE_040": "在想事情吗？",
}
data = json.load(open(p, encoding="utf-8"))
n = 0
for v in data:
    if v["id"] in ZH and not (v.get("zh") or "").strip():
        v["zh"] = ZH[v["id"]]
        n += 1
json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("zh patched", n)

# 2) 气泡样式 / 宽度
p = r"app/renderer/style.css"
s = open(p, encoding="utf-8").read()
s = s.replace("""#bubble {
  position: absolute;
  opacity: 0;""", """#bubble {
  position: absolute;
  min-width: 240px;
  max-width: 580px;
  padding: 8px 14px 9px;
  opacity: 0;""")
s = s.replace("  font-size: 16px;\n  line-height: 1.75;", "  font-size: 17px;\n  line-height: 1.8;")
open(p, "w", encoding="utf-8").write(s)

# 3) 气泡宽度估算 + 调试钩子
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()
s = s.replace("const width = clamp(90 + (text ? text.length : 0) * 17, 260, maxW);",
              "const width = clamp(120 + (text ? text.length : 0) * 18, 280, maxW);")
s = s.replace("""    window.__FSD = A; // 调试""", """    window.__FSD = A; // 调试
    window.__fsdOpenMenu = (x, y) => openMenu(x || 240, y || 320);
    window.__fsdOpenSettings = () => openSettings();
    window.__fsdSetDrunk = (v) => setDrunk(v);
    window.__fsdDrink = () => actDrink();
    window.__fsdSay = (id) => { const v = A.voiceById.get(id); if (v) actTalk(v); };""")
open(p, "w", encoding="utf-8").write(s)
print("renderer patched")

# 4) main：截图变体 --shot=menu / meter / settings / size
p = r"app/main.js"
s = open(p, encoding="utf-8").read()
s = s.replace("const IS_SHOT = process.argv.includes('--shot');",
"""const SHOT_ARG = process.argv.find(a => a.startsWith('--shot'));
const IS_SHOT = !!SHOT_ARG;
const SHOT_VARIANT = SHOT_ARG && SHOT_ARG.includes('=') ? SHOT_ARG.split('=')[1] : 'idle';""")
s = s.replace("""  if (IS_SHOT) {
    setTimeout(async () => {
      try {""", """  if (IS_SHOT) {
    setTimeout(async () => {
      try {
        if (SHOT_VARIANT === 'menu') {
          await win.webContents.executeJavaScript('window.__fsdOpenMenu && window.__fsdOpenMenu(180, 330)');
          await new Promise(r => setTimeout(r, 700));
        } else if (SHOT_VARIANT === 'settings') {
          await win.webContents.executeJavaScript('window.__fsdOpenSettings && window.__fsdOpenSettings()');
          await new Promise(r => setTimeout(r, 500));
        } else if (SHOT_VARIANT === 'meter') {
          await win.webContents.executeJavaScript('window.__fsdSetDrunk && window.__fsdSetDrunk(64)');
          await new Promise(r => setTimeout(r, 700));
        } else if (SHOT_VARIANT.startsWith('size')) {
          const S = Number(SHOT_VARIANT.slice(4)) || 300;
          const layout = await ipcMain.invoke('set-size', null, S).catch(() => null);
          win.webContents.send('layout', layout || layoutFromS(S));
          await new Promise(r => setTimeout(r, 800));
        }""")
open(p, "w", encoding="utf-8").write(s)
print("main patched")

# 5) start.bat
open(r"app/start.bat", "w", encoding="utf-8", newline="\r\n").write(
"""@echo off
cd /d "%~dp0"
set ELECTRON_RUN_AS_NODE=
if not exist "node_modules\\electron\\dist\\electron.exe" (
  echo [Femme Soule] 先安装依赖：npm install
  pause
  exit /b 1
)
"%~dp0node_modules\\electron\\dist\\electron.exe" . --no-sandbox %*
""")
print("start.bat written")
