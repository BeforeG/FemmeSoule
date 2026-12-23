# -*- coding: utf-8 -*-
"""给 win32.js 加真实鼠标点击能力（测试用）"""
p = r"app/win32.js"
s = open(p, encoding="utf-8").read()
s = s.replace("""const GetMonitorInfoW = user32.func('bool __stdcall GetMonitorInfoW(intptr_t hMon, _Inout_ MONITORINFO *mi)');""",
"""const GetMonitorInfoW = user32.func('bool __stdcall GetMonitorInfoW(intptr_t hMon, _Inout_ MONITORINFO *mi)');
const SetCursorPos = user32.func('bool __stdcall SetCursorPos(int x, int y)');
const mouse_event = user32.func('void __stdcall mouse_event(uint32_t dwFlags, uint32_t dx, uint32_t dy, uint32_t dwData, intptr_t dwExtraInfo)');""")
s = s.replace("""module.exports = { snapshot };""",
"""function clickAt(x, y) {
  try {
    SetCursorPos(Math.round(x), Math.round(y));
    // 等系统把光标/命中状态刷过去
    const t0 = Date.now();
    while (Date.now() - t0 < 30) { }
    mouse_event(0x0002, 0, 0, 0, 0); // LEFTDOWN
    mouse_event(0x0004, 0, 0, 0, 0); // LEFTUP
    return true;
  } catch (e) { return false; }
}

module.exports = { snapshot, clickAt, setCursor: (x, y) => { try { SetCursorPos(Math.round(x), Math.round(y)); return true; } catch (e) { return false; } } };""")
open(p, "w", encoding="utf-8").write(s)
print("win32 click helper")

p = r"app/main.js"
s = open(p, encoding="utf-8").read()
s = s.replace("const WINTEST = process.argv.includes('--wintest');",
              "const WINTEST = process.argv.includes('--wintest');\nconst CLICKTEST = process.argv.includes('--clicktest');")
s = s.replace("  if (WINTEST) runWinTest();",
              "  if (WINTEST) runWinTest();\n  if (CLICKTEST) runClickTest();")
s = s.replace("""/* ---------------- window robustness test (dev) ---------------- */""",
"""/* ---------------- click flow test (dev) ---------------- */
async function clickAtClient(rx, ry) {
  const b = win.getBounds();
  const ok = win32.clickAt(b.x + rx, b.y + ry);
  await new Promise(r => setTimeout(r, 260));
  return ok;
}
async function runClickTest() {
  await new Promise(r => setTimeout(r, 4200));
  const evalJs = (code) => win.webContents.executeJavaScript(code);
  const rectOf = async (sel) => JSON.parse(await evalJs(`(() => { const el = document.querySelector('${sel}'); if (!el) return null; const r = el.getBoundingClientRect(); return JSON.stringify({x:r.x,y:r.y,w:r.width,h:r.height,cx:r.x+r.width/2,cy:r.y+r.height/2}); })()`));
  const state = async (tag) => {
    const st = JSON.parse(await evalJs('JSON.stringify({settings: window.__FSD.settingsOpen, menu: window.__FSD.menuOpen, shelf: window.__FSD.shelfOpen, picker: window.__FSD.pickerOpen, mode: window.__FSD.mode, interactive: window.__FSD.interactive})'));
    console.log('CLICKTEST', tag, JSON.stringify(st));
    return st;
  };

  await evalJs('window.__fsdOpenSettings && window.__fsdOpenSettings()');
  await new Promise(r => setTimeout(r, 900));
  await state('settings-open');

  // 1) 点窗口位置按钮（真实鼠标点击）
  let r = await rectOf('#settings [data-dock="left"]');
  console.log('CLICKTEST dockBtn', JSON.stringify(r));
  if (r) await clickAtClient(r.cx, r.cy);
  await new Promise(r => setTimeout(r, 1200));
  await state('after-dock-click');

  // 2) 点尺寸滑杆（真实拖一下）
  r = await rectOf('#setSize');
  console.log('CLICKTEST sizeSlider', JSON.stringify(r));
  if (r) await clickAtClient(Math.round(r.x + r.w * 0.7), r.cy);
  await new Promise(r => setTimeout(r, 1000));
  await state('after-size-click');

  // 3) 点关闭 ✕
  r = await rectOf('#setClose');
  console.log('CLICKTEST closeBtn', JSON.stringify(r));
  if (r) await clickAtClient(r.cx, r.cy);
  await new Promise(r => setTimeout(r, 700));
  await state('after-close-click');

  // 4) 再打开、点位置菜单、点关闭
  await evalJs('window.__fsdOpenSettings && window.__fsdOpenSettings()');
  await new Promise(r => setTimeout(r, 600));
  r = await rectOf('#settings [data-dock="center"]');
  if (r) await clickAtClient(r.cx, r.cy);
  await new Promise(r => setTimeout(r, 900));
  r = await rectOf('#setClose');
  if (r) await clickAtClient(r.cx, r.cy);
  await new Promise(r => setTimeout(r, 700));
  const final = await state('second-close');
  console.log('CLICKTEST RESULT', JSON.stringify({ ok: !final.settings }));
  hardQuit();
}

/* ---------------- window robustness test (dev) ---------------- */""")
open(p, "w", encoding="utf-8").write(s)
print("click test added")
