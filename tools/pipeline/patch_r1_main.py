# -*- coding: utf-8 -*-
p = r"app/main.js"
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    assert old in s, "MISSING: " + old[:70]
    s = s.replace(old, new)

# 默认配置：尺寸更小、音乐音量、dock 支持 bottom
rep("""const DEFAULT_CFG = {
  S: 420, dock: 'center', x: null, y: null,
  volume: 0.85, showMeter: true, showJa: false, alwaysOnTop: true,
  noActivate: true, hideOnFullscreen: true, drunk: 0, hangover: false,
};""",
"""const DEFAULT_CFG = {
  S: 380, dock: 'center', x: null, y: null,
  volume: 0.85, musicVolume: 0.45, showMeter: true, showJa: false, alwaysOnTop: true,
  noActivate: true, hideOnFullscreen: true, drunk: 0, hangover: false,
};
const MIN_S = 180, MAX_S = 520;""")

# 布局：吧台更短、更矮；尺寸范围变小
rep("""function layoutFromS(S) {
  const charH = Math.round(S);
  const charW = Math.round(charH * 922 / 720);
  const barH = Math.max(30, Math.round(charH * 0.118));
  const barW = Math.round(charW * 1.42);
  const topSpace = Math.round(Math.min(250, Math.max(150, charH * 0.40)));
  const sideMargin = Math.max(30, Math.round(charW * 0.05));
  const winW = Math.max(barW + sideMargin * 2, 360);
  const winH = charH + barH + topSpace + 10;
  return { charH, charW, barH, barW, topSpace, sideMargin, winW, winH, S: charH };
}""",
"""function layoutFromS(S) {
  const charH = Math.round(S);
  const charW = Math.round(charH * 922 / 720);
  const barH = Math.max(20, Math.round(charH * 0.095));
  const barW = Math.round(charW * 1.18);
  const topSpace = Math.round(Math.min(220, Math.max(120, charH * 0.42)));
  const sideMargin = Math.max(24, Math.round(charW * 0.05));
  const winW = Math.max(barW + sideMargin * 2, 300);
  const winH = charH + barH + topSpace + 10;
  return { charH, charW, barH, barW, topSpace, sideMargin, winW, winH, S: charH };
}""")

# dockPos：支持 bottom（自由 x）、左右贴边
rep("""function dockPos(layout) {
  const wa = workArea();
  if (cfg.dock === 'free' && cfg.x != null && cfg.y != null) {
    return { x: Math.round(cfg.x), y: Math.round(cfg.y) };
  }
  let x = wa.x + Math.round((wa.width - layout.winW) / 2);
  if (cfg.dock === 'right') x = wa.x + wa.width - layout.winW - 24;
  if (cfg.dock === 'left') x = wa.x + 24;
  const y = wa.y + wa.height - layout.winH;
  return { x, y };
}""",
"""function clampX(x, wa, w) {
  return Math.max(wa.x, Math.min(wa.x + wa.width - w, Math.round(x)));
}
function dockPos(layout) {
  const wa = workArea();
  const bottomY = wa.y + wa.height - layout.winH;
  if (cfg.dock === 'free' && cfg.x != null && cfg.y != null) {
    return { x: Math.round(cfg.x), y: Math.round(cfg.y) };
  }
  if (cfg.dock === 'bottom' && cfg.x != null) {
    return { x: clampX(cfg.x, wa, layout.winW), y: bottomY };
  }
  let x = wa.x + Math.round((wa.width - layout.winW) / 2);
  if (cfg.dock === 'right') x = wa.x + wa.width - layout.winW;
  if (cfg.dock === 'left') x = wa.x;
  return { x, y: bottomY };
}""")

# 拖拽结束：底部任意 x 停靠 + 水平 clamp
rep("""ipcMain.on('drag-end', () => {
  drag = null;
  if (!win) return;
  const b = win.getBounds();
  const wa = workArea();
  if (Math.abs((b.y + b.height) - (wa.y + wa.height)) < 48) {
    const centerX = wa.x + wa.width / 2;
    if (Math.abs(b.x + b.width / 2 - centerX) < wa.width * 0.18) cfg.dock = 'center';
    else cfg.dock = b.x + b.width / 2 > centerX ? 'right' : 'left';
    cfg.x = null; cfg.y = null;
  } else {
    cfg.dock = 'free'; cfg.x = b.x; cfg.y = b.y;
  }
  saveCfg(); applyBounds(); broadcastCfg(); startCursorPoll();
});""",
"""ipcMain.on('drag-end', () => {
  drag = null;
  if (!win) return;
  const b = win.getBounds();
  const wa = workArea();
  if (Math.abs((b.y + b.height) - (wa.y + wa.height)) < 64) {
    // 贴着屏幕底部：横向停在哪里就是哪里，可一直拖到左右边缘
    cfg.dock = 'bottom';
    cfg.x = clampX(b.x, wa, b.width);
    cfg.y = null;
  } else {
    cfg.dock = 'free'; cfg.x = b.x; cfg.y = b.y;
  }
  saveCfg(); applyBounds(); broadcastCfg(); startCursorPoll();
});""")

# 尺寸范围
rep("  S = Math.max(240, Math.min(760, Math.round(S)));", "  S = Math.max(MIN_S, Math.min(MAX_S, Math.round(S)));")

# tray 尺寸预设与位置菜单
rep("    { label: '大小', submenu: [300, 360, 420, 500, 600].map(S => ({ label: S + ' px', click: () => setSizeFromTray(S) })) },",
    "    { label: '大小', submenu: [220, 260, 300, 340, 380, 440, 500].map(S => ({ label: S + ' px', click: () => setSizeFromTray(S) })) },")
rep("""      label: '位置', submenu: [
        { label: '屏幕下方居中', click: () => setDockFromTray('center') },
        { label: '右下角', click: () => setDockFromTray('right') },
        { label: '左下角', click: () => setDockFromTray('left') },
        { label: '自由拖动', click: () => setDockFromTray('free') },
      ],""",
"""      label: '位置', submenu: [
        { label: '屏幕下方居中', click: () => setDockFromTray('center') },
        { label: '屏幕下方靠左', click: () => setDockFromTray('left') },
        { label: '屏幕下方靠右', click: () => setDockFromTray('right') },
        { label: '自由拖动', click: () => setDockFromTray('free') },
      ],""")
rep("    { label: '显示 / 隐藏', click: () => { if (!win) return; if (win.isVisible()) { userHidden = true; win.hide(); } else { userHidden = false; win.showInactive(); applyFocusable(); } } },",
    "    { label: '显示 / 隐藏', click: () => { if (!win) return; if (win.isVisible()) requestHide(); else requestShow(); } },")
rep("    { label: '退出', click: () => { quitting = true; app.quit(); } },",
    "    { label: '退出', click: () => requestQuit() },")

# 隐藏/显示/退出：先让 renderer 播送别/欢迎动作
rep("""ipcMain.on('hide', () => { if (win) { userHidden = true; win.hide(); } });
ipcMain.on('show', () => { if (win) { userHidden = false; win.showInactive(); applyFocusable(); } });
ipcMain.on('quit', () => { quitting = true; app.quit(); });""",
"""function hideNow() {
  if (!win) return;
  userHidden = true;
  win.hide();
}
function requestShow() {
  if (!win) return;
  userHidden = false;
  win.showInactive();
  applyFocusable();
  win.webContents.send('pet-shown');
}
function requestHide() {
  if (!win || !win.isVisible()) return;
  win.webContents.send('pet-hide-request');
  clearTimeout(global.__hideFallback);
  global.__hideFallback = setTimeout(hideNow, 3000);
}
function requestQuit() {
  if (!win || !win.isVisible()) { quitting = true; app.quit(); return; }
  win.webContents.send('pet-quit-request');
  clearTimeout(global.__quitFallback);
  global.__quitFallback = setTimeout(() => { quitting = true; app.quit(); }, 3200);
}
ipcMain.on('hide', hideNow);
ipcMain.on('hide-now', () => { clearTimeout(global.__hideFallback); hideNow(); });
ipcMain.on('quit', () => { clearTimeout(global.__quitFallback); quitting = true; app.quit(); });
ipcMain.on('show', requestShow);""")

# 菜单隐藏/退出走 IPC 后由 renderer 播动作；窗口事件里同步
rep("""  win.on('hide', () => petPause('hidden'));
  win.on('show', () => petResume());""",
"""  win.on('hide', () => petPause('hidden'));
  win.on('show', () => petResume());""")

# 启动配置里把超出新范围的尺寸夹回来
rep("""function loadCfg() {
  try { cfg = { ...DEFAULT_CFG, ...JSON.parse(fs.readFileSync(cfgPath(), 'utf8')) }; }
  catch { cfg = { ...DEFAULT_CFG }; }
}""",
"""function loadCfg() {
  try { cfg = { ...DEFAULT_CFG, ...JSON.parse(fs.readFileSync(cfgPath(), 'utf8')) }; }
  catch { cfg = { ...DEFAULT_CFG }; }
  cfg.S = Math.max(MIN_S, Math.min(MAX_S, Number(cfg.S) || DEFAULT_CFG.S));
}""")

open(p, "w", encoding="utf-8").write(s)
print("main patched", len(s))
