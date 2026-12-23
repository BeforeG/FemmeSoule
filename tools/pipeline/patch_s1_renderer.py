# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    assert old in s, "MISS " + old[:70]
    s = s.replace(old, new)

# ---------- 1) say(): 支持多句连说 ----------
rep("""  function say(voice, opts = {}) {
    return new Promise((resolve) => {
      stopVoiceAudio();
      const text = opts.text != null ? opts.text : (voice ? ((voice.zh || '').trim() || voice.ja || '') : '');
      if (!text) { resolve(); return; }
      const token = showLine({ text, voice, minMs: opts.minMs || 2600 });
      let ended = false;
      const finish = () => { if (ended) return; ended = true; resolve(); };
      if (voice) {
        const au = new Audio('../assets/' + voice.file);
        A.voiceAudio = au;
        au.volume = clamp(A.cfg.volume, 0, 1);
        au.onended = () => {
          hideMouth();
          scheduleHideBubble(token, Math.max(performance.now() + 900, A.bubbleMinUntil));
          finish();
        };
        au.onerror = () => { hideMouth(); scheduleHideBubble(token, performance.now() + 1800); finish(); };
        startMouth(voice);
        au.play().catch(() => { hideMouth(); scheduleHideBubble(token, performance.now() + 1800); finish(); });
        const guard = (voice.dur + 2.5) * 1000;
        A.timers.sayGuard = setTimeout(() => { if (!ended) { hideMouth(); finish(); } }, guard);
      } else {
        const hold = Math.max(2400, opts.minMs || 2600) + text.length * 30;
        scheduleHideBubble(token, performance.now() + hold);
        A.timers.sayGuard = setTimeout(finish, hold);
      }
    });
  }""",
"""  function say(input, opts = {}) {
    return new Promise((resolve) => {
      stopVoiceAudio();
      const voices = Array.isArray(input) ? input.filter(Boolean) : (input ? [input] : []);
      const text = opts.text != null ? opts.text
        : voices.map(v => ((v.zh || '').trim() || v.ja || '')).filter(Boolean).join('\\n');
      if (!text) { resolve(); return; }
      const token = showLine({ text, voice: voices[0], minMs: opts.minMs || 2600 });
      const myToken = A.sayToken;
      let ended = false;
      const finish = () => { if (ended) return; ended = true; clearTimeout(A.timers.sayGuard); resolve(); };
      const endAll = () => {
        hideMouth();
        scheduleHideBubble(token, Math.max(performance.now() + 900, A.bubbleMinUntil));
        finish();
      };
      if (!voices.length) {
        const hold = Math.max(2400, opts.minMs || 2600) + text.length * 30;
        scheduleHideBubble(token, performance.now() + hold);
        A.timers.sayGuard = setTimeout(finish, hold);
        return;
      }
      let i = 0;
      const next = () => {
        if (ended) return;
        if (A.sayToken !== myToken) return endAll();
        if (i >= voices.length) return endAll();
        const v = voices[i++];
        const au = new Audio('../assets/' + v.file);
        A.voiceAudio = au;
        au.volume = clamp(A.cfg.volume, 0, 1);
        au.onended = () => { hideMouth(); setTimeout(() => { if (A.sayToken === myToken) next(); }, 200); };
        au.onerror = () => { hideMouth(); setTimeout(() => { if (A.sayToken === myToken) next(); }, 150); };
        startMouth(v);
        au.play().catch(() => setTimeout(() => { if (A.sayToken === myToken) next(); }, 150));
        clearTimeout(A.timers.sayGuard);
        A.timers.sayGuard = setTimeout(() => { if (!ended) endAll(); }, (v.dur + 2) * 1000);
      };
      next();
    });
  }

  // 从官方 BAR_TALK 里取 1~3 句，偶发多句连说（相邻两位编号是官方成对台词）
  function pickChatVoices() {
    const base = A.voices.filter(v => v.cat === 'BAR_TALK' && v.dur > 0.7 && v.dur < 7.5);
    if (!base.length) return [];
    const first = pick(base);
    const m = first.id.match(/^(.*_)(\\d{3})$/);
    if (!m || Math.random() > 0.42) return [first];
    const want = Math.random() < 0.22 ? 3 : 2;
    const out = [first];
    let cur = Number(m[2]);
    for (let k = 1; k < want; k++) {
      cur += 10;
      const id = m[1] + String(cur).padStart(3, '0');
      const nv = A.voiceById.get(id);
      if (!nv) break;
      out.push(nv);
    }
    return out;
  }

  function markInteraction() { A.lastInteraction = Date.now(); }""")

# stopVoiceAudio 里加 sayToken
rep("""  function stopVoiceAudio() {
    if (A.voiceAudio) {""",
"""  function stopVoiceAudio() {
    A.sayToken = (A.sayToken || 0) + 1;
    if (A.voiceAudio) {""")

# ---------- 2) 自主行为频率 ----------
rep("""  async function actTalk(voiceArg) {
    interrupt();
    const seq = A.actionSeq;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    const v = voiceArg || pickBarkVoice();
    await say(v, { minMs: 3000 });
    if (seq !== A.actionSeq) return;
    resumeIdleOrDance();
  }""",
"""  async function actTalk(voiceArg) {
    interrupt();
    const seq = A.actionSeq;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    const v = voiceArg || pickChatVoices();
    await say(v, { minMs: 3000 });
    if (seq !== A.actionSeq) return;
    resumeIdleOrDance();
  }

  function autonomyRange() {
    const f = clamp(Number(A.cfg && A.cfg.chatFreq != null ? A.cfg.chatFreq : 2), 0, 4);
    return [[0, 0], [200000, 320000], [90000, 160000], [45000, 85000], [22000, 45000]][f];
  }
  function scheduleAutonomy() {
    clearTimeout(A.timers.autonomy);
    const [a, b] = autonomyRange();
    if (!a) return;
    A.timers.autonomy = setTimeout(() => { scheduleAutonomy(); autonomyAct(); }, rand(a, b));
  }
  function autonomyAct() {
    if (!A.awake || A.paused) return;
    if (A.mode !== 'idle' || A.music.playing) return;
    if (A.menuOpen || A.settingsOpen || A.shelfOpen || A.musicOpen) return;
    if (Date.now() - (A.lastInteraction || 0) < 10000) return;
    const r = Math.random();
    if (r < 0.60) {
      const vs = pickChatVoices();
      if (vs.length) actTalk(vs);
    } else if (r < 0.80) {
      actSelfDrink();
    } else if (r < 0.90) {
      const clips = Object.keys(A.clips).filter(k => inplace(k) && A.clips[k].group === 'cheers');
      if (clips.length) {
        actOnce(pick(clips), null, async (seq) => {
          await say(null, { text: pick(SELF_LINES), minMs: 2400 });
        });
      }
    } else {
      (async () => {
        if (A.mode !== 'idle') return;
        const n = await pickSmoothIdle();
        if (A.mode !== 'idle') return;
        await switchClip(n, { loop: true, fade: 360 });
        scheduleIdle();
      })();
    }
  }""")

# ---------- 3) 平滑过渡：mask 重采样 + IoU ----------
rep("""  /* ================= 视频层：快照缓冲 + 双视频交叉淡化 ================= */""",
"""  /* ================= 动作平滑：用官方逐帧 alpha mask 找首帧最接近的待机 ================= */
  const POP8 = new Uint8Array(256);
  for (let i = 0; i < 256; i++) { let c = 0, x = i; while (x) { c += x & 1; x >>= 1; } POP8[i] = c; }
  const RESAMPLE_W = 32, RESAMPLE_H = 25;

  function resampleMask(bits, grid) {
    const [gw, gh] = grid;
    const out = new Uint8Array(RESAMPLE_W * RESAMPLE_H);
    for (let y = 0; y < RESAMPLE_H; y++) {
      const sy = Math.min(gh - 1, Math.floor(y * gh / RESAMPLE_H));
      for (let x = 0; x < RESAMPLE_W; x++) {
        const sx = Math.min(gw - 1, Math.floor(x * gw / RESAMPLE_W));
        const idx = sy * gw + sx;
        out[y * RESAMPLE_W + x] = (bits[idx >> 3] >> (idx & 7)) & 1;
      }
    }
    return out;
  }

  function gridIoU(a, b) {
    let inter = 0, uni = 0;
    for (let i = 0; i < a.length; i++) {
      if (a[i] & b[i]) inter++;
      if (a[i] | b[i]) uni++;
    }
    return uni ? inter / uni : 0;
  }

  function maskFrameIndex(name) {
    const m = A.clips[name], mask = A.masks.get(name);
    if (!m || !mask || !mask.count) return null;
    const v = activeVid();
    let f = Math.floor((v.currentTime || 0) * m.fps);
    if (m.loop) f = ((f % mask.count) + mask.count) % mask.count;
    else f = clamp(f, 0, mask.count - 1);
    return f;
  }

  async function pickSmoothIdle() {
    const cur = A.layer.current;
    const pool = idleCandidates().filter(k => k !== cur);
    if (!pool.length) return cur;
    if (!cur) return pick(pool);
    await loadMask(cur);
    const cm = A.masks.get(cur);
    const cf = maskFrameIndex(cur);
    if (!cm || cf == null) return pick(pool);
    const curGrid = resampleMask(cm.bits[cf], cm.grid);
    let best = null, bestScore = -1;
    for (const k of pool) {
      const mask = await loadMask(k);
      if (!mask) continue;
      let first = A.firstFrameCache && A.firstFrameCache.get(k);
      if (!first) {
        first = resampleMask(mask.bits[0], mask.grid);
        if (!A.firstFrameCache) A.firstFrameCache = new Map();
        A.firstFrameCache.set(k, first);
      }
      const score = gridIoU(curGrid, first) + Math.random() * 0.03;
      if (score > bestScore) { bestScore = score; best = k; }
    }
    return best || pick(pool);
  }

  async function preloadMasks() {
    for (const k of Object.keys(A.clips)) { await loadMask(k); }
    A.masksReady = true;
  }

  /* ================= 视频层：快照缓冲 + 双视频交叉淡化 ================= */""")

# 待机调度使用平滑选
rep("""      const pool = idleCandidates().filter(k => k !== A.layer.current);
      const next = pool.length ? pick(pool) : A.layer.current;
      await switchClip(next, { loop: true, fade: 340 });""",
"""      const next = await pickSmoothIdle();
      await switchClip(next, { loop: true, fade: 360 });""")

rep("""    if (A.music.playing) startDance();
    else { if (!A.awake) return; switchClip(pick(idleCandidates()), { loop: true, fade: 320 }); scheduleIdle(); }""",
"""    if (A.music.playing) { startDance(); return; }
    if (!A.awake) return;
    (async () => {
      const n = await pickSmoothIdle();
      if (A.mode !== 'idle' || A.music.playing) return;
      await switchClip(n, { loop: true, fade: 380 });
      scheduleIdle();
    })();""")

# ---------- 4) 命中/点击可靠性 ----------
rep("""  function hitChar(x, y) {
    const m = A.clips[A.layer.current];
    if (!m) return false;
    const mask = A.masks.get(A.layer.current);
    if (!mask) return false;
    const r = pet.getBoundingClientRect();""",
"""  function inPetRect(x, y, pad) {
    const r = pet.getBoundingClientRect();
    const p = pad || 0;
    return x >= r.left - p && x <= r.right + p && y >= r.top - p && y <= r.bottom + p;
  }
  function hitChar(x, y) {
    const m = A.clips[A.layer.current];
    if (!m) return inPetRect(x, y, 6);
    const mask = A.masks.get(A.layer.current);
    if (!mask) return inPetRect(x, y, 6);
    const r = pet.getBoundingClientRect();""")
rep("""    const bits = mask.bits[f];
    if (!bits) return false;""",
"""    const bits = mask.bits[f];
    if (!bits) return inPetRect(x, y, 4);""")

# onCursor 加 120ms 滞后，避免瞬间 toggle 导致点击丢事件
rep("""  function onCursor(pos) {
    A.mouse = pos;
    const hit = interactiveAt(pos.x, pos.y);
    window.fsd.setInteractive(hit);
    if (hit !== A.interactive) {
      A.interactive = hit;
      document.body.classList.toggle('hit', hit && !A.dragging);
      if (!hit) {
        const overUI = inRect(menu, pos.x, pos.y) || inRect(settings, pos.x, pos.y) ||
          inRect(shelf, pos.x, pos.y) || inRect(musicPanel, pos.x, pos.y);
        if (!overUI && A.menuOpen) closeMenu();
      }
    }
  }""",
"""  let leaveTimer = null;
  function onCursor(pos) {
    A.mouse = pos;
    const hit = interactiveAt(pos.x, pos.y);
    if (hit) {
      clearTimeout(leaveTimer);
      if (!A.interactive) {
        A.interactive = true;
        window.fsd.setInteractive(true);
      }
      document.body.classList.toggle('hit', !A.dragging);
    } else {
      const overUI = inRect(menu, pos.x, pos.y) || inRect(settings, pos.x, pos.y) ||
        inRect(shelf, pos.x, pos.y) || inRect(musicPanel, pos.x, pos.y) ||
        inRect(musicBar, pos.x, pos.y);
      if (!overUI && A.menuOpen) closeMenu();
      if (A.interactive) {
        clearTimeout(leaveTimer);
        leaveTimer = setTimeout(() => {
          A.interactive = false;
          window.fsd.setInteractive(false);
          document.body.classList.remove('hit');
        }, 140);
      }
    }
  }""")

# pointerdown：markInteraction + 兜底命中
rep("""      if (e.target.closest('#menu, #settings, #shelf, #musicPanel, #musicBar')) return;
      const overChar = hitChar(e.clientX, e.clientY);
      const overBar = hitBar(e.clientX, e.clientY);""",
"""      if (e.target.closest('#menu, #settings, #shelf, #musicPanel, #musicBar')) return;
      markInteraction();
      const overChar = hitChar(e.clientX, e.clientY) || inPetRect(e.clientX, e.clientY, 4);
      const overBar = hitBar(e.clientX, e.clientY);""")
rep("""    window.addEventListener('contextmenu', (e) => {
      e.preventDefault();""",
"""    window.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      markInteraction();""")

# ---------- 5) 设置：自主说话频率 ----------
rep("""      <div class="set-row"><span>音乐音量</span><input id="setMusicVol" type="range" min="0" max="100" step="1"><span class="val" id="setMusicVolVal"></span></div>""",
"""      <div class="set-row"><span>音乐音量</span><input id="setMusicVol" type="range" min="0" max="100" step="1"><span class="val" id="setMusicVolVal"></span></div>
      <div class="set-row"><span>自主说话</span><button class="set-btn" id="setChat"></button></div>""")
rep("""      btn('setFullscreen').textContent = A.cfg.hideOnFullscreen ? '开' : '关';
      btn('setFullscreen').classList.toggle('on', !!A.cfg.hideOnFullscreen);""",
"""      btn('setFullscreen').textContent = A.cfg.hideOnFullscreen ? '开' : '关';
      btn('setFullscreen').classList.toggle('on', !!A.cfg.hideOnFullscreen);
      const chatLabels = ['关', '低', '中', '高', '很高'];
      const cf = clamp(Number(A.cfg.chatFreq != null ? A.cfg.chatFreq : 2), 0, 4);
      btn('setChat').textContent = chatLabels[cf];
      btn('setChat').classList.toggle('on', cf > 0);""")
rep("""    $('setSober').onclick = () => { setDrunk(0); };""",
"""    $('setChat').onclick = async () => {
      const cf = (clamp(Number(A.cfg.chatFreq != null ? A.cfg.chatFreq : 2), 0, 4) + 1) % 5;
      A.cfg.chatFreq = cf;
      await window.fsd.cfgSet({ chatFreq: cf });
      paint();
      scheduleAutonomy();
    };
    $('setSober').onclick = () => { setDrunk(0); };""")

# ---------- 6) 替换旧的三个固定定时器为自主调度 ----------
rep("""    // 常驻小行为
    setInterval(() => {
      if (A.mode !== 'idle' || !A.awake || A.paused || A.menuOpen || A.settingsOpen || A.shelfOpen || A.musicOpen || A.music.playing) return;
      if (Math.random() < 0.55) actTalk();
    }, rand(80000, 150000));
    setInterval(() => {
      if (A.mode !== 'idle' || !A.awake || A.paused || A.music.playing) return;
      if (A.menuOpen || A.settingsOpen || A.shelfOpen || A.musicOpen) return;
      if (A.drunk >= 95) return;
      if (Math.random() < 0.45) return;
      actSelfDrink();
    }, rand(70000, 130000));""",
"""    // 常驻小行为：频率由「自主说话」设置控制
    A.lastInteraction = Date.now();
    scheduleAutonomy();
    setTimeout(() => preloadMasks(), 1500);""")

# cfg 变更时重排自主行为
rep("""    window.fsd.on('cfg', (c) => { A.cfg = { ...A.cfg, ...c }; if (A.paintSettings) A.paintSettings(); updateMeter(); });""",
"""    window.fsd.on('cfg', (c) => { A.cfg = { ...A.cfg, ...c }; if (A.paintSettings) A.paintSettings(); updateMeter(); scheduleAutonomy(); });""")

# 状态里加调试信息
rep("""      dancing: pet.classList.contains('dancing'), paused: A.paused,""",
"""      dancing: pet.classList.contains('dancing'), paused: A.paused,
      chatFreq: A.cfg && A.cfg.chatFreq, masksReady: !!A.masksReady, lastInteraction: A.lastInteraction,""")

open(p, "w", encoding="utf-8").write(s)
print("renderer patched", len(s))
