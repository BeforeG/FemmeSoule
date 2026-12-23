# -*- coding: utf-8 -*-
import io

# ---------- main.js ----------
p = r"app/main.js"
s = open(p, encoding="utf-8").read()

s = s.replace("""  let last = -1;
  cursorTimer = setInterval(() => {
    if (!win || win.isDestroyed() || !win.isVisible()) return;
    const p = screen.getCursorScreenPoint();
    const b = win.getBounds();
    const inside = p.x >= b.x && p.x < b.x + b.width && p.y >= b.y && p.y < b.y + b.height;
    if (!inside) {
      if (interactive) setInteractive(false);
      last = -1;
      return;
    }
    const key = p.x + ',' + p.y;
    if (key === last) return;
    last = key;
    win.webContents.send('cursor', { x: p.x - b.x, y: p.y - b.y });
  }, 45);
""", """  startCursorPoll();
""")

s = s.replace("""function setInteractive(v) {""", """let lastCursorKey = '';
function startCursorPoll() {
  if (cursorTimer) clearInterval(cursorTimer);
  cursorTimer = setInterval(() => {
    if (!win || win.isDestroyed() || !win.isVisible()) return;
    const p = screen.getCursorScreenPoint();
    const b = win.getBounds();
    const inside = p.x >= b.x && p.x < b.x + b.width && p.y >= b.y && p.y < b.y + b.height;
    if (!inside) {
      if (interactive) setInteractive(false);
      lastCursorKey = '';
      return;
    }
    const key = p.x + ',' + p.y + ',' + b.x + ',' + b.y;
    if (key === lastCursorKey) return;
    lastCursorKey = key;
    win.webContents.send('cursor', { x: p.x - b.x, y: p.y - b.y });
  }, 45);
}

function setInteractive(v) {""")

# drag-start/end 用统一轮询
s = s.replace("""ipcMain.on('drag-start', () => {
  const p = screen.getCursorScreenPoint();
  const b = win.getBounds();
  drag = { cursor0: p, win0: { x: b.x, y: b.y } };
  if (cursorTimer) clearInterval(cursorTimer);
  cursorTimer = setInterval(() => {
    if (!drag || !win) return;
    const q = screen.getCursorScreenPoint();
    win.setBounds({
      x: Math.round(drag.win0.x + (q.x - drag.cursor0.x)),
      y: Math.round(drag.win0.y + (q.y - drag.cursor0.y)),
      width: win.getBounds().width,
      height: win.getBounds().height,
    });
  }, 16);
});""", """ipcMain.on('drag-start', () => {
  const p = screen.getCursorScreenPoint();
  const b = win.getBounds();
  drag = { cursor0: p, win0: { x: b.x, y: b.y } };
  if (cursorTimer) clearInterval(cursorTimer);
  cursorTimer = setInterval(() => {
    if (!drag || !win) return;
    const q = screen.getCursorScreenPoint();
    win.setBounds({
      x: Math.round(drag.win0.x + (q.x - drag.cursor0.x)),
      y: Math.round(drag.win0.y + (q.y - drag.cursor0.y)),
      width: win.getBounds().width,
      height: win.getBounds().height,
    });
  }, 16);
});""")

s = s.replace("""ipcMain.on('drag-end', () => {
  drag = null;
  if (cursorTimer) clearInterval(cursorTimer);
  if (!win) return;""", """ipcMain.on('drag-end', () => {
  drag = null;
  if (!win) return;""")

s = s.replace("""  saveCfg();
  applyBounds();
  broadcastCfg();
});

ipcMain.handle('set-size'""", """  saveCfg();
  applyBounds();
  broadcastCfg();
  startCursorPoll();
});

ipcMain.handle('set-size'""")

# alwaysOnTop 按配置
s = s.replace("""  win.setAlwaysOnTop(true, 'screen-saver');
  win.setIgnoreMouseEvents(true, { forward: true });""", """  if (cfg.alwaysOnTop !== false) win.setAlwaysOnTop(true, 'screen-saver');
  win.setIgnoreMouseEvents(true, { forward: true });""")

# tray 大小子菜单直接调用函数
s = s.replace("""    {
      label: '大小', submenu: [300, 360, 420, 500, 600].map(S => ({
        label: S + ' px', click: () => ipcMain.emit('tray-size', S),
      })),
    },""", """    {
      label: '大小', submenu: [300, 360, 420, 500, 600].map(S => ({
        label: S + ' px', click: () => setSizeFromTray(S),
      })),
    },""")

s = s.replace("""ipcMain.on('tray-size', (e, S) => {
  if (!win) return;
  S = Math.max(260, Math.min(720, S));
  cfg.S = S; saveCfg();
  const layout = layoutFromS(S);
  win.webContents.send('layout', layout);
  applyBounds({ silent: true });
  win.webContents.send('layout', layout);
});""", """function setSizeFromTray(S) {
  if (!win) return;
  S = Math.max(260, Math.min(720, S));
  cfg.S = S; saveCfg();
  applyBounds();
}""")

open(p, "w", encoding="utf-8").write(s)
print("main patched")

# ---------- style.css ----------
p = r"app/renderer/style.css"
s = open(p, encoding="utf-8").read()
s = s.replace("""#bubble {
  opacity: 0;""", """#bubble {
  position: absolute;
  opacity: 0;""")
s = s.replace(""".official-panel::after {
  content: "";
  position: absolute;
  inset: -14px -18px -16px -18px;""", """.official-panel::after {
  content: "";
  position: absolute;
  inset: 0;""")
open(p, "w", encoding="utf-8").write(s)
print("css patched")

# ---------- app.js ----------
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

s = s.replace("""  function inRect(el, x, y) {
    if (!el || el.offsetParent === null && getComputedStyle(el).display === 'none') return false;
    const r = el.getBoundingClientRect();
    return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
  }""", """  function inRect(el, x, y) {
    if (!el) return false;
    if (getComputedStyle(el).display === 'none') return false;
    const r = el.getBoundingClientRect();
    return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
  }""")

s = s.replace("""  function onCursor(pos) {
    A.mouse = pos;
    const hit = interactiveAt(pos.x, pos.y);
    if (hit !== A.interactive) {
      A.interactive = hit;
      window.fsd.setInteractive(hit);
      document.body.classList.toggle('hit', hit && !A.dragging);""", """  function onCursor(pos) {
    A.mouse = pos;
    const hit = interactiveAt(pos.x, pos.y);
    window.fsd.setInteractive(hit);           // 每个光标事件都上报，主进程自己去重
    if (hit !== A.interactive) {
      A.interactive = hit;
      document.body.classList.toggle('hit', hit && !A.dragging);""")

s = s.replace("""      window.addEventListener('pointerup', onUp, { once: true });""",
              """      window.addEventListener('pointerup', onUp, { once: true });""")
open(p, "w", encoding="utf-8").write(s)
print("app patched")
