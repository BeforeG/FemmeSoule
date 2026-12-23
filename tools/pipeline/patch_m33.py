# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old,new,n=1):
    global s
    assert s.count(old)>=n, "MISS "+old[:80]
    s=s.replace(old,new,n)

# ---------- 音乐引擎：支持场景 BGM（自动切歌、单曲循环） ----------
rep("""  function playTrack(i) {
    if (!A.tracks.length || i < 0 || i >= A.tracks.length) return;
    stopMusicAudio();
    const t = A.tracks[i];
    const au = new Audio('../assets/' + t.file);
    au.volume = clamp(A.cfg.musicVolume, 0, 1);
    au.onended = () => { if (A.music.idx === i) playTrack((i + 1) % A.tracks.length); };
    au.ontimeupdate = () => updateMusicBar();
    au.onloadedmetadata = () => { A.music.duration = au.duration || t.duration || 0; updateMusicBar(); };
    A.music.audio = au;
    A.music.idx = i;
    A.music.playing = true;
    A.music.duration = t.duration || 0;
    au.play().catch(() => { A.music.playing = false; });
    musicBar.classList.add('show');
    updateMusicBar();
    updateMusicPanel();
    if (A.mode === 'idle' || A.mode === 'talk') { startDance(); scheduleIdle(1200); }
  }""",
"""  function playTrack(i, opts = {}) {
    if (!A.tracks.length || i < 0 || i >= A.tracks.length) return;
    stopMusicAudio();
    const t = A.tracks[i];
    const auto = !!opts.auto;
    const loopSingle = !!opts.loopSingle;
    if (!auto) { A.music.manualActive = true; A.music.manualIdx = i; }
    A.music.sceneMode = auto;
    A.music.loopSingle = loopSingle;
    const au = new Audio('../assets/' + t.file);
    au.volume = clamp(A.cfg.musicVolume, 0, 1);
    au.onended = () => {
      if (A.music.audio !== au) return;
      if (A.music.loopSingle) playTrack(i, { auto: true, loopSingle: true });
      else playTrack((i + 1) % A.tracks.length, { auto: A.music.sceneMode });
    };
    au.ontimeupdate = () => updateMusicBar();
    au.onloadedmetadata = () => { A.music.duration = au.duration || t.duration || 0; updateMusicBar(); };
    A.music.audio = au;
    A.music.idx = i;
    A.music.playing = true;
    A.music.duration = t.duration || 0;
    au.play().catch(() => { A.music.playing = false; });
    musicBar.classList.add('show');
    updateMusicBar();
    updateMusicPanel();
    if (A.mode === 'idle' || A.mode === 'talk') { startDance(); scheduleIdle(1200); }
  }

  /* ---------- 场景 BGM：酒桌对决 / 收藏 / 微醺 / 平时 各自配乐 ---------- */
  const SCENE_TRACKS = {
    normal: ['IDLE', 'LOUNGE', 'VELVET WAKE'],
    battle: ['PANDEMONIUM', "DEMON'S SHOT"],
    gallery: ['DAYDREAM', 'GRACE'],
    drunk: ['BAD TRIP', 'DAMNATION'],
  };
  function sceneTrackIndex(scene) {
    const titles = SCENE_TRACKS[scene] || SCENE_TRACKS.normal;
    for (const t of titles) {
      const i = A.tracks.findIndex(x => (x.title || '').toUpperCase().includes(t));
      if (i >= 0) return i;
    }
    return A.tracks.length ? 0 : -1;
  }
  function currentScene() {
    if (A.cgOpen || A.collectionOpen) return 'gallery';
    if (B && B.active) return 'battle';
    if (A.drunk >= 75) return 'drunk';
    return 'normal';
  }
  function playSceneMusic(scene, force) {
    if (!A.cfg) return;
    if (A.cfg.sceneMusic === false) return;
    if (!scene) scene = currentScene();
    if (!force && A.music.scene === scene && A.music.playing) return;
    if (!force && A.music.scene === scene && A.music.manualActive && scene === 'normal') return;
    A.music.scene = scene;
    if (scene === 'normal' && A.music.manualActive && A.music.manualIdx != null) {
      if (A.music.idx !== A.music.manualIdx || !A.music.playing) playTrack(A.music.manualIdx, { auto: true });
      return;
    }
    const i = sceneTrackIndex(scene);
    if (i < 0) return;
    if (A.music.idx === i && A.music.playing && A.music.sceneMode) return;
    playTrack(i, { auto: true, loopSingle: true });
  }
  function updateSceneMusic(force) { playSceneMusic(currentScene(), force); }""")

# ---------- 场景变化时更新 BGM ----------
# setDrunk
rep("    updateMeter();\n    window.fsd.cfgSet({ drunk: A.drunk });",
    "    updateMeter();\n    window.fsd.cfgSet({ drunk: A.drunk });\n    if (A.cfg) updateSceneMusic();")
# 打开/关闭对决
rep("    battle.classList.add('open');\n    battleMsg('来吧，达令。今晚谁先醉倒呢？');",
    "    battle.classList.add('open');\n    updateSceneMusic(true);\n    battleMsg('来吧，达令。今晚谁先醉倒呢？');")
rep("""    battle.classList.remove('open');
    document.body.classList.remove('battle');
    const el = battle.querySelector('#btlResult'); if (el) el.classList.remove('show');
    if (A.collection) { A.collection.coins = B.coins; saveCollection(); }""",
"""    battle.classList.remove('open');
    document.body.classList.remove('battle');
    clearTimeout(B.idleTimer);
    B.actionUntil = 0;
    const el = battle.querySelector('#btlResult'); if (el) el.classList.remove('show');
    if (A.collection) { A.collection.coins = B.coins; saveCollection(); }
    setTimeout(() => updateSceneMusic(true), 120);""")
# 打开/关闭收藏 & CG
rep("    collectionPanel.classList.add('open');\n    collectionPanel.style.zoom = A.uiScale;",
    "    collectionPanel.classList.add('open');\n    collectionPanel.style.zoom = A.uiScale;\n    updateSceneMusic(true);")
rep("    collectionPanel.classList.remove('open');\n    if (A.cfg.noActivate",
    "    collectionPanel.classList.remove('open');\n    updateSceneMusic();\n    if (A.cfg.noActivate")
rep("    cgView.classList.add('open');\n    A.cgOpen = true;",
    "    cgView.classList.add('open');\n    A.cgOpen = true;\n    updateSceneMusic(true);")
rep("  function closeCgView() { A.cgOpen = false; cgView.classList.remove('open'); }",
    "  function closeCgView() { A.cgOpen = false; cgView.classList.remove('open'); updateSceneMusic(); }")

# 手动播放/暂停要标记为手动模式
rep("    if (!auto) { A.music.manualActive = true; A.music.manualIdx = i; }",
    "    if (!auto) { A.music.manualActive = true; A.music.manualIdx = i; }")
rep("  function pauseMusic() {\n    if (A.music.audio) { A.music.audio.pause(); A.music.playing = false; }",
    "  function pauseMusic() {\n    if (A.music.audio) { A.music.audio.pause(); A.music.playing = false; }\n    if (A.music.scene) A.music.scenePaused = A.music.scene;")

# 启动时自动开场景音乐
rep("    const pool = idleCandidates();\n    await switchClip(pick(pool), { loop: true, fade: 200 });",
    "    const pool = idleCandidates();\n    await switchClip(pick(pool), { loop: true, fade: 200 });\n    setTimeout(() => { try { updateSceneMusic(true); } catch (e) { } }, 1400);")

open(p,"w",encoding="utf-8").write(s)
print("scene music patched")

# ---------- main 配置默认开场景音乐 ----------
p = r"app/main.js"
s = open(p, encoding="utf-8").read()
s = s.replace("chatFreq: 3, chatVersion: 1,", "chatFreq: 3, chatVersion: 1, sceneMusic: true,")
open(p,"w",encoding="utf-8").write(s)
print("main config")
