# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new, n=1):
    global s
    assert s.count(old) >= n, "MISS(%d) %r" % (s.count(old), old[:90])
    s = s.replace(old, new, n)

# ---------- 元素引用 ----------
rep("menu = $('menu'), settings = $('settings'), shelf = $('shelf'), musicPanel = $('musicPanel'), picker = $('picker'),",
    "menu = $('menu'), settings = $('settings'), shelf = $('shelf'), musicPanel = $('musicPanel'), picker = $('picker'),\n        battle = $('battle'), collectionPanel = $('collection'), cgView = $('cgView'),")

# ---------- 布局时更新收藏面板 ----------
rep("    if (A.pickerOpen) positionPicker();",
    "    if (A.pickerOpen) positionPicker();\n    if (A.collectionOpen) positionCollection();")

# ---------- 插入 M3 模块 ----------
MODULE = r"""
  /* ================= 酒桌对决 & 收藏 ================= */
  const B = A.battle = {
    active: false, phase: 'idle', round: 0, coins: 20, playerDrunk: 0, herDrunk: 0,
    startHerDrunk: 0, playerMax: 0, cups: [], hand: [], playerCups: [], herCups: [],
    pendingCard: null, usedCard: false, freeReroll: true, busy: false,
    musicWasPlaying: false, uiBuilt: false, result: null, log: [],
  };
  A.m3 = null;
  A.collection = null;
  A.collectionOpen = false;
  A.colTab = 'ach';
  A.cgOpen = false;

  const COL_DEFAULT = {
    coins: 20, wins: 0, losses: 0, draws: 0, battles: 0, rounds: 0,
    herPukes: 0, playerPukes: 0, cardsUsed: 0, playerDrunkMax: 0, maxCoins: 20,
    spent: 0, drinks: {}, achievements: {}, endings: {}, cg: {},
  };
  const m3path = (rel) => '../assets/m3/' + rel;

  async function ensureM3() {
    if (A.m3) return A.m3;
    const [cards, coin, ach, endings, cg] = await Promise.all([
      window.fsd.assetJson('m3/cards.json'),
      window.fsd.assetJson('m3/coin.json'),
      window.fsd.assetJson('m3/achievements.json'),
      window.fsd.assetJson('m3/endings.json'),
      window.fsd.assetJson('m3/cg.json'),
    ]);
    A.m3 = { cards: cards.cards, coin, ach: ach.achievements, endings: endings.endings, cg: cg.cg };
    return A.m3;
  }

  async function loadCollectionData() {
    if (A.collection) return A.collection;
    let raw = null;
    try { raw = await window.fsd.collectionGet(); } catch (e) { raw = null; }
    A.collection = { ...COL_DEFAULT, ...(raw || {}) };
    A.collection.achievements = (raw && raw.achievements) || {};
    A.collection.endings = (raw && raw.endings) || {};
    A.collection.cg = (raw && raw.cg) || {};
    A.collection.drinks = (raw && raw.drinks) || {};
    return A.collection;
  }
  function saveCollection() { if (A.collection) window.fsd.collectionSet(A.collection); }

  const ACH_COND = {
    TROPHY_01: () => A.collection.battles >= 1,
    TROPHY_02: () => A.collection.herPukes >= 1,
    TROPHY_03: () => A.collection.cardsUsed >= 1,
    TROPHY_04: () => (A.collection.drinks[4] || 0) >= 1,
    TROPHY_05: () => A.collection.wins >= 1,
    TROPHY_06: () => A.collection.playerDrunkMax >= 50,
    TROPHY_07: () => A.collection.losses >= 1,
    TROPHY_08: () => A.collection.losses >= 3,
    TROPHY_09: () => A.collection.playerPukes >= 1,
    TROPHY_10: () => A.collection.rounds >= 5,
    TROPHY_11: () => Object.keys(A.collection.endings).length >= 1,
    TROPHY_12: () => Object.keys(A.collection.endings).length >= 3,
    TROPHY_13: () => Object.keys(A.collection.endings).length >= 6,
    TROPHY_14: () => Object.keys(A.collection.endings).length >= 9,
    TROPHY_24: () => A.collection.draws >= 1,
    TROPHY_25: () => A.collection.playerDrunkMax >= 100,
    TROPHY_26: () => A.collection.playerPukes >= 2,
    TROPHY_27: () => A.collection.battles >= 5,
    TROPHY_28: () => A.collection.rounds >= 20,
    TROPHY_29: () => A.collection.wins >= 5,
    TROPHY_30: () => A.collection.wins >= 10,
    TROPHY_31: () => A.collection.wins >= 15,
    TROPHY_32: () => A.collection.maxCoins >= 50,
    TROPHY_33: () => A.collection.playerDrunkMax >= 90,
    TROPHY_34: () => A.collection.rounds >= 30,
    TROPHY_35: () => A.collection.spent >= 20,
  };
  const DRINK_ACH = {
    15: '路西法苦艾酒', 16: '玛门君度', 17: '阿斯莫德杏仁酒', 18: '利维坦阿夸维特',
    19: '别西卜波本', 20: '撒旦伏特加', 21: '贝尔芬格蜂蜜酒', 22: '地狱生命之水',
    23: '阿斯塔龙舌兰',
  };
  function achDrinkCond(name) {
    return () => {
      const d = A.drinks.find(x => x.zh === name);
      return d ? (A.collection.drinks[d.id] || 0) >= 1 : false;
    };
  }
  Object.keys(DRINK_ACH).forEach(n => { ACH_COND['TROPHY_' + String(n).padStart(2, '0')] = achDrinkCond(DRINK_ACH[n]); });

  function checkAchievements() {
    if (!A.m3 || !A.collection) return [];
    const got = [];
    for (const a of A.m3.ach) {
      if (A.collection.achievements[a.id]) continue;
      const fn = ACH_COND[a.id];
      if (fn && fn()) {
        A.collection.achievements[a.id] = { at: Date.now() };
        got.push(a);
      }
    }
    if (got.length) saveCollection();
    return got;
  }

  function unlockEnding(result) {
    if (!A.m3) return null;
    const c = A.collection;
    let idx = -1;
    if (result === 'win') idx = Math.min(5, Math.max(0, c.wins - 1));
    else if (result === 'lose') idx = 6 + Math.min(4, Math.max(0, c.losses - 1));
    if (idx < 0 || idx >= A.m3.endings.length) return null;
    const e = A.m3.endings[idx];
    if (!c.endings[e.id]) { c.endings[e.id] = { at: Date.now() }; return e; }
    return null;
  }

  function unlockCGProgress() {
    if (!A.m3) return 0;
    const c = A.collection;
    const want = Math.min(A.m3.cg.length, c.wins * 2 + c.battles);
    let n = 0;
    for (let i = 0; i < want; i++) {
      const cg = A.m3.cg[i];
      if (cg && !c.cg[cg.id]) { c.cg[cg.id] = { at: Date.now() }; n++; }
    }
    return n;
  }

  function collectionCounts() {
    const c = A.collection || {};
    return {
      ach: Object.keys(c.achievements || {}).length,
      endings: Object.keys(c.endings || {}).length,
      cg: Object.keys(c.cg || {}).length,
    };
  }

  /* ---------------- 对决 UI ---------------- */
  function buildBattleUI() {
    if (B.uiBuilt) return;
    battle.innerHTML = `<div class="btl-top">
        <span>梵 <b id="btlHerNum">0</b></span>
        <span class="btl-bar"><i id="btlHerBar"></i></span>
        <span>你 <b id="btlMeNum">0</b></span>
        <span class="btl-bar"><i id="btlMeBar"></i></span>
        <span id="btlRound">ROUND 0</span>
        <span>◎ <b id="btlCoins">0</b></span>
        <img id="btlCoinImg" src="" style="height:18px;display:none" alt="">
        <span class="btl-close" id="btlClose">✕</span>
      </div>
      <div class="btl-msg" id="btlMsg">……</div>
      <div class="btl-cups" id="btlCups"></div>
      <div class="btl-hand" id="btlHand"></div>
      <div class="btl-actions" id="btlActions">
        <button class="btl-btn" id="btlReroll">换一组酒</button>
        <button class="btl-btn" id="btlSober">醒酒</button>
        <button class="btl-btn" id="btlQuit">收手</button>
      </div>
      <div class="btl-result" id="btlResult"></div>`;
    B.uiBuilt = true;
    battle.querySelector('#btlClose').onclick = () => closeBattle('forfeit');
    battle.querySelector('#btlQuit').onclick = () => closeBattle('forfeit');
    battle.querySelector('#btlReroll').onclick = () => battleReroll();
    battle.querySelector('#btlSober').onclick = () => battleSober();
    battle.querySelector('#btlCups').addEventListener('click', (e) => {
      const el = e.target.closest('.btl-cup'); if (!el) return;
      onCupClick(Number(el.dataset.i));
    });
    battle.querySelector('#btlHand').addEventListener('click', (e) => {
      const el = e.target.closest('.btl-card'); if (!el) return;
      useCard(Number(el.dataset.i));
    });
  }

  function battleMsg(text) { const el = battle.querySelector('#btlMsg'); if (el) el.textContent = text; }
  function battleLine(text) {
    if (text) say(null, { text, minMs: 2200 });
  }
  function battleVoice(tag) {
    const pool = A.voices.filter(v => v.cat === 'BATTLE' && v.dur < 8);
    if (!pool.length) return;
    say(pick(pool), { minMs: 1800 });
  }

  function updateBattleHud() {
    if (!B.uiBuilt) return;
    battle.querySelector('#btlHerNum').textContent = Math.round(B.herDrunk);
    battle.querySelector('#btlMeNum').textContent = Math.round(B.playerDrunk);
    battle.querySelector('#btlHerBar').style.width = clamp(B.herDrunk, 0, 100) + '%';
    battle.querySelector('#btlMeBar').style.width = clamp(B.playerDrunk, 0, 100) + '%';
    battle.querySelector('#btlRound').textContent = 'ROUND ' + B.round;
    battle.querySelector('#btlCoins').textContent = B.coins;
    battle.querySelector('#btlReroll').textContent = '换一组酒' + (B.freeReroll ? '（免费）' : '（3）');
    battle.querySelector('#btlSober').disabled = B.playerDrunk <= 0;
  }

  function renderCups() {
    const el = battle.querySelector('#btlCups');
    el.innerHTML = B.cups.map((c, i) => {
      const revealed = c.revealed && c.drink;
      const img = revealed ? `../assets/ui/${c.drink.img}` : '../assets/m3/ui/glass_base.png';
      const deg = revealed ? (c.alcohol + '°' + (c.mult > 1 ? ' ×' + c.mult : '')) : '?';
      const cls = ['btl-cup', revealed ? 'revealed' : '', c.taken ? 'picked' : '', c.blocked ? 'disabled' : ''].join(' ');
      return `<div class="${cls}" data-i="${i}"><img src="${img}" alt=""><div class="btl-deg">${deg}</div></div>`;
    }).join('');
  }

  function rankOf(card) {
    const th = card.rank_required_alcohol;
    if (!th || !th.length) return 1;
    let r = 1;
    for (let i = 0; i < th.length; i++) if (B.playerDrunk >= th[i]) r = i + 1;
    return Math.max(1, r);
  }

  function renderHand() {
    const el = battle.querySelector('#btlHand');
    if (!B.hand.length) { el.innerHTML = '<div style="font-size:10px;color:#777;align-self:center">暂无酒诡卡</div>'; return; }
    el.innerHTML = B.hand.map((h, i) => {
      const c = h.card;
      const locked = B.phase !== 'pick' || B.usedCard || B.playerDrunk < (c.required_alcohol || 1);
      return `<div class="btl-card${locked ? ' disabled' : ''}" data-i="${i}" title="${c.name_zh}">
        <img src="${m3path(c.front)}" alt="">
        <div class="btl-cname">${c.name_zh}</div>
      </div>`;
    }).join('');
  }
  function renderBattle() { updateBattleHud(); renderCups(); renderHand(); }

  /* ---------------- 对决逻辑 ---------------- */
  const IMPLEMENTED = new Set(['check', 'double', 'calm', 'bless', 'clock', 'heaven']);
  function drawCard(n) {
    if (!A.m3) return;
    const pool = A.m3.cards.filter(c => c.kind === 'player' && IMPLEMENTED.has(c.slug));
    if (!pool.length) return;
    for (let k = 0; k < n; k++) {
      if (B.hand.length >= 3) break;
      const weights = { check: 60, double: 18, calm: 8, bless: 6, clock: 4, heaven: 4 };
      let total = 0; pool.forEach(c => total += (weights[c.slug] || 1));
      let r = Math.random() * total, card = pool[0];
      for (const c of pool) { r -= (weights[c.slug] || 1); if (r <= 0) { card = c; break; } }
      B.hand.push({ card, rank: rankOf(card), uid: Math.random().toString(36).slice(2) });
    }
    renderHand();
  }
  function consumeCard(idx) {
    const h = B.hand[idx];
    if (!h) return null;
    B.hand.splice(idx, 1);
    B.usedCard = true;
    if (A.collection) { A.collection.cardsUsed = (A.collection.cardsUsed || 0) + 1; }
    renderHand();
    return h;
  }

  function makeCups() {
    const drinks = A.drinks.slice();
    const strong = drinks.filter(d => d.alcohol >= 5);
    const weak = drinks.filter(d => d.alcohol <= 1);
    const r = Math.random();
    const nStrong = r < 0.45 ? 1 : r < 0.90 ? 2 : r < 0.95 ? 0 : 3;
    const picked = [];
    const sp = strong.slice().sort(() => Math.random() - 0.5);
    const wp = weak.slice().sort(() => Math.random() - 0.5);
    for (let i = 0; i < nStrong && sp.length; i++) picked.push(sp[i]);
    while (picked.length < 3 && wp.length) picked.push(wp.pop());
    while (picked.length < 3 && sp.length) picked.push(sp.pop());
    return picked.slice(0, 3).sort(() => Math.random() - 0.5).map((d, i) => ({
      uid: 'c' + i, drink: d, alcohol: d.alcohol, mult: 1, revealed: false, taken: false, blocked: false,
    }));
  }

  function waterDrink() { return A.drinks.find(d => d.alcohol <= 0) || A.drinks[0]; }
  function strongestDrink() { return A.drinks.slice().sort((a, b) => b.alcohol - a.alcohol)[0]; }

  function herChoose() {
    const rem = B.cups.filter(c => !c.taken);
    if (!rem.length) return null;
    const lowFirst = B.herDrunk >= 60;
    const highTempt = B.playerDrunk >= 70 && Math.random() < 0.6;
    rem.sort((a, b) => a.alcohol - b.alcohol);
    let pickCup;
    if (highTempt) pickCup = rem[rem.length - 1];
    else if (lowFirst) pickCup = rem[0];
    else pickCup = rem[Math.floor(Math.random() * rem.length)];
    pickCup.taken = true;
    return pickCup;
  }

  function startRound() {
    if (!B.active || B.phase === 'over') return;
    B.round++;
    B.phase = 'pick';
    B.playerCups = []; B.herCups = [];
    B.pendingCard = null; B.usedCard = false; B.freeReroll = true;
    B.cups = makeCups();
    drawCard(1);
    battleMsg('选一杯吧，达令。');
    if (Math.random() < 0.35) battleVoice('START');
    renderBattle();
  }

  function onCupClick(i) {
    if (!B.active || B.busy) return;
    const cup = B.cups[i];
    if (!cup || cup.taken) return;
    if (B.phase === 'bless') {
      cup.mult = 2; cup.alcohol = cup.alcohol * 2; cup.revealed = true;
      B.phase = 'pick'; B.usedCard = true;
      battleMsg('恶魔放大了它的度数……' + cup.alcohol + ' 度。');
      renderBattle();
      return;
    }
    if (B.phase === 'heaven') {
      cup.revealed = true;
      animateCoin(() => {
        if (Math.random() < 0.5) { cup.drink = waterDrink(); cup.alcohol = cup.drink.alcohol; battleMsg('硬币：骷髅——变成了一杯水。'); }
        else { cup.drink = strongestDrink(); cup.alcohol = cup.drink.alcohol; battleMsg('硬币：恶魔——变成了地狱生命之水！'); }
        B.phase = 'pick'; B.usedCard = true; renderBattle();
      });
      return;
    }
    if (B.phase === 'pick') {
      cup.taken = true; B.playerCups = [cup];
      const her = herChoose();
      if (!her) return;
      B.herCups = [her];
      resolveRound();
      return;
    }
    if (B.phase === 'pick2') {
      if (B.playerCups.length >= 2) return;
      cup.taken = true; B.playerCups.push(cup);
      renderBattle();
      if (B.playerCups.length >= 2) {
        const her = herChoose();
        if (!her) return;
        B.herCups = [her];
        resolveRound();
      } else {
        battleMsg('再选一杯。');
      }
    }
  }

  function animateCoin(done) {
    if (!B.uiBuilt || !A.m3) return done();
    const img = battle.querySelector('#btlCoinImg');
    const frames = (A.m3.coin.flip_frames || []).map(f => m3path(f.file));
    img.style.display = 'inline-block';
    let n = 0;
    const iv = setInterval(() => {
      if (n >= frames.length || !frames.length) {
        clearInterval(iv);
        img.src = m3path(A.m3.coin.files.coin_front);
        setTimeout(() => { img.style.display = 'none'; done(); }, 300);
        return;
      }
      img.src = frames[n++];
    }, 55);
  }

  function useCard(idx) {
    if (!B.active || B.busy || B.phase !== 'pick' || B.usedCard) return;
    const h = B.hand[idx];
    if (!h) return;
    const c = h.card;
    if (B.playerDrunk < (c.required_alcohol || 1)) { battleMsg('醉意还不够，用不了「' + c.name_zh + '」。'); return; }
    const slug = c.slug;
    if (slug === 'check') {
      consumeCard(idx);
      const hidden = B.cups.filter(x => !x.revealed && !x.taken);
      if (hidden.length) { const t = pick(hidden); t.revealed = true; battleMsg('查验：这杯是 ' + (t.drink ? t.drink.zh : '?') + '（' + t.alcohol + ' 度）。'); }
      renderBattle(); return;
    }
    if (slug === 'calm') {
      consumeCard(idx);
      B.playerDrunk = Math.max(0, B.playerDrunk - 10);
      battleMsg('冷静：醉意 -10。');
      renderBattle(); return;
    }
    if (slug === 'double') {
      consumeCard(idx);
      B.phase = 'pick2'; B.playerCups = [];
      battleMsg('双杯双饮：选两杯。');
      renderBattle(); return;
    }
    if (slug === 'bless') {
      consumeCard(idx);
      B.phase = 'bless'; B.pendingCard = c;
      battleMsg('恶魔的祝福：选一杯，度数会翻倍。');
      renderBattle(); return;
    }
    if (slug === 'heaven') {
      consumeCard(idx);
      B.phase = 'heaven'; B.pendingCard = c;
      battleMsg('天堂地狱：选一杯，然后抛硬币。');
      renderBattle(); return;
    }
    if (slug === 'clock') {
      consumeCard(idx);
      if (Math.random() < 0.5) {
        battleMsg('错乱之钟：梵陷入错乱，喝下两杯！');
        const rem = B.cups.filter(x => !x.taken);
        B.herCups = rem.slice(0, 2); B.herCups.forEach(x => { x.taken = true; });
        const left = B.cups.filter(x => !x.taken);
        B.playerCups = left.slice(0, 1); B.playerCups.forEach(x => { x.taken = true; });
        resolveRound();
      } else {
        battleMsg('错乱之钟……失败了。');
        renderBattle();
      }
    }
  }

  function recordDrink(cup, who) {
    if (!A.collection || !cup.drink) return;
    if (who === 'player') A.collection.drinks[cup.drink.id] = (A.collection.drinks[cup.drink.id] || 0) + 1;
    if (cup.drink.id === 4) A.collection.drinks[4] = (A.collection.drinks[4] || 0) + 1;
  }

  function resolveRound() {
    if (B.busy || B.phase === 'over') return;
    B.busy = true; B.phase = 'resolve';
    B.cups.forEach(c => c.revealed = true);
    const sum = (cups) => cups.reduce((s, c) => s + Math.round(c.alcohol * 5), 0);
    const pGain = sum(B.playerCups), hGain = sum(B.herCups);
    const spent = B.playerCups.concat(B.herCups);
    spent.forEach(c => recordDrink(c, 'player'));
    B.playerDrunk = clamp(B.playerDrunk + pGain, 0, 200);
    B.herDrunk = clamp(B.herDrunk + hGain, 0, 200);
    B.playerMax = Math.max(B.playerMax, B.playerDrunk);
    if (A.collection) A.collection.playerDrunkMax = Math.max(A.collection.playerDrunkMax, B.playerDrunk);
    setDrunk(Math.min(100, B.herDrunk));
    const strongCount = spent.filter(c => c.alcohol >= 5).length;
    const gain = 2 + strongCount * 2 + (B.round >= 5 ? 2 : 0);
    B.coins += gain;
    if (A.collection) { A.collection.maxCoins = Math.max(A.collection.maxCoins, B.coins); A.collection.coins = B.coins; }
    battleMsg('干杯——你 +' + pGain + '，梵 +' + hGain + '。硬币 +' + gain);
    renderBattle();
    if (Math.random() < 0.4) battleVoice('DRINK');
    setTimeout(() => {
      if (!B.active) return;
      if (B.playerDrunk >= 100 && B.herDrunk >= 100) {
        battleMsg('同时醉倒……这场不算，重来！');
        setTimeout(() => {
          if (!B.active) return;
          B.playerDrunk = 0; B.herDrunk = B.startHerDrunk;
          B.hand = []; B.round = 0; B.busy = false; B.phase = 'pick';
          startRound();
        }, 1400);
        return;
      }
      if (B.herDrunk >= 100) return endBattle('win');
      if (B.playerDrunk >= 100) return endBattle('lose');
      B.busy = false; B.phase = 'pick'; drawCard(1);
      setTimeout(() => { if (B.active && B.phase === 'pick') startRound(); }, 700);
    }, 1400);
  }

  function battleReroll() {
    if (!B.active || B.busy || B.phase !== 'pick') return;
    const cost = B.freeReroll ? 0 : 3;
    if (B.coins < cost) { battleMsg('硬币不够了……'); return; }
    B.coins -= cost;
    if (A.collection && cost > 0) A.collection.spent = (A.collection.spent || 0) + cost;
    B.freeReroll = false;
    B.cups = makeCups();
    battleMsg('换了一组酒。');
    renderBattle();
  }
  function battleSober() {
    if (!B.active || B.busy || B.phase !== 'pick') return;
    if (B.coins < 10 || B.playerDrunk <= 0) { battleMsg('硬币不够，或者你还没醉。'); return; }
    B.coins -= 10;
    if (A.collection) A.collection.spent = (A.collection.spent || 0) + 10;
    B.playerDrunk = Math.max(0, B.playerDrunk - 20);
    battleMsg('醒酒：醉意 -20。');
    renderBattle();
  }

  function endBattle(result) {
    if (!B.active) return;
    B.phase = 'over'; B.busy = true; B.result = result;
    const c = A.collection;
    c.battles++; c.rounds += B.round;
    if (result === 'win') { c.wins++; c.herPukes++; }
    else if (result === 'lose') { c.losses++; c.playerPukes++; }
    else c.draws++;
    c.coins = B.coins;
    const ending = unlockEnding(result);
    const newCg = unlockCGProgress();
    const gotAch = checkAchievements();
    saveCollection();
    battleVoice(result === 'win' ? 'WIN' : 'LOSE');
    renderBattleResult(result, ending, newCg, gotAch);
  }

  function renderBattleResult(result, ending, newCg, gotAch) {
    const el = battle.querySelector('#btlResult');
    const title = result === 'win' ? '你赢了' : result === 'lose' ? '你输了' : '平局';
    const subs = [];
    if (ending) subs.push('解锁结局：「' + ending.name_zh + '」');
    if (newCg) subs.push('解锁 CG +' + newCg);
    if (gotAch && gotAch.length) subs.push('成就解锁：' + gotAch.map(a => a.name_zh).join('、'));
    el.innerHTML = `<div class="btl-r-title">${title}</div>
      <div class="btl-r-sub">${subs.join('<br>') || '再陪她喝一轮？'}</div>
      <div class="btl-r-btns">
        <button class="btl-btn" id="btlAgain">再来一局</button>
        <button class="btl-btn" id="btlStop">收手</button>
        <button class="btl-btn" id="btlGallery">收藏</button>
      </div>`;
    el.classList.add('show');
    el.querySelector('#btlAgain').onclick = () => {
      el.classList.remove('show');
      B.result = null;
      if (result === 'win') setDrunk(20);
      B.playerDrunk = 0; B.herDrunk = A.drunk; B.startHerDrunk = A.drunk;
      B.hand = []; B.round = 0; B.busy = false; B.phase = 'pick';
      startRound();
    };
    el.querySelector('#btlStop').onclick = () => closeBattle(result);
    el.querySelector('#btlGallery').onclick = () => { closeBattle(result, true); openCollection(); };
  }

  async function openBattle() {
    if (B.active) { return; }
    try { await ensureM3(); await loadCollectionData(); } catch (e) { console.error('battle data', e); return; }
    closeShelf(); closeMusicPanel(); closeSettings(); closePicker(); closeCollection(); closeMenu();
    B.uiBuilt = false; buildBattleUI();
    B.active = true; A.battleActive = true;
    B.phase = 'pick'; B.round = 0; B.coins = A.collection.coins;
    B.playerDrunk = 0; B.musicWasPlaying = A.music.playing;
    pauseMusic();
    B.herDrunk = A.drunk; B.startHerDrunk = A.drunk;
    B.hand = []; B.playerCups = []; B.herCups = []; B.result = null; B.busy = false;
    battle.classList.add('open');
    battleMsg('来吧，达令。今晚谁先醉倒呢？');
    battleVoice('START');
    interrupt();
    A.mode = 'idle';
    await switchClip(pick(idleCandidates()), { loop: true, fade: 220 });
    scheduleIdle();
    drawCard(1);
    setTimeout(() => { if (B.active) startRound(); }, 700);
  }

  function closeBattle(reason, silent) {
    if (!B.active) return;
    const result = B.result;
    B.active = false; A.battleActive = false; B.phase = 'idle'; B.busy = false;
    battle.classList.remove('open');
    const el = battle.querySelector('#btlResult'); if (el) el.classList.remove('show');
    if (A.collection) { A.collection.coins = B.coins; saveCollection(); }
    if (B.musicWasPlaying) resumeMusic();
    A.mode = 'idle';
    if (silent) return;
    if (result === 'win') {
      interrupt(); A.mode = 'action';
      const seq = A.actionSeq;
      pukeEvent(seq).then(() => { if (seq === A.actionSeq) resumeIdleOrDance(); });
    } else if (result === 'lose') {
      say(null, { text: '嘻嘻……达令，你输了哦。下次我会温柔一点的。', minMs: 3200 });
      resumeIdleOrDance();
    } else {
      resumeIdleOrDance();
    }
  }

  /* ---------------- 收藏 ---------------- */
  function positionCollection() {
    if (!A.layout) return;
    const r = collectionPanel.getBoundingClientRect();
    const w = r.width || 430, h = r.height || 460;
    collectionPanel.style.left = clamp(Math.round((A.layout.winW - w) / 2), 6, A.layout.winW - w - 6) + 'px';
    collectionPanel.style.top = clamp(Math.round(A.layout.topSpace * 0.06), 6, Math.max(6, A.layout.winH - h - 6)) + 'px';
  }
  async function openCollection() {
    try { await ensureM3(); await loadCollectionData(); } catch (e) { return; }
    closeShelf(); closeMusicPanel(); closeSettings(); closePicker(); closeMenu();
    A.collectionOpen = true;
    collectionPanel.classList.add('open');
    collectionPanel.style.zoom = A.uiScale;
    renderCollection();
    positionCollection();
    window.fsd.setFocusable(true);
  }
  function closeCollection() {
    if (!A.collectionOpen) return;
    A.collectionOpen = false;
    collectionPanel.classList.remove('open');
    if (A.cfg.noActivate && !A.settingsOpen && !A.shelfOpen && !A.musicOpen && !A.pickerOpen) window.fsd.setFocusable(false);
  }
  function renderCollection() {
    const c = A.collection, cnt = collectionCounts();
    const tabs = [['ach', '成就', cnt.ach + '/' + A.m3.ach.length], ['end', '结局', cnt.endings + '/' + A.m3.endings.length], ['cg', 'CG', cnt.cg + '/' + A.m3.cg.length]];
    let html = `<div class="cl-head">收 藏<span class="close" id="clClose">✕</span></div>
      <div class="cl-stats">硬币 ${c.coins} · 战绩 ${c.wins}胜 ${c.losses}负 ${c.draws}平 · 对决 ${c.battles} 场</div>
      <div class="cl-tabs">${tabs.map(t => `<span class="cl-tab${A.colTab === t[0] ? ' on' : ''}" data-tab="${t[0]}">${t[1]} ${t[2]}</span>`).join('')}</div>
      <div class="cl-grid" id="clGrid"></div>`;
    collectionPanel.innerHTML = html;
    collectionPanel.querySelector('#clClose').onclick = closeCollection;
    collectionPanel.querySelectorAll('.cl-tab').forEach(el => {
      el.onclick = () => { A.colTab = el.dataset.tab; renderCollection(); };
    });
    const grid = collectionPanel.querySelector('#clGrid');
    if (A.colTab === 'ach') {
      grid.innerHTML = A.m3.ach.map(a => {
        const got = !!c.achievements[a.id];
        return `<div class="cl-item${got ? '' : ' locked'}" title="${got ? (a.desc_zh || '') : '未解锁'}">
          <img src="${m3path(a.icon)}" alt=""><div class="cl-name">${got ? a.name_zh : '？？？'}</div></div>`;
      }).join('');
    } else if (A.colTab === 'end') {
      grid.innerHTML = A.m3.endings.map(e => {
        const got = !!c.endings[e.id];
        return `<div class="cl-item${got ? '' : ' locked'}" title="${got ? (e.quote_zh || '') : '未解锁'}">
          <img src="${m3path(e.image)}" alt=""><div class="cl-name">${got ? e.name_zh : '？？？'}</div></div>`;
      }).join('');
    } else {
      grid.innerHTML = A.m3.cg.map(cg => {
        const got = !!c.cg[cg.id];
        return `<div class="cl-item cg${got ? '' : ' locked'}" data-cg="${got ? cg.id : ''}" title="${got ? (cg.title_zh || '') : '未解锁'}">
          <img src="${m3path(cg.file)}" alt=""><div class="cl-name">${got ? cg.title_zh : '？？？'}</div></div>`;
      }).join('');
      grid.querySelectorAll('.cl-item.cg').forEach(el => {
        const id = el.dataset.cg;
        if (id) el.onclick = () => openCgView(id);
      });
    }
  }
  function openCgView(id) {
    const cg = A.m3.cg.find(x => x.id === id);
    if (!cg) return;
    cgView.innerHTML = `<div class="cgv-box"><span class="cgv-close" id="cgvClose">✕</span>
      <img src="${m3path(cg.file)}" alt=""><div class="cgv-title">${cg.title_zh} · ${cg.desc_zh || ''}</div></div>`;
    cgView.classList.add('open');
    A.cgOpen = true;
    cgView.querySelector('#cgvClose').onclick = closeCgView;
    cgView.onclick = (e) => { if (e.target === cgView) closeCgView(); };
  }
  function closeCgView() { A.cgOpen = false; cgView.classList.remove('open'); }

"""
anchor = "  /* ================= 交互列表 ================= */"
assert anchor in s
s = s.replace(anchor, MODULE + anchor)

# ---------- 菜单项与点击 ----------
rep("    { id: 'voices', label: '台词', sub: '›' },",
    "    { id: 'voices', label: '台词', sub: '›' },\n    { id: 'battle', label: '酒桌对决', sub: '›' },\n    { id: 'collection', label: '收藏', sub: '›' },")
rep("    else if (id === 'voices') openPicker('voices');",
    "    else if (id === 'voices') openPicker('voices');\n    else if (id === 'battle') openBattle();\n    else if (id === 'collection') openCollection();")

# ---------- 命中/交互 ----------
rep("    if (A.pickerOpen && inRect(picker, x, y)) return true;",
    "    if (A.pickerOpen && inRect(picker, x, y)) return true;\n    if (A.collectionOpen && inRect(collectionPanel, x, y)) return true;\n    if (A.cgOpen) return true;\n    if (A.battleActive && inRect(battle, x, y)) return true;")
rep("        inRect(picker, pos.x, pos.y) || inRect(musicBar, pos.x, pos.y);",
    "        inRect(picker, pos.x, pos.y) || inRect(musicBar, pos.x, pos.y) ||\n        inRect(battle, pos.x, pos.y) || inRect(collectionPanel, pos.x, pos.y) || inRect(cgView, pos.x, pos.y);")
rep("      if (e.target.closest('#menu, #settings, #shelf, #musicPanel, #picker, #musicBar')) return;",
    "      if (e.target.closest('#menu, #settings, #shelf, #musicPanel, #picker, #musicBar, #battle, #collection, #cgView')) return;\n      if (A.battleActive || A.collectionOpen || A.cgOpen) return;")
rep("""    window.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      markInteraction();""",
"""    window.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      markInteraction();
      if (A.cgOpen) { closeCgView(); return; }
      if (A.battleActive) return;""")
rep("        else if (A.pickerOpen) closePicker();",
    "        else if (A.pickerOpen) closePicker();\n        else if (A.cgOpen) closeCgView();\n        else if (A.collectionOpen) closeCollection();\n        else if (A.battleActive) closeBattle('forfeit');")

# 自动说话别在对决时插嘴
rep("  function autonomyAct() {\n    if (!A.awake || A.paused) return;\n    if (A.mode !== 'idle') return;",
    "  function autonomyAct() {\n    if (!A.awake || A.paused) return;\n    if (A.battleActive || A.collectionOpen || A.cgOpen) return;\n    if (A.mode !== 'idle') return;")

# 收起时先结束对决
rep("    if (A.pendingHideFlow) return;\n    A.pendingHideFlow = { kind, startedAt: Date.now() };",
    "    if (A.pendingHideFlow) return;\n    if (A.battleActive) closeBattle('forfeit');\n    A.pendingHideFlow = { kind, startedAt: Date.now() };")

# 打开设置时结束对决
rep("  function openSettings() {\n    if (!settingsBuilt) buildSettings();\n    closeShelf(); closeMusicPanel(); closePicker();",
    "  function openSettings() {\n    if (!settingsBuilt) buildSettings();\n    if (A.battleActive) closeBattle('forfeit', true);\n    closeShelf(); closeMusicPanel(); closePicker();")

# 状态 & 调试钩子
rep("      pickerOpen: !!A.pickerOpen, pickerMode: A.pickerMode || '',",
    "      pickerOpen: !!A.pickerOpen, pickerMode: A.pickerMode || '',\n      battleActive: !!A.battleActive, battlePhase: B && B.phase, battleRound: B && B.round,\n      collectionOpen: !!A.collectionOpen, cgOpen: !!A.cgOpen,")
rep("    window.__fsdPicker = (mode) => openPicker(mode || 'actions');",
    "    window.__fsdPicker = (mode) => openPicker(mode || 'actions');\n    window.__fsdBattle = () => openBattle();\n    window.__fsdBattlePick = (i) => { onCupClick(Number(i)); };\n    window.__fsdBattleState = () => JSON.stringify({ active: B.active, phase: B.phase, round: B.round, coins: B.coins, me: Math.round(B.playerDrunk), her: Math.round(B.herDrunk), cups: B.cups.map(c => ({ a: c.alcohol, t: c.taken, r: c.revealed })), hand: B.hand.map(h => h.card.slug) });\n    window.__fsdBattleEnd = (r) => { if (B.active) endBattle(r || 'win'); };\n    window.__fsdCollection = () => openCollection();")

open(p, "w", encoding="utf-8").write(s)
print("M3 module inserted; len", len(s))
