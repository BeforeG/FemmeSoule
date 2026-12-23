# -*- coding: utf-8 -*-
p = r"app/win32.js"
s = open(p, encoding="utf-8").read()
s = s.replace("""const SetCursorPos = user32.func('bool __stdcall SetCursorPos(int x, int y)');""",
"""const SetCursorPos = user32.func('bool __stdcall SetCursorPos(int x, int y)');
const GetAsyncKeyState = user32.func('int16 __stdcall GetAsyncKeyState(int vKey)');""")
s = s.replace("""module.exports = { snapshot, clickAt, setCursor:""",
"""function leftDown() {
  try { return (GetAsyncKeyState(0x01) & 0x8000) !== 0; } catch (e) { return false; }
}

module.exports = { snapshot, clickAt, leftDown, setCursor:""")
open(p, "w", encoding="utf-8").write(s)
print("win32 async key")

p = r"app/main.js"
s = open(p, encoding="utf-8").read()

# drag 超时缩短 + 结束时恢复
s = s.replace("if (Date.now() - drag.startedAt > 60000) { drag = null; startCursorPoll(); return; }",
              "if (Date.now() - drag.startedAt > 15000) { console.log('[drag] timeout'); drag = null; startCursorPoll(); return; }\n    if (!win32.leftDown()) { console.log('[drag] button up -> end'); const b = win.getBounds(); drag = null; startCursorPoll(); win.webContents.send('drag-cancel'); return; }")

# watchdog：光标轮询停摆/拖拽未结束/交互卡死自愈
s = s.replace("""    if (win.isVisible()) {
      if (cfg.alwaysOnTop !== false && !win.isAlwaysOnTop()) {
        console.log('[watchdog] reassert topmost');
        reassertTop();
      }
      pokeCursor();
    }""",
"""    if (win.isVisible()) {
      if (cfg.alwaysOnTop !== false && !win.isAlwaysOnTop()) {
        console.log('[watchdog] reassert topmost');
        reassertTop();
      }
      // 拖动过程中鼠标已经松开（pointerup 丢失）→ 立即结束拖动
      if (drag && !win32.leftDown()) {
        console.log('[watchdog] drag stuck -> end');
        try {
          const b = win.getBounds();
          const wa = workArea();
          if (Math.abs((b.y + b.height) - (wa.y + wa.height)) < 64) {
            cfg.dock = 'bottom'; cfg.x = clampX(b.x, wa, b.width); cfg.y = null;
          } else { cfg.dock = 'free'; cfg.x = b.x; cfg.y = b.y; }
          saveCfg(); applyBounds(); broadcastCfg();
        } catch (e) { }
        drag = null;
        startCursorPoll();
        win.webContents.send('drag-cancel');
      }
      // 光标轮询意外停掉（例如拖动后没收到 drag-end）→ 重启
      if (!cursorTimer && !drag) {
        console.log('[watchdog] restart cursor poll');
        startCursorPoll();
      }
      pokeCursor();
    }""")
open(p, "w", encoding="utf-8").write(s)
print("main watchdog drag self-heal")

# renderer：失焦/取消时清掉所有指针状态，避免滑杆/拖动卡住
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()
s = s.replace("""    window.addEventListener('pointerup', () => { if (A.music.dragging) A.music.dragging = false; });""",
"""    window.addEventListener('pointerup', () => { if (A.music.dragging) A.music.dragging = false; });
    window.addEventListener('pointercancel', () => {
      A.music.dragging = false;
      if (A.dragging) { A.dragging = false; document.body.classList.remove('dragging'); window.fsd.dragEnd(); }
      closeMenu();
    });
    window.addEventListener('blur', () => {
      // 点击外部/失焦时，滑杆和拖动状态可能停在“按下”状态，全部复位
      document.querySelectorAll('input, button, textarea').forEach(el => { try { el.blur(); } catch (e) { } });
      A.music.dragging = false;
      if (A.dragging) { A.dragging = false; document.body.classList.remove('dragging'); window.fsd.dragEnd(); }
      A.down = null;
    });
    document.addEventListener('pointerup', () => { A.down = null; }, true);
    document.addEventListener('pointerdown', () => { A.down = Date.now(); }, true);""")
s = s.replace("""      if (A.dragging) {
        A.dragging = false;
        document.body.classList.remove('dragging');
        window.fsd.dragEnd();
        closeMenu();""",
"""      if (A.dragging) {
        A.dragging = false;
        document.body.classList.remove('dragging');
        window.fsd.dragEnd();
        closeMenu();""")
open(p, "w", encoding="utf-8").write(s)
print("renderer pointer cleanup")
