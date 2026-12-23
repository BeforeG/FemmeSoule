# -*- coding: utf-8 -*-
# 1) updateMeter 里给数字/酒杯补上随尺寸的高度
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()
s = s.replace("""    const s = String(Math.round(A.drunk));
    meterDigits.innerHTML = '';
    for (const ch of s) {
      const img = document.createElement('img');
      img.src = `../assets/ui/n2_${ch}.png`;
      img.alt = ch;
      meterDigits.appendChild(img);
    }""",
"""    const s = String(Math.round(A.drunk));
    const dH = Math.max(14, Math.round((A.layout ? A.layout.charH : 420) * 0.064));
    meterDigits.innerHTML = '';
    for (const ch of s) {
      const img = document.createElement('img');
      img.src = `../assets/ui/n2_${ch}.png`;
      img.alt = ch;
      img.style.height = dH + 'px';
      meterDigits.appendChild(img);
    }""")
open(p, "w", encoding="utf-8").write(s)
print("renderer patched")

# 2) CSS：设置里的屏幕按钮
p = r"app/renderer/style.css"
s = open(p, encoding="utf-8").read()
s = s.replace("""#settings .set-btnrow {""", """#settings #setScreens { display: flex; gap: 4px; }
#settings #setScreens .set-btn { padding: 3px 8px; }
#settings .set-btnrow {""")
open(p, "w", encoding="utf-8").write(s)
print("css patched")

# 3) main：全屏日志 + --demo-quit 测试参数
p = r"app/main.js"
s = open(p, encoding="utf-8").read()
s = s.replace("const SHOT_VARIANT = SHOT_ARG && SHOT_ARG.includes('=') ? SHOT_ARG.split('=')[1] : 'idle';",
"""const SHOT_VARIANT = SHOT_ARG && SHOT_ARG.includes('=') ? SHOT_ARG.split('=')[1] : 'idle';
const DEMO_QUIT_ARG = process.argv.find(a => a.startsWith('--demo-quit='));
const DEMO_QUIT = DEMO_QUIT_ARG ? Number(DEMO_QUIT_ARG.split('=')[1]) || 0 : 0;""")
s = s.replace("""function setHiddenByFullscreen(hide) {
  if (!win || win.isDestroyed()) return;""",
"""function setHiddenByFullscreen(hide) {
  console.log('[fullscreen]', hide);
  if (!win || win.isDestroyed()) return;""")
s = s.replace("""  startCursorPoll();
  startFullscreenHelper();
  if (IS_SHOT) shotRun();""",
"""  startCursorPoll();
  startFullscreenHelper();
  if (IS_SHOT) shotRun();
  if (DEMO_QUIT > 0) setTimeout(() => { quitting = true; app.quit(); }, DEMO_QUIT);""")
open(p, "w", encoding="utf-8").write(s)
print("main patched")
