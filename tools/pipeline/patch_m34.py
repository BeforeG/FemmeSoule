# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old,new,n=1):
    global s
    assert s.count(old)>=n, "MISS "+old[:80]
    s=s.replace(old,new,n)

# ---------- 对决时暂停普通待机调度，改用战斗待机 + 场景动作 ----------
rep("    if (!A.awake || A.paused || A.mode !== 'idle' || A.musicHold) return;",
    "    if (!A.awake || A.paused || A.mode !== 'idle' || A.musicHold) return;\n    if (B && B.active) return;")
rep("      if (!A.awake || A.paused || A.mode !== 'idle' || A.musicHold) return;",
    "      if (!A.awake || A.paused || A.mode !== 'idle' || A.musicHold) return;\n      if (B && B.active) return;")

# 场景动作播放器 + 战斗待机轮换
rep("""  function updateBattleHud() {""",
"""  function playBattleAction(name) {
    if (!B.active || !A.clips[name] || A.mode !== 'idle') return;
    const meta = A.clips[name];
    B.actionUntil = Date.now() + meta.duration * 1000 + 500;
    switchClip(name, { loop: false, fade: 180 });
    if (meta.loop) return;
    setTimeout(() => {
      if (B.active && A.mode === 'idle' && Date.now() >= (B.actionUntil || 0) - 300) {
        switchClip(pick(idleCandidates()), { loop: true, fade: 320 });
      }
    }, meta.duration * 1000 + 380);
  }
  function battlePickAction() {
    if (!B.active) return;
    const pool = Object.keys(A.clips).filter(k => A.clips[k].group === 'suggest' && inplace(k));
    if (pool.length) playBattleAction(pick(pool));
  }
  function battleDrinkAction() {
    if (!B.active) return;
    const pool = Object.keys(A.clips).filter(k => A.clips[k].group === 'drink' && inplace(k));
    if (pool.length) playBattleAction(pick(pool));
  }
  function battleIdleLoop() {
    if (!B.active) return;
    clearTimeout(B.idleTimer);
    const wait = rand(5000, 9000);
    B.idleTimer = setTimeout(() => {
      if (!B.active) return;
      if (A.mode === 'idle' && Date.now() > (B.actionUntil || 0)) {
        switchClip(pick(idleCandidates()), { loop: true, fade: 380 });
      }
      battleIdleLoop();
    }, wait);
  }

  function updateBattleHud() {""")

# 开局/回合/结算时配动作
rep("""    battleVoice('start');
    interrupt();""",
"""    battleVoice('start');
    interrupt();""")
rep("""    drawCard(1);
    setTimeout(() => { if (B.active) startRound(); }, 700);""",
"""    drawCard(1);
    battleIdleLoop();
    setTimeout(() => {
      if (!B.active) return;
      const intro = ['SUGGEST_A_TYPEA', 'CHEERS_A_TYPEA', 'BOW_A'].filter(k => A.clips[k] && inplace(k));
      if (intro.length) playBattleAction(pick(intro));
    }, 280);
    setTimeout(() => { if (B.active) startRound(); }, 1100);""")
rep("""    battleMsg('选一杯吧，达令。');
    if (Math.random() < 0.35) battleVoice('start');""",
"""    battleMsg('选一杯吧，达令。');
    if (Math.random() < 0.35) battleVoice('start');
    if (Math.random() < 0.45) battlePickAction();""")
rep("""    battleMsg('干杯——你 +' + pGain + '，梵 +' + hGain + '。硬币 +' + gain);""",
"""    battleMsg('干杯——你 +' + pGain + '，梵 +' + hGain + '。硬币 +' + gain);
    battleDrinkAction();""")


# 结束对决输了/平了也配动作
rep("""    } else if (result === 'lose') {
      say(null, { text: '嘻嘻……达令，你输了哦。下次我会温柔一点的。', minMs: 3200 });
      resumeIdleOrDance();""",
"""    } else if (result === 'lose') {
      const pool = Object.keys(A.clips).filter(k => A.clips[k].group === 'cheers' && inplace(k));
      if (pool.length) switchClip(pick(pool), { loop: false, fade: 180 });
      say(null, { text: '嘻嘻……达令，你输了哦。下次我会温柔一点的。', minMs: 3200 });
      setTimeout(() => resumeIdleOrDance(), 1400);""")

# 收藏/CG 打开时也切回对应的待机动作（她会在后面看着）
rep("""    collectionPanel.classList.add('open');
    collectionPanel.style.zoom = A.uiScale;
    updateSceneMusic(true);""",
"""    collectionPanel.classList.add('open');
    collectionPanel.style.zoom = A.uiScale;
    updateSceneMusic(true);
    if (!A.battleActive && A.mode === 'idle') {
      const pool = Object.keys(A.clips).filter(k => A.clips[k].group === 'suggest' && inplace(k));
      if (pool.length) playBattleAction(pick(pool));
    }""")

open(p,"w",encoding="utf-8").write(s)
print("battle actions patched")

# ---------- 设置：场景音乐开关 ----------
rep2 = None
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()
s = s.replace("""      <div class="set-row"><span>自主说话</span><button class="set-btn" id="setChat"></button></div>""",
"""      <div class="set-row"><span>自主说话</span><button class="set-btn" id="setChat"></button></div>
      <div class="set-row"><span>场景音乐</span><button class="set-btn" id="setSceneMusic"></button></div>""")
s = s.replace("""      const chatLabels = ['关', '低', '中', '高', '很高'];""",
"""      btn('setSceneMusic').textContent = (A.cfg.sceneMusic === false) ? '关' : '开';
      btn('setSceneMusic').classList.toggle('on', A.cfg.sceneMusic !== false);
      const chatLabels = ['关', '低', '中', '高', '很高'];""")
s = s.replace("""    $('setChat').onclick = async () => {""",
"""    $('setSceneMusic').onclick = async () => {
      A.cfg.sceneMusic = A.cfg.sceneMusic === false;
      await window.fsd.cfgSet({ sceneMusic: A.cfg.sceneMusic });
      paint();
      if (A.cfg.sceneMusic) updateSceneMusic(true);
      else { if (A.music.sceneMode) stopMusicAudio(); }
    };
    $('setChat').onclick = async () => {""")
open(p,"w",encoding="utf-8").write(s)
print("settings scene music")
PY
