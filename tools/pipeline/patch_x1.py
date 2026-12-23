# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old,new,n=1):
    global s
    assert s.count(old)>=n, "MISS "+old[:80]
    s=s.replace(old,new,n)

# ---------- 1) 收起：给即时反馈；再次点收起=立刻收起 ----------
rep("""  function requestHideFlow(kind) {
    if (A.pendingHideFlow) return;
    if (A.battleActive) closeBattle('forfeit');
    A.pendingHideFlow = { kind, startedAt: Date.now() };
    (async () => {
      // 等她把手头的动作/话说
      while (A.pendingHideFlow && Date.now() - A.pendingHideFlow.startedAt < 40000) {
        const busy = A.mode === 'action' || A.mode === 'talk' ||
          document.body.classList.contains('in-cutin') ||
          (A.voiceAudio && !A.voiceAudio.paused);
        if (!busy) break;
        await wait(200);
      }""",
"""  function requestHideFlow(kind) {
    if (A.pendingHideFlow) {
      // 已经在收：第二次点就是“立刻收”，避免看起来失灵
      const k = A.pendingHideFlow.kind;
      A.pendingHideFlow = null;
      if (k === 'quit') window.fsd.quit(); else window.fsd.hide();
      return;
    }
    if (A.battleActive) closeBattle('forfeit');
    A.pendingHideFlow = { kind, startedAt: Date.now() };
    let hinted = false;
    (async () => {
      // 等她把手头的动作/话说；期间给一句提示，别让人以为没反应
      while (A.pendingHideFlow && Date.now() - A.pendingHideFlow.startedAt < 40000) {
        const busy = A.mode === 'action' || A.mode === 'talk' ||
          document.body.classList.contains('in-cutin') ||
          (A.voiceAudio && !A.voiceAudio.paused);
        if (!busy) break;
        if (!hinted && !A.voiceAudio) { hinted = true; showLine({ text: '……等我一下嘛。', minMs: 1000 }); }
        await wait(200);
      }""")

# 送别：先让提示消失，动作和语音并行，缩短等待
rep("""  async function actFarewell(kind) {
    interrupt();
    A.mode = 'action';
    const seq = A.actionSeq;
    await switchClip('BOW_A', { loop: false, fade: 200 });
    if (seq !== A.actionSeq) return;
    const v = pickVoice(x => x.id.startsWith('SYS_EXIT')) || pickVoice(x => x.cat === 'SYS');
    await say(v, { minMs: 2200 });          // 鞠躬定格到送别台词说完""",
"""  async function actFarewell(kind) {
    interrupt();
    A.mode = 'action';
    const seq = A.actionSeq;
    const bow = switchClip('BOW_A', { loop: false, fade: 200 });
    const pool = A.voices.filter(x => x.id.startsWith('SYS_EXIT')).sort((a, b) => a.dur - b.dur);
    const v = pool[0] || pickVoice(x => x.cat === 'SYS');
    await Promise.allSettled([bow, say(v, { minMs: 1600 })]);   // 鞠躬 + 送别同时进行、都说完""")

# ---------- 2) 场景音乐：只有酒桌对决自动放，其它场景不自动 ----------
rep("""    if (A.drunk >= 75) return 'drunk';
    return 'normal';
  }""",
"""    return 'normal';
  }""")
rep("""  function updateSceneMusic(force) { playSceneMusic(currentScene(), force); }""",
"""  function updateSceneMusic(force) { playSceneMusic(currentScene(), force); }
  function stopAutoBGM() {
    if (A.music.sceneMode) stopMusicAudio();
    musicBar.classList.remove('show');
  }""")
# setDrunk 不切音乐
rep("    window.fsd.cfgSet({ drunk: A.drunk });\n    if (A.cfg) updateSceneMusic();",
    "    window.fsd.cfgSet({ drunk: A.drunk });")
# 收藏/CG 不切音乐
rep("    collectionPanel.style.zoom = A.uiScale;\n    updateSceneMusic(true);", "    collectionPanel.style.zoom = A.uiScale;")
rep("    collectionPanel.classList.remove('open');\n    updateSceneMusic();", "    collectionPanel.classList.remove('open');")
rep("    cgView.classList.add('open');\n    A.cgOpen = true;\n    updateSceneMusic(true);", "    cgView.classList.add('open');\n    A.cgOpen = true;")
rep("  function closeCgView() { A.cgOpen = false; cgView.classList.remove('open'); updateSceneMusic(); }",
    "  function closeCgView() { A.cgOpen = false; cgView.classList.remove('open'); }")
# 启动不自动 BGM
rep("    await switchClip(pick(pool), { loop: true, fade: 200 });\n    setTimeout(() => { try { updateSceneMusic(true); } catch (e) { } }, 1400);",
    "    await switchClip(pick(pool), { loop: true, fade: 200 });")
# 对决：记录进入前的音乐，结束恢复/停止
rep("""    B.playerDrunk = 0; B.musicWasPlaying = A.music.playing;
    pauseMusic();""",
"""    B.playerDrunk = 0;
    B.prevMusic = { playing: A.music.playing, idx: A.music.idx, manual: A.music.manualActive };
    pauseMusic();""")
rep("""    battle.classList.add('open');
    updateSceneMusic(true);""",
"""    battle.classList.add('open');
    playSceneMusic('battle', true);""")
rep("""    if (A.collection) { A.collection.coins = B.coins; saveCollection(); }
    setTimeout(() => updateSceneMusic(true), 120);""",
"""    if (A.collection) { A.collection.coins = B.coins; saveCollection(); }
    // 只有对决自动放 BGM；结束后恢复进入前的歌（如果有）或停掉
    const prev = B.prevMusic || null;
    B.prevMusic = null;
    if (prev && prev.playing && prev.idx >= 0) {
      if (prev.manual) { A.music.manualActive = true; A.music.manualIdx = prev.idx; }
      playTrack(prev.idx, { auto: true, loopSingle: true });
    } else {
      stopAutoBGM();
    }""")

# ---------- 3) 拖动可靠性：全局按下状态 + 卡死自愈 ----------
rep("    timers: {}, drag: null, mouse: { x: 0, y: 0 }, musicHold: false,",
    "    timers: {}, drag: null, mouse: { x: 0, y: 0 }, musicHold: false, pointerDown: false,")
rep("""    window.addEventListener('pointerup', () => { if (A.music.dragging) A.music.dragging = false; });""",
"""    window.addEventListener('pointerup', () => { if (A.music.dragging) A.music.dragging = false; A.pointerDown = false; });
    setInterval(() => {
      if (A.dragging && !A.pointerDown) {
        A.dragging = false;
        document.body.classList.remove('dragging');
        try { window.fsd.dragEnd(); } catch (e) { }
      }
    }, 1500);""")
rep("""      if (e.target.closest('#menu, #settings, #shelf, #musicPanel, #picker, #musicBar, #battle, #collection, #cgView')) return;
      if (A.battleActive || A.collectionOpen || A.cgOpen) return;""",
"""      if (e.target.closest('#menu, #settings, #shelf, #musicPanel, #picker, #musicBar, #battle, #collection, #cgView, #musicCtl')) return;
      if (A.battleActive || A.collectionOpen || A.cgOpen) return;""")
rep("""      if (A.pendingHideFlow) { A.pendingHideFlow = null; window.fsd.cancelHide && window.fsd.cancelHide(); }
      markInteraction();""",
"""      if (A.pendingHideFlow) { A.pendingHideFlow = null; window.fsd.cancelHide && window.fsd.cancelHide(); }
      A.pointerDown = true;
      markInteraction();""")

open(p,"w",encoding="utf-8").write(s)
print("patch1 ok")
