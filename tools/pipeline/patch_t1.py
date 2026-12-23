# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new, cnt=1):
    global s
    assert old in s, "MISS " + old[:70]
    s = s.replace(old, new, cnt)

# ---------- 口型：改成常驻的实时对齐循环 ----------
old_start = s.index("  function startMouth(voice) {")
old_end = s.index("  /* ================= 语音 / 打断 ================= */")
new_mouth = '''  let mouthKey = '';
  function updateMouth() {
    const v = A.voiceAudio;
    const meta = A.layer.meta;
    if (A.paused || !v || v.paused || v.ended || !meta || !meta.mouth || !v.env || !v.env.length) {
      hideMouth();
      return;
    }
    const env = v.env;
    const t = Math.max(0, v.currentTime - 0.03);
    const fa = clamp(Math.floor(t * 24), 0, env.length - 1);
    const shape = env[fa] >= 4 ? 'large' : 'small';
    const mm = meta.mouth[shape] || meta.mouth.small;
    if (!mm) { hideMouth(); return; }
    const av = activeVid();
    const fc = clamp(Math.floor(((av && av.currentTime) || 0) * meta.fps), 0, (meta.frames || 48) - 1);
    const offs = (mm.offY && mm.offY.length) ? mm.offY : ((meta.mouth.small.offY) || []);
    const top = offs.length ? offs[Math.min(fc, offs.length - 1)] : (mm.y || 0.37);
    const key = meta.mouth.imgKey || (mm.img + '@' + top + '@' + mm.x);
    if (key !== mouthKey) {
      mouthKey = key;
      mouth.src = '../assets/mouth/' + mm.img;
      mouth.style.left = (mm.x * 100).toFixed(3) + '%';
      mouth.style.width = (mm.w * 100).toFixed(3) + '%';
      mouth.style.height = (mm.h * 100).toFixed(3) + '%';
    }
    mouth.style.top = (top * 100).toFixed(3) + '%';
    mouth.style.opacity = '0.97';
  }

  function startMouthLoop() {
    hideMouth();
    setInterval(updateMouth, 33);
  }

'''
s = s[:old_start] + new_mouth + s[old_end:]

# say() 里不再手动 startMouth（常驻循环会自动对齐）
s = s.replace("        startMouth(v);\n", "")
# hideMouth 增加 mouthKey 复位
rep("""  function hideMouth() {
    A.mouthOn = false;
    A.mouthShape = '';
    mouth.style.opacity = '0';
    if (A.mouthRAF) { cancelAnimationFrame(A.mouthRAF); A.mouthRAF = null; }
  }""",
"""  function hideMouth() {
    A.mouthOn = false;
    mouthKey = '';
    mouth.style.opacity = '0';
  }""")

# ---------- 收起/退出：等当前动作与语音结束 ----------
rep("""  function byeThenHide() { actFarewell('hide'); }
  function byeThenQuit() { actFarewell('quit'); }""",
"""  function byeThenHide() { requestHideFlow('hide'); }
  function byeThenQuit() { requestHideFlow('quit'); }

  function requestHideFlow(kind) {
    if (A.pendingHideFlow) return;
    A.pendingHideFlow = { kind, startedAt: Date.now() };
    (async () => {
      // 等她把手头的动作/话说
      while (A.pendingHideFlow && Date.now() - A.pendingHideFlow.startedAt < 40000) {
        const busy = A.mode === 'action' || A.mode === 'talk' ||
          document.body.classList.contains('in-cutin') ||
          (A.voiceAudio && !A.voiceAudio.paused);
        if (!busy) break;
        await wait(200);
      }
      const flow = A.pendingHideFlow;
      if (!flow) return;
      await actFarewell(flow.kind);
    })();
  }""")

rep("""  async function actFarewell(kind) {
    interrupt();
    A.mode = 'action';
    const seq = A.actionSeq;
    await switchClip('BOW_A', { loop: false, fade: 200 });
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    const v = pickVoice(x => x.id.startsWith('SYS_EXIT')) || pickVoice(x => x.cat === 'SYS');
    await Promise.race([say(v, { minMs: 2200 }), wait(2800)]);
    if (kind === 'quit') window.fsd.quit();
    else window.fsd.hide();
  }""",
"""  async function actFarewell(kind) {
    interrupt();
    A.mode = 'action';
    const seq = A.actionSeq;
    await switchClip('BOW_A', { loop: false, fade: 200 });
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    const v = pickVoice(x => x.id.startsWith('SYS_EXIT')) || pickVoice(x => x.cat === 'SYS');
    await say(v, { minMs: 2200 });          // 一定说完
    await wait(350);
    if (!A.pendingHideFlow) return;          // 期间被用户取消
    A.pendingHideFlow = null;
    if (kind === 'quit') window.fsd.quit();
    else window.fsd.hide();
  }""")

# 用户交互取消待收起
rep("""      if (e.target.closest('#menu, #settings, #shelf, #musicPanel, #musicBar')) return;
      markInteraction();""",
"""      if (e.target.closest('#menu, #settings, #shelf, #musicPanel, #musicBar')) return;
      A.pendingHideFlow = null;
      markInteraction();""")

# 启动口型循环
rep("""    bindPointer();""",
"""    bindPointer();
    startMouthLoop();""")

open(p, "w", encoding="utf-8").write(s)
print("renderer patched")

# ---------- main：收起/退出兜底时间放宽，托盘双击也走带动作的流程 ----------
p = r"app/main.js"
s = open(p, encoding="utf-8").read()
s = s.replace("global.__hideFallback = setTimeout(hideNow, 3000);", "global.__hideFallback = setTimeout(hideNow, 16000);")
s = s.replace("global.__quitFallback = setTimeout(() => { quitting = true; app.quit(); }, 3200);",
              "global.__quitFallback = setTimeout(() => { quitting = true; app.quit(); }, 16000);")
s = s.replace("""  tray.on('double-click', () => { if (!win) return; win.isVisible() ? (userHidden = true, win.hide()) : (userHidden = false, win.showInactive()); });""",
"""  tray.on('double-click', () => { if (!win) return; if (win.isVisible()) requestHide(); else requestShow(); });""")
open(p, "w", encoding="utf-8").write(s)
print("main patched")
