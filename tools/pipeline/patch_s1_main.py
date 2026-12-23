# -*- coding: utf-8 -*-
p = r"app/main.js"
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    assert old in s, "MISS " + old[:60]
    s = s.replace(old, new)

# 应用名
rep("app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');",
    "app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');\ntry { app.setName('Femme Soule'); } catch (e) { }")

# 默认配置：自主说话频率
rep("noActivate: true, hideOnFullscreen: true, drunk: 0, hangover: false,",
    "noActivate: true, hideOnFullscreen: true, drunk: 0, hangover: false, chatFreq: 2,")

# 吧台再短一点、矮一点
rep("  const barH = Math.max(20, Math.round(charH * 0.095));\n  const barW = Math.round(charW * 1.18);",
    "  const barH = Math.max(18, Math.round(charH * 0.090));\n  const barW = Math.round(charW * 1.10);")

# tray 名称
rep("tray.setToolTip('Femme Soule');", "tray.setToolTip('Femme Soule');")

# 光标主动刷新（拖拽/显示/吸附后立刻恢复命中状态，避免“点不了”）
rep("""function setInteractive(v) {
  if (!win || win.isDestroyed()) return;
  if (interactive === v) return;
  interactive = v;
  win.setIgnoreMouseEvents(!v, { forward: true });
}""",
"""function setInteractive(v) {
  if (!win || win.isDestroyed()) return;
  if (interactive === v) return;
  interactive = v;
  win.setIgnoreMouseEvents(!v, { forward: true });
}

function pokeCursor() {
  if (!win || win.isDestroyed() || !win.isVisible()) return;
  const p = screen.getCursorScreenPoint();
  const b = win.getBounds();
  const inside = p.x >= b.x && p.x < b.x + b.width && p.y >= b.y && p.y < b.y + b.height;
  if (!inside) return;
  lastCursorKey = '';
  win.webContents.send('cursor', { x: p.x - b.x, y: p.y - b.y });
}""")

rep("""  saveCfg(); applyBounds(); broadcastCfg(); startCursorPoll();
});""",
"""  saveCfg(); applyBounds(); broadcastCfg(); startCursorPoll();
  setTimeout(pokeCursor, 60); setTimeout(pokeCursor, 260);
});""")

rep("""  userHidden = false;
  win.showInactive();
  applyFocusable();
  win.webContents.send('pet-shown');
}""",
"""  userHidden = false;
  win.showInactive();
  applyFocusable();
  win.webContents.send('pet-shown');
  setTimeout(pokeCursor, 120);
}""")

open(p, "w", encoding="utf-8").write(s)
print("main patched")
