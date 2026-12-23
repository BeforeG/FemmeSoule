# -*- coding: utf-8 -*-
"""M3.1: 音乐改成偶尔微醺待机 / 自动说话更频繁 / 动作定格到台词结束"""
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new, n=1):
    global s
    assert s.count(old) >= n, "MISS(%d) %r" % (s.count(old), old[:90])
    s = s.replace(old, new, n)

def region(start_marker, end_marker, new):
    global s
    i = s.index(start_marker)
    j = s.index(end_marker, i)
    s = s[:i] + new + s[j:]

# 1) 状态字段
rep("    timers: {}, drag: null, mouse: { x: 0, y: 0 },",
    "    timers: {}, drag: null, mouse: { x: 0, y: 0 }, musicHold: false,")

# 2) 待机调度：音乐播放时照常待机，只有“微醺待机段”时暂停
rep("    if (!A.awake || A.paused || A.mode !== 'idle' || A.music.playing) return;",
    "    if (!A.awake || A.paused || A.mode !== 'idle' || A.musicHold) return;", 2)

# 3) 自动说话频率：默认更高
region("  function autonomyRange() {",
       "  function scheduleAutonomy() {",
"""  function autonomyRange() {
    const f = clamp(Number(A.cfg && A.cfg.chatFreq != null ? A.cfg.chatFreq : 3), 0, 4);
    return [[0, 0], [150000, 260000], [70000, 120000], [30000, 60000], [12000, 30000]][f];
  }
""")
rep("    if (A.mode !== 'idle' || A.music.playing) return;\n    if (A.menuOpen || A.settingsOpen || A.shelfOpen || A.musicOpen) return;",
    "    if (A.mode !== 'idle') return;\n    if (A.menuOpen || A.settingsOpen || A.shelfOpen || A.musicOpen || A.pickerOpen) return;")

# 4) actOnce：动作播完定格，等台词说完
rep("""    const v = voiceFilter ? pickTierVoice(voiceFilter) : null;
    const sayP = v ? say(v, { minMs: 2200 }) : Promise.resolve();
    await Promise.race([playing, wait(meta ? meta.duration * 1000 + 500 : 2000)]);
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    if (extra) await extra(seq);
    if (seq !== A.actionSeq) return;
    await Promise.race([sayP, wait(2600)]);
    if (seq !== A.actionSeq) return;
    resumeIdleOrDance();""",
"""    const v = voiceFilter ? pickTierVoice(voiceFilter) : null;
    const sayP = v ? say(v, { minMs: 2200 }) : wait(700);
    await Promise.race([playing, wait(meta ? meta.duration * 1000 + 500 : 2000)]);
    if (seq !== A.actionSeq) return;
    // 序列帧播完：定格在最后一帧，等这句台词说完再切回待机
    await Promise.race([sayP, wait(9000)]);
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    if (extra) await extra(seq);
    if (seq !== A.actionSeq) return;
    resumeIdleOrDance();""")

# 5) 喝酒：动作/演出定格到喝酒语音结束
rep("""    await Promise.race([playing, wait(meta ? meta.duration * 1000 + 600 : 2200)]);
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    setDrunk(A.drunk + (drink.alcohol || 0) * 5);""",
"""    await Promise.race([playing, wait(meta ? meta.duration * 1000 + 600 : 2200)]);
    if (seq !== A.actionSeq) return;
    await Promise.race([sayP, wait(9000)]);
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    setDrunk(A.drunk + (drink.alcohol || 0) * 5);""")

# 6) 自斟自饮：定格一下
rep("""    switchClip(clip, { loop: false, fade: 180 });
    await wait(Math.max(600, A.clips[clip].duration * 1000 - 100));
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);""",
"""    switchClip(clip, { loop: false, fade: 180 });
    await wait(Math.max(600, A.clips[clip].duration * 1000 - 100));
    if (seq !== A.actionSeq) return;
    await wait(900);
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);""")

# 7) 呕吐：先定格呕吐最后一帧说完“おろろろろ”，再黑屏
rep("""    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    await say(null, { text: 'おろろろろ……', minMs: 1500 });
    if (seq !== A.actionSeq) return;
    document.body.classList.add('flash');""",
"""    if (seq !== A.actionSeq) return;
    await say(null, { text: 'おろろろろ……', minMs: 1500 });
    if (seq !== A.actionSeq) return;
    document.body.classList.add('flash');""")
rep("""    document.body.classList.remove('flash');
    if (seq !== A.actionSeq) return;
    const v = A.voiceById.get('BAR_F_START000_PHASE000_060') || pickVoice(x => x.cat === 'BAR_F');""",
"""    document.body.classList.remove('flash');
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    const v = A.voiceById.get('BAR_F_START000_PHASE000_060') || pickVoice(x => x.cat === 'BAR_F');""")

# 8) 欢迎/送别：鞠躬定格到台词说完
rep("""    L('welcome:bow-done mode=' + A.mode);
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    L('welcome:idle-done clip=' + A.layer.current + ' mode=' + A.mode);
    if (seq !== A.actionSeq) return;
    const v = pickVoice(x => x.id.startsWith('SYS_STARTUP')) || pickVoice(x => x.id.startsWith('SYS_CONTINUE')) || pickBarkVoice();
    await say(v, { minMs: 2800 });
    if (seq !== A.actionSeq) return;
    resumeIdleOrDance();""",
"""    L('welcome:bow-done mode=' + A.mode);
    if (seq !== A.actionSeq) return;
    const v = pickVoice(x => x.id.startsWith('SYS_STARTUP')) || pickVoice(x => x.id.startsWith('SYS_CONTINUE')) || pickBarkVoice();
    await say(v, { minMs: 2800 });   // 鞠躬定格到欢迎台词说完
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    resumeIdleOrDance();""")
rep("""    await switchClip('BOW_A', { loop: false, fade: 200 });
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    const v = pickVoice(x => x.id.startsWith('SYS_EXIT')) || pickVoice(x => x.cat === 'SYS');
    await say(v, { minMs: 2200 });          // 一定说完""",
"""    await switchClip('BOW_A', { loop: false, fade: 200 });
    if (seq !== A.actionSeq) return;
    const v = pickVoice(x => x.id.startsWith('SYS_EXIT')) || pickVoice(x => x.cat === 'SYS');
    await say(v, { minMs: 2200 });          // 鞠躬定格到送别台词说完""")

# 9) 动作/台词选择器：单次动作定格
rep("""      await switchClip(name, { loop: !!meta.loop, fade: 200 });
      if (meta.loop) await wait(3600);
      else await wait(meta.duration * 1000 + 120);""",
"""      await switchClip(name, { loop: !!meta.loop, fade: 200 });
      if (meta.loop) await wait(3600);
      else await wait(meta.duration * 1000 + 120);
      if (!meta.loop) await wait(900);   // 停在最后一帧""")

# 10) watchdog 只补待机/说话
rep("""  setInterval(() => {
    if (A.paused || A.mode === 'sleep' || !A.layer.current) return;
    const v = activeVid();""",
"""  setInterval(() => {
    if (A.paused || A.mode === 'sleep' || !A.layer.current) return;
    if (A.mode !== 'idle' && A.mode !== 'talk') return;   // 动作定格期间别重播
    const v = activeVid();""")

# 11) 音乐：整段替换 dance 逻辑
region("  function startDance() {",
       "  function seekMusic(x) {",
"""  // 放音乐时：不整身摇摆；普通时间照常待机，偶尔进入"微醺待机"循环一段再出来
  function musicIdleClips() {
    return Object.keys(A.clips).filter(k => A.clips[k].group === 'idle_b' && A.clips[k].mode === 'inplace');
  }
  function startDance() {
    scheduleMusicHold(rand(8000, 16000));
  }
  function stopDance() {
    clearTimeout(A.timers.musicHold);
    A.musicHold = false;
  }
  function scheduleMusicHold(delay) {
    clearTimeout(A.timers.musicHold);
    if (!A.music.playing || !A.awake) return;
    A.timers.musicHold = setTimeout(async () => {
      clearTimeout(A.timers.musicHold);
      if (!A.music.playing || !A.awake || A.paused) return;
      if (A.mode !== 'idle' || A.musicHold || A.menuOpen || A.settingsOpen || A.shelfOpen || A.musicOpen || A.pickerOpen) {
        scheduleMusicHold(rand(8000, 16000));
        return;
      }
      const pool = musicIdleClips();
      if (!pool.length) { scheduleMusicHold(rand(20000, 35000)); return; }
      clearIdle();
      A.musicHold = true;
      const seq = A.actionSeq;
      const clip = pick(pool);
      await switchClip(clip, { loop: true, fade: 520, rate: 0.92 });
      await wait(rand(14000, 26000));
      A.musicHold = false;
      if (seq !== A.actionSeq || !A.music.playing || A.mode !== 'idle') {
        if (A.music.playing) scheduleMusicHold(rand(12000, 22000));
        return;
      }
      const n = await pickSmoothIdle();
      if (A.music.playing && A.mode === 'idle' && !A.musicHold) {
        await switchClip(n, { loop: true, fade: 420 });
        scheduleIdle();
      }
      if (A.music.playing) scheduleMusicHold(rand(18000, 32000));
    }, delay);
  }

""")

# 12) 播放音乐入口
rep("    if (A.mode === 'idle' || A.mode === 'dance') startDance();",
    "    if (A.mode === 'idle' || A.mode === 'talk') { startDance(); scheduleIdle(1200); }")
rep("""    A.music.playing = false;
    stopDance();
    clearInterval(A.timers.musicBar);""",
"""    A.music.playing = false;
    stopDance();
    clearInterval(A.timers.musicBar);
    if (A.awake && A.mode === 'idle') scheduleIdle(1500);""")

# 13) 暂停/继续音乐
region("  function pauseMusic() {", "  function updateMusicBar() {",
"""  function pauseMusic() {
    if (A.music.audio) { A.music.audio.pause(); A.music.playing = false; }
    stopDance();
    if (A.awake && A.mode === 'idle') {
      pickSmoothIdle().then(n => { if (A.mode === 'idle' && !A.music.playing) switchClip(n, { loop: true, fade: 360 }); });
      scheduleIdle(1500);
    }
  }
  function resumeMusic() {
    if (A.music.audio) { A.music.audio.play().catch(() => { }); A.music.playing = true; if (A.awake && A.mode === 'idle') { startDance(); scheduleIdle(1200); } }
  }

""")

# 14) 恢复待机时音乐处理
rep("    A.mode = 'idle';\n    if (A.music.playing) { startDance(); return; }",
    "    A.mode = 'idle';\n    if (A.music.playing) { startDance(); scheduleIdle(); return; }")

open(p, "w", encoding="utf-8").write(s)
print("renderer patched", len(s))

# ---------- main：默认频率更高 + 老配置迁移 ----------
p = r"app/main.js"
s = open(p, encoding="utf-8").read()
s = s.replace("noActivate: true, hideOnFullscreen: true, drunk: 0, hangover: false, chatFreq: 2,",
              "noActivate: true, hideOnFullscreen: true, drunk: 0, hangover: false, chatFreq: 3, chatVersion: 1,")
s = s.replace("""function loadCfg() {
  try { cfg = { ...DEFAULT_CFG, ...JSON.parse(fs.readFileSync(cfgPath(), 'utf8')) }; }
  catch { cfg = { ...DEFAULT_CFG }; }
  cfg.S = Math.max(MIN_S, Math.min(MAX_S, Number(cfg.S) || DEFAULT_CFG.S));
}""",
"""function loadCfg() {
  let raw = {};
  try { raw = JSON.parse(fs.readFileSync(cfgPath(), 'utf8')); } catch { raw = {}; }
  cfg = { ...DEFAULT_CFG, ...raw };
  // 老配置没有 chatVersion 的，把默认自主说话频率从“中”迁到“高”（只迁一次）
  if (raw.chatVersion == null) { cfg.chatFreq = 3; cfg.chatVersion = 1; }
  cfg.S = Math.max(MIN_S, Math.min(MAX_S, Number(cfg.S) || DEFAULT_CFG.S));
}""")
open(p, "w", encoding="utf-8").write(s)
print("main patched")
