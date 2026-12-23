# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

# 拖拽时捕获指针，避免移出窗口丢 pointerup
s = s.replace("""      down = { x: e.clientX, y: e.clientY, moved: false };
      window.addEventListener('pointermove', onMove);""",
"""      down = { x: e.clientX, y: e.clientY, moved: false };
      try { document.documentElement.setPointerCapture(e.pointerId); } catch (err) {}
      window.addEventListener('pointermove', onMove);""")

# 调试钩子：命中测试 / 音频状态
s = s.replace("""    window.__fsdSay = (id) => { const v = A.voiceById.get(id); if (v) actTalk(v); };""",
"""    window.__fsdSay = (id) => { const v = A.voiceById.get(id); if (v) actTalk(v); };
    window.__fsdHit = (x, y) => ({ char: hitChar(x, y), inter: interactiveAt(x, y) });
    window.__fsdState = () => ({
      clip: A.layer.current, mode: A.mode, drunk: A.drunk, masks: A.masks.size,
      talking: !!(A.audio && !A.audio.paused),
      audioErr: A.audio ? (A.audio.error ? A.audio.error.code : null) : 'none',
      audioDur: A.audio ? A.audio.duration : null,
      mouth: getComputedStyle(mouth).opacity,
    });""")
open(p, "w", encoding="utf-8").write(s)
print("renderer patched")

# main：命中测试截图变体 hit
p = r"app/main.js"
s = open(p, encoding="utf-8").read()
s = s.replace("""        } else if (SHOT_VARIANT.startsWith('size')) {""",
"""        } else if (SHOT_VARIANT === 'hit') {
          const probe = await win.webContents.executeJavaScript(`JSON.stringify({
            state: window.__fsdState(),
            center: window.__fsdHit(418, 380),
            face: window.__fsdHit(418, 250),
            topleft: window.__fsdHit(40, 60),
            barArea: window.__fsdHit(418, 628),
            outside: window.__fsdHit(10, 10),
            rect: document.getElementById('pet').getBoundingClientRect().toJSON(),
          })`).catch(e => 'probe fail: ' + e.message);
          console.log('PROBE', probe);
          await new Promise(r => setTimeout(r, 300));
        } else if (SHOT_VARIANT.startsWith('size')) {""")
# drag 兜底：60s 无 drag-end 自动结束
s = s.replace("""  drag = { cursor0: p, win0: { x: b.x, y: b.y } };""",
"""  drag = { cursor0: p, win0: { x: b.x, y: b.y }, startedAt: Date.now() };""")
s = s.replace("""  cursorTimer = setInterval(() => {
    if (!drag || !win) return;
    const q = screen.getCursorScreenPoint();""",
"""  cursorTimer = setInterval(() => {
    if (!drag || !win) return;
    if (Date.now() - drag.startedAt > 60000) { drag = null; startCursorPoll(); return; }
    const q = screen.getCursorScreenPoint();""")
open(p, "w", encoding="utf-8").write(s)
print("main patched")
