# -*- coding: utf-8 -*-
p = r"app/main.js"
s = open(p, encoding="utf-8").read()

# 尺寸/停靠/换屏后，强制重置一次鼠标命中状态，避免窗口缩放后 OS 的点击穿透状态不同步
s = s.replace("""  win.setBounds({ x, y, width: layout.winW, height: layout.winH });
  win.webContents.send('layout', layout);
  broadcastCfg();
  return layout;
}""",
"""  win.setBounds({ x, y, width: layout.winW, height: layout.winH });
  win.webContents.send('layout', layout);
  broadcastCfg();
  resetMouseHit('resize');
  return layout;
}

// 强制重新同步一次“是否穿透鼠标”的状态（窗口移动/缩放后 Windows 的命中状态可能不同步）
function resetMouseHit(reason) {
  if (!win || win.isDestroyed()) return;
  try {
    interactive = false;
    win.setIgnoreMouseEvents(true, { forward: true });
    lastCursorKey = '';
    console.log('[mouse] reset', reason || '');
    setTimeout(() => pokeCursor(), 80);
    setTimeout(() => pokeCursor(), 320);
  } catch (e) { }
}""")

# set-dock / move-to-display 后也重置
s = s.replace("""ipcMain.handle('set-dock', (e, dock) => {
  cfg.dock = dock;
  if (dock === 'free') { const b = win.getBounds(); cfg.x = b.x; cfg.y = b.y; }
  saveCfg(); applyBounds(); broadcastCfg();
  return true;
});""",
"""ipcMain.handle('set-dock', (e, dock) => {
  cfg.dock = dock;
  if (dock === 'free') { const b = win.getBounds(); cfg.x = b.x; cfg.y = b.y; }
  saveCfg(); applyBounds(); broadcastCfg();
  resetMouseHit('dock');
  return true;
});""")

open(p, "w", encoding="utf-8").write(s)
print("main reset mouse hit")

# 尺寸测试模式
s = open(p, encoding="utf-8").read()
s = s.replace("const CLICKTEST = process.argv.includes('--clicktest');",
              "const CLICKTEST = process.argv.includes('--clicktest');\nconst SIZETEST = process.argv.includes('--sizetest');")
s = s.replace("  if (CLICKTEST) runClickTest();",
              "  if (CLICKTEST) runClickTest();\n  if (SIZETEST) runSizeTest();")
s = s.replace("""/* ---------------- click flow test (dev) ---------------- */""",
"""/* ---------------- resize test (dev) ---------------- */
async function runSizeTest() {
  await new Promise(r => setTimeout(r, 4200));
  const evalJs = (code) => win.webContents.executeJavaScript(code);
  const dump = async (tag) => {
    const raw = await evalJs(`JSON.stringify((() => {
      const r = (sel) => { const el = document.querySelector(sel); if (!el) return null; const b = el.getBoundingClientRect(); return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height)}; };
      const st = window.__fsdState();
      return {
        inner: [innerWidth, innerHeight],
        layout: window.__FSD.layout,
        interactive: window.__FSD.interactive,
        settings: window.__FSD.settingsOpen,
        setRect: r('#settings'), closeRect: r('#setClose'),
        hitClose: (() => { const b = document.querySelector('#setClose').getBoundingClientRect(); return window.__fsdHit(b.x + b.width/2, b.y + b.height/2); })(),
        hitCenter: window.__fsdHit(innerWidth/2, innerHeight*0.62),
        state: st,
      };
    })())`);
    const obj = JSON.parse(raw);
    obj.tag = tag;
    obj.winBounds = win.getBounds();
    obj.interactiveMain = interactive;
    console.log('SIZETEST', JSON.stringify(obj));
    return obj;
  };
  await evalJs('window.__fsdOpenSettings && window.__fsdOpenSettings()');
  await new Promise(r => setTimeout(r, 900));
  await dump('open');

  const setSize = async (v) => {
    await evalJs(`(() => { const el = document.getElementById('setSize'); el.value = ${v}; el.dispatchEvent(new Event('input', {bubbles:true})); el.dispatchEvent(new Event('change', {bubbles:true})); })()`);
    await new Promise(r => setTimeout(r, 1600));
  };
  await setSize(520);
  await dump('size520');
  await setSize(180);
  await dump('size180');
  await setSize(380);
  await dump('size380');

  // 用 DOM click 关闭面板（验证 closeSettings 逻辑本身）
  const closed = await evalJs(`(() => { document.querySelector('#setClose').click(); return JSON.stringify({settings: window.__FSD.settingsOpen, mode: window.__FSD.mode}); })()`);
  console.log('SIZETEST closeByDom', closed);
  await new Promise(r => setTimeout(r, 500));
  await dump('closed');
  hardQuit();
}

/* ---------------- click flow test (dev) ---------------- */""")
open(p, "w", encoding="utf-8").write(s)
print("sizetest added")
