# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new, count=1):
    global s
    assert old in s, "MISS " + old[:80]
    s = s.replace(old, new, count)

# ---------- 状态 ----------
rep("    timers: {}, drag: null, mouse: { x: 0, y: 0 },",
    "    timers: {}, drag: null, mouse: { x: 0, y: 0 }, musicHold: false,")

# ---------- 待机：音乐播放时也照常换普通待机；音乐“微醺待机”单独一段 ----------
rep("    if (!A.awake || A.paused || A.mode !== 'idle' || A.music.playing) return;",
    "    if (!A.awake || A.paused || A.mode !== 'idle' || A.musicHold) return;")
rep("      if (!A.awake || A.paused || A.mode !== 'idle' || A.music.playing) return;",
    "      if (!A.awake || A.paused || A.mode !== 'idle' || A.musicHold) return;")

# ---------- 自主说话默认更频繁 ----------
rep("""  function autonomyRange() {
    const f = clamp(Number(A.cfg && A.cfg.chatFreq != null ? A.cfg.chatFreq : 2), 0, 4);
    return [[0, 0], [200000, 320000], [90000, 160000], [45000, 85000], [22000, 45000]][f];
  }""",
"""  function autonomyRange() {
    const f = clamp(Number(A.cfg && A.cfg.chatFreq != null ? A.cfg.chatFreq : 3), 0, 4);
    return [[0, 0], [150000, 260000], [70000, 120000], [30000, 60000], [12000, 30000]][f];
  }""")
rep("    if (A.mode !== 'idle' || A.music.playing) return;\n    if (A.menuOpen || A.settingsOpen || A.shelfOpen || A.musicOpen) return;",
    "    if (A.mode !== 'idle') return;\n    if (A.menuOpen || A.settingsOpen || A.shelfOpen || A.musicOpen || A.pickerOpen) return;")

# ---------- 动作结束：保持最后一帧，等台词说完再回待机 ----------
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
    // 动作序列播完：停在最后一帧，等这句台词说完
    await Promise.race([sayP, wait(9000)]);
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    if (extra) await extra(seq);
    if (seq !== A.actionSeq) return;
    resumeIdleOrDance();""")

# 喝酒：保持最后一帧到喝酒语音结束
rep("""    await Promise.race([playing, wait(meta ? meta.duration * 1000 + 600 : 2200)]);
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    setDrunk(A.drunk + (drink.alcohol || 0) * 5);""",
"""    await Promise.race([playing, wait(meta ? meta.duration * 1000 + 600 : 2200)]);
    if (seq !== A.actionSeq) return;
    // 动作/演出结束后先定格，等喝酒语音说完
    await Promise.race([sayP, wait(9000)]);
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    setDrunk(A.drunk + (drink.alcohol || 0) * 5);""")

# 自斟自饮：动作结束停一下再回待机
rep("""    switchClip(clip, { loop: false, fade: 180 });
    await wait(Math.max(600, A.clips[clip].duration * 1000 - 100));
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);""",
"""    switchClip(clip, { loop: false, fade: 180 });
    await wait(Math.max(600, A.clips[clip].duration * 1000 - 100));
    if (seq !== A.actionSeq) return;
    await wait(900);   // 定格在最后一帧
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);""")

# 呕吐：先定格说“おろろろろ”，再黑屏、回待机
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
    const v = A.voiceById.get('BAR_F_START000_PHASE000_060') || pickVoice(x => x.cat === 'BAR_F');
    await say(v, { minMs: 3000 });""",
"""    document.body.classList.remove('flash');
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    const v = A.voiceById.get('BAR_F_START000_PHASE000_060') || pickVoice(x => x.cat === 'BAR_F');
    await say(v, { minMs: 3000 });""")

# 欢迎/送别：鞠躬定格到台词说完
rep("""    await switchClip('BOW_A', { loop: false, fade: 200 });
    L('welcome:bow-done mode=' + A.mode);
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    L('welcome:idle-done clip=' + A.layer.current + ' mode=' + A.mode);
    if (seq !== A.actionSeq) return;
    const v = pickVoice(x => x.id.startsWith('SYS_STARTUP')) || pickVoice(x => x.id.startsWith('SYS_CONTINUE')) || pickBarkVoice();
    await say(v, { minMs: 2800 });
    if (seq !== A.actionSeq) return;
    resumeIdleOrDance();""",
"""    await switchClip('BOW_A', { loop: false, fade: 200 });
    L('welcome:bow-done mode=' + A.mode);
    if (seq !== A.actionSeq) return;
    const v = pickVoice(x => x.id.startsWith('SYS_STARTUP')) || pickVoice(x => x.id.startsWith('SYS_CONTINUE')) || pickBarkVoice();
    await say(v, { minMs: 2800 });   // 鞠躬最后一帧定格到欢迎台词说完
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
    await say(v, { minMs: 2200 });          // 鞠躬最后一帧定格到送别台词说完""")

# 动作/台词选择器：单次动作定格一会儿再回待机
rep("""    } else {
      await switchClip(name, { loop: !!meta.loop, fade: 200 });
      if (meta.loop) await wait(3600);
      else await wait(meta.duration * 1000 + 120);
    }""",
"""    } else {
      await switchClip(name, { loop: !!meta.loop, fade: 200 });
      if (meta.loop) await wait(3600);
      else await wait(meta.duration * 1000 + 120);
      await wait(meta.loop ? 0 : 900);   // 单次动作停在最后一帧看一会儿
    }""")

# 看门狗：只在待机/说话时补播，别把“定格最后一帧”重新播起来
rep("""  setInterval(() => {
    if (A.paused || A.mode === 'sleep' || !A.layer.current) return;
    const v = activeVid();""",
"""  setInterval(() => {
    if (A.paused || A.mode === 'sleep' || !A.layer.current) return;
    if (A.mode !== 'idle' && A.mode !== 'talk') return;   // 动作定格期间不要重播
    const v = activeVid();""")

# ---------- 音乐：不整身摇摆，偶尔进入微醺待机循环 ----------
rep("""  function startDance() {
    stopDance();
    if (!A.music.playing || !A.awake) return;
    A.mode = 'dance';
    pet.classList.add('dancing');
    danceStep();
  }
  function stopDance() {
    clearTimeout(A.dance.timer);
    pet.classList.remove('dancing');
    if (A.mode === 'dance') A.mode = 'idle';
  }
  async function danceStep() {
    if (!A.music.playing || A.mode !== 'dance') return;
    const moves = ['CHEERS_A_TYPEA', 'SUGGEST_A_TYPEA', 'SUGGEST_A_TYPEB', 'SHUFFLE_A_TYPEB', 'BOW_A']
      .filter(k => A.clips[k] && inplace(k));
    if (moves.length && Math.random() < 0.6) {
      const m = pick(moves);
      await switchClip(m, { loop: false, fade: 180 });
      if (A.mode !== 'dance') return;
      await wait(Math.max(500, (A.clips[m].duration * 1000) * rand(0.9, 1.4)));
    } else {
      const ids = idleCandidates().filter(k => k !== A.layer.current);
      await switchClip(ids.length ? pick(ids) : A.layer.current, { loop: true, fade: 300 });
      if (A.mode !== 'dance') return;
      await wait(rand(1500, 2600));
    }
    if (A.mode !== 'dance') return;
    A.dance.timer = setTimeout(danceStep, rand(600, 1200));
  }""",
"""  // 放音乐时：不整身摇摆；普通时间照常待机换动作，偶尔切到"微醺待机"循环一段再出来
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
  }""")

# 播放/停止/暂停音乐：接新逻辑
rep("    if (A.mode === 'idle' || A.mode === 'dance') startDance();",
    "    if (A.mode === 'idle' || A.mode === 'talk') { startDance(); scheduleIdle(1200); }")
rep("""    A.music.playing = false;
    stopDance();
    clearInterval(A.timers.musicBar);""",
"""    A.music.playing = false;
    stopDance();
    clearInterval(A.timers.musicBar);
    if (A.awake && A.mode === 'idle') scheduleIdle(1500);""")
rep("""  function pauseMusic() {
    if (A.music.audio) { A.music.audio.pause(); A.music.playing = false; }
    stopDance();
    if (A.mode === 'dance') resumeIdleOrDance();
  }
  function resumeMusic() {
    if (A.music.audio) { A.music.audio.play().catch(() => { }); A.music.playing = true; if (A.mode === 'idle') startDance(); }
  }""",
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
  }""")

# resumeIdleOrDance：音乐时不再进入 dance 状态，正常待机 + 音乐定时
rep("""    A.mode = 'idle';
    if (A.music.playing) { startDance(); return; }""",
"""    A.mode = 'idle';
    if (A.music.playing) { startDance(); scheduleIdle(); return; }""")

open(p, "w", encoding="utf-8").write(s)
print("renderer music/hold/freq patched")
