# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    assert old in s, "NOT FOUND: " + old[:60]
    s = s.replace(old, new)

# 状态字段
rep("    drag: null, mouse: { x: 0, y: 0 },",
    "    drag: null, mouse: { x: 0, y: 0 },\n    drinks: [], shelfOpen: false, shelfBuilt: false, cutinToken: 0, cutinMeta: null,")

# 布局时同步酒单/演出窗位置
rep("""    A.petRect = { left: petLeft, top: petTop, w: layout.charW, h: layout.charH };
    positionBubble();""",
"""    A.petRect = { left: petLeft, top: petTop, w: layout.charW, h: layout.charH };
    if (A.shelfOpen) positionShelf();
    if (A.cutinMeta && $('cutin').classList.contains('show')) layoutCutin(A.cutinMeta);
    positionBubble();""")

# 命中检测包含酒单
rep("""    if (A.settingsOpen && inRect(settings, x, y)) return true;""",
"""    if (A.settingsOpen && inRect(settings, x, y)) return true;
    if (A.shelfOpen && inRect($('shelf'), x, y)) return true;""")

# 打开右键菜单时收起酒单
rep("""  function openMenu(x, y) {
    A.menuXY = { x, y };""",
"""  function openMenu(x, y) {
    closeShelf();
    A.menuXY = { x, y };""")

# 菜单项
rep("""    { id: 'drink', label: '陪我喝一杯' },
    { id: 'cheer', label: '干杯' },""",
"""    { id: 'drink', label: '陪我喝一杯', sub: '›' },
    { id: 'cheer', label: '干杯' },""")

rep("""    if (id === 'talk') actTalk();
    else if (id === 'drink') actDrink();""",
"""    if (id === 'talk') actTalk();
    else if (id === 'drink') openShelf();""")

# 在动作区后插入：演出窗 / 酒单 / 酒系统 / 醉酒事件
anchor = "  /* ---------------- 醉意值 UI ---------------- */"
assert anchor in s
new_block = r"""  /* ---------------- 演出窗（带切镜动作） ---------------- */
  function layoutCutin(meta) {
    const box = $('cutin');
    const maxW = A.layout.winW * 0.92;
    const w = Math.min(maxW, A.layout.barW * 1.08);
    const h = w * meta.h / meta.w;
    const barTop = A.layout.winH - A.layout.barH;
    box.style.width = Math.round(w) + 'px';
    box.style.height = Math.round(h) + 'px';
    box.style.left = Math.round((A.layout.winW - w) / 2) + 'px';
    const top = Math.max(4, barTop + A.layout.barH * 0.15 - h);
    box.style.top = Math.round(top) + 'px';
  }

  function playCutin(name) {
    const meta = A.clips[name];
    if (!meta) return Promise.resolve(false);
    const cv = $('cutinVideo');
    const box = $('cutin');
    const token = ++A.cutinToken;
    A.mode = 'action';
    clearIdleTimers();
    hideBubble();
    A.cutinMeta = meta;
    layoutCutin(meta);
    document.body.classList.add('in-cutin');
    box.classList.add('show');
    cv.src = '../assets/' + meta.file;
    cv.loop = false;
    return new Promise((resolve) => {
      let done = false;
      const finish = (ok) => {
        if (done) return;
        done = true;
        box.classList.remove('show');
        document.body.classList.remove('in-cutin');
        A.cutinMeta = null;
        try { cv.pause(); } catch (e) {}
        resolve(ok);
      };
      cv.oncanplay = async () => {
        if (token !== A.cutinToken) return finish(false);
        try { await cv.play(); } catch (e) {}
        setTimeout(() => finish(true), Math.max(200, meta.duration * 1000 - 40));
      };
      cv.onerror = () => finish(false);
      cv.load();
    });
  }

  /* ---------------- 酒单 / 酒系统 ---------------- */
  const PHASE_BY_TIER = { A: 'PHASE000', B: 'PHASE020', C: 'PHASE040' };
  function pickTierVoice(prefix) {
    const ph = PHASE_BY_TIER[drunkTier()];
    const c = A.voices.filter(v => v.id.startsWith(prefix) && v.id.includes(ph) && v.dur < 7.5);
    if (c.length) return pick(c);
    return pickVoice(v => v.id.startsWith(prefix) && v.dur < 7.5);
  }

  function showBubbleText(text, ms) {
    showBubble(text, null);
    clearTimeout(A.bubbleTimer);
    A.bubbleTimer = setTimeout(hideBubble, ms || 3000);
  }

  function positionShelf() {
    if (!A.layout) return;
    const sh = $('shelf');
    const r = sh.getBoundingClientRect();
    sh.style.left = Math.round((A.layout.winW - r.width) / 2) + 'px';
    sh.style.top = Math.round(Math.max(8, A.layout.topSpace * 0.12)) + 'px';
  }

  function buildShelf() {
    const sh = $('shelf');
    sh.innerHTML = `<div class="shelf-head">酒 单<span class="close" id="shelfClose">✕</span></div>
      <div class="shelf-tip">官方酒单 · 度数为游戏内数据</div>
      <div class="shelf-grid"></div>
      <div class="shelf-foot"><button class="shelf-btn" id="shelfRandom">随便来一杯</button></div>`;
    const grid = sh.querySelector('.shelf-grid');
    A.drinks.forEach(d => {
      const el = document.createElement('div');
      el.className = 'bottle';
      el.dataset.id = d.id;
      const hot = d.alcohol >= 5 ? ' hot' : '';
      const deg = d.alcohol > 0 ? (d.alcohol + ' 度') : (d.alcohol + ' 度');
      el.innerHTML = `<img src="../assets/ui/${d.img || 'glass.png'}" alt=""><div class="bn">${d.zh || d.ja}</div><div class="bd${hot}">${deg}</div>`;
      el.onclick = () => actDrinkBottle(d);
      grid.appendChild(el);
    });
    sh.querySelector('#shelfClose').onclick = closeShelf;
    sh.querySelector('#shelfRandom').onclick = () => { const d = pick(A.drinks); actDrinkBottle(d); };
    A.shelfBuilt = true;
  }

  function openShelf() {
    if (A.cfg ? !A.awake : false) return;
    if (!A.shelfBuilt) buildShelf();
    if (!A.drinks.length) return;
    A.shelfOpen = true;
    const sh = $('shelf');
    sh.classList.add('open');
    sh.style.zoom = A.uiScale || 1;
    positionShelf();
    window.fsd.setFocusable(true);
    clearTimeout(A.shelfTimer);
    A.shelfTimer = setTimeout(closeShelf, 20000);
  }
  function closeShelf() {
    if (!A.shelfOpen) return;
    A.shelfOpen = false;
    $('shelf').classList.remove('open');
    clearTimeout(A.shelfTimer);
    if (A.cfg.noActivate) window.fsd.setFocusable(false);
  }

  async function actDrinkBottle(drink) {
    if (A.mode !== 'idle' || !A.awake) { closeShelf(); return; }
    closeShelf();
    A.mode = 'action';
    clearIdleTimers();
    const tier = drunkTier();
    const fullDrink = Object.keys(A.clips).filter(k => A.clips[k].group === 'drink' && A.clips[k].mode === 'full');
    const inplaceDrink = Object.keys(A.clips).filter(k => A.clips[k].group === 'drink' && A.clips[k].mode === 'inplace');
    let clip = null, cutin = false;
    if (tier === 'A' && inplaceDrink.length && Math.random() < 0.6) {
      clip = pick(inplaceDrink);
    } else if (fullDrink.length) {
      clip = pick(fullDrink); cutin = true;
    } else if (inplaceDrink.length) {
      clip = pick(inplaceDrink);
    }
    const playing = clip ? (cutin ? playCutin(clip) : playClip(clip, { loop: false })) : Promise.resolve(false);
    const voice = pickTierVoice('BATTLE_BOTTLE') || pickVoice(v => v.cat === 'BATTLE');
    if (voice) speak(voice, {});
    const meta = clip ? A.clips[clip] : null;
    const dur = meta ? meta.duration * 1000 : 1800;
    await wait(Math.max(dur + 260, voice ? voice.dur * 1000 + 900 : 0, 1200));
    await playing.catch(() => false);
    // 度数效果
    setDrunk(A.drunk + (drink.alcohol || 0) * 5);
    if (drink.alcohol <= 0) {
      showBubbleText('什么都没写……！达令，这杯是废的哦。', 2800);
    } else if (drink.alcohol >= 7) {
      showBubbleText('……嗯！就是这个。度数九的烈酒，最棒了。', 2600);
    }
    await wait(700);
    if (A.drunk >= 100) await pukeEvent();
    if (A.mode === 'action') {
      A.mode = 'idle';
      await playClip(pick(idlePool()), { loop: true });
      scheduleIdle();
    }
  }

  async function pukeEvent() {
    A.mode = 'action';
    clearIdleTimers();
    stopAudio();
    hideBubble();
    const full = ['PUKE_A_04', 'PUKE_A_06', 'PUKE_A_03'].filter(n => A.clips[n] && A.clips[n].mode === 'full');
    const inplace = ['PUKE_A_03', 'PUKE_A_05'].filter(n => A.clips[n]);
    if (full.length) await playCutin(pick(full));
    else if (inplace.length) await playClip(pick(inplace), { loop: false });
    showBubbleText('おろろろろ……', 2000);
    await wait(2200);
    // 吐魂：黑屏一闪
    document.body.classList.add('flash');
    setDrunk(20);
    window.fsd.cfgSet({ hangover: true });
    await wait(300);
    document.body.classList.remove('flash');
    const v = A.voiceById.get('BAR_F_START000_PHASE000_060') || pickVoice(x => x.cat === 'BAR_F');
    if (v) speak(v, {});
    showBubbleText('……喝吐了会怎样？嘻嘻，只不过是新一轮干杯的开始罢了。', 3600);
    await wait(2800);
  }

  async function hangoverCheck() {
    if (!A.cfg.hangover) return;
    A.cfg.hangover = false;
    window.fsd.cfgSet({ hangover: false });
    setDrunk(Math.min(A.drunk || 25, 40));
    await wait(300);
    A.mode = 'talk';
    clearIdleTimers();
    await ensureTalkableIdle();
    showBubbleText('唔……头好痛……达令，都是你昨晚害的。', 4200);
    A.mode = 'idle';
    scheduleIdle();
  }

""" + anchor
s = s.replace(anchor, new_block)

# 醉酒时待机偶尔摊成饼
rep("""      const pool = idlePool();
      let next = pick(pool);""",
"""      const pool = idlePool();
      let next = pick(pool);
      if (drunkTier() === 'C' && Math.random() < 0.34 && A.clips['STANDBY_A_TYPEC_07']) next = 'STANDBY_A_TYPEC_07';""")

# 醉态视觉 class
rep("""  function setDrunk(v) {
    A.drunk = clamp(Math.round(v), 0, 100);
    updateMeter();
    window.fsd.cfgSet({ drunk: A.drunk });
  }""",
"""  function setDrunk(v) {
    A.drunk = clamp(Math.round(v), 0, 100);
    document.body.classList.toggle('drunk-c', A.drunk >= 75);
    updateMeter();
    window.fsd.cfgSet({ drunk: A.drunk });
  }""")

# boot：加载酒单、检查宿醉、调试钩子
rep("""    A.voices = await window.fsd.assetJson('voices.json');""",
"""    A.voices = await window.fsd.assetJson('voices.json');
    try { A.drinks = await window.fsd.assetJson('drinks.json'); } catch (e) { A.drinks = []; }""")

rep("""    window.__fsdSay = (id) => { const v = A.voiceById.get(id); if (v) actTalk(v); };""",
"""    window.__fsdSay = (id) => { const v = A.voiceById.get(id); if (v) actTalk(v); };
    window.__fsdShelf = () => openShelf();
    window.__fsdDrinkId = (id) => { const d = A.drinks.find(x => x.id === Number(id)); if (d) actDrinkBottle(d); };
    window.__fsdPuke = () => { A.drunk = 100; pukeEvent().then(() => { A.mode = 'idle'; playClip(pick(idlePool()), { loop: true }); scheduleIdle(); }); };""")

rep("""    setTimeout(() => {
      A.mode = 'talk';
      clearIdleTimers();
      ensureTalkableIdle().then(() => actGreet());
    }, 900);""",
"""    setTimeout(() => {
      A.mode = 'talk';
      clearIdleTimers();
      ensureTalkableIdle().then(() => actGreet());
    }, 900);
    setTimeout(() => { hangoverCheck(); }, 5200);""")

open(p, "w", encoding="utf-8").write(s)
print("app.js patched", len(s))
