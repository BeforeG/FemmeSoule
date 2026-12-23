# -*- coding: utf-8 -*-
p = r"app/main.js"
s = open(p, encoding="utf-8").read()

# 开发期默认 userData 放到 app/.userdata，规避本机 Electron 45.5 默认 userData 崩溃
s = s.replace("""if (process.env.FEMME_USERDATA) {
  app.setPath('userData', process.env.FEMME_USERDATA);
}""", """try {
  if (process.env.FEMME_USERDATA) app.setPath('userData', process.env.FEMME_USERDATA);
  else app.setPath('userData', path.join(__dirname, '.userdata'));
} catch (e) { console.error('userData set failed', e); }""")

# 日志 + 截图模式下的状态检查
s = s.replace("""  if (IS_DEV) win.webContents.openDevTools({ mode: 'detach' });""",
"""  if (IS_DEV) win.webContents.openDevTools({ mode: 'detach' });
  win.webContents.on('console-message', (e2, level, message) => {
    console.log('[renderer]', message);
  });""")

s = s.replace("""  if (IS_SHOT) {
    setTimeout(async () => {
      try {
        const img = await win.webContents.capturePage();
        const out = path.join(__dirname, '..', 'research', '_scratch', 'app_capture.png');
        fs.writeFileSync(out, img.toPNG());
        console.log('SHOT', out);
      } catch (e) { console.error('shot failed', e); }
      quitting = true;
      app.quit();
    }, 2600);
  }""", """  if (IS_SHOT) {
    setTimeout(async () => {
      try {
        const state = await win.webContents.executeJavaScript(
          'JSON.stringify({clip: window.__FSD && window.__FSD.layer.current, mode: window.__FSD && window.__FSD.mode, voices: window.__FSD && window.__FSD.voices.length, layout: window.__FSD && window.__FSD.layout})'
        ).catch(e => 'eval fail: ' + e.message);
        console.log('STATE', state);
        const img = await win.webContents.capturePage();
        const out = path.join(__dirname, '..', 'research', '_scratch', 'app_capture.png');
        fs.writeFileSync(out, img.toPNG());
        console.log('SHOT', out);
      } catch (e) { console.error('shot failed', e); }
      quitting = true;
      app.quit();
    }, 2600);
  }""")
open(p, "w", encoding="utf-8").write(s)
print("patched")
