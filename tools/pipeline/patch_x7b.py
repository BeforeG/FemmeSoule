# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new, n=1):
    global s
    assert s.count(old) >= n, "MISS " + old[:90]
    s = s.replace(old, new, n)

# ---------- openBattle 初始化 ----------
rep("""    if (A.drunk >= 95) setDrunk(20);
    B.phase = 'pick'; B.round = 0; B.coins = A.collection.coins;
    B.playerDrunk = 0;
    B.prevMusic = { playing: A.music.playing, idx: A.music.idx, manual: A.music.manualActive };
    pauseMusic();
    B.herDrunk = A.drunk; B.startHerDrunk = A.drunk;
    B.hand = []; B.playerCups = []; B.herCups = []; B.result = null; B.busy = false;
    B.herCupsDrunk = 0; B.rulesTriggered = 0; B.rule = null; B.playerMaxPenalty = 0; B.cardTax = 0; B.noCards = false; B.herThreshold = 100;""",
"""    if (A.drunk >= 95) setDrunk(20);
    B.level = battleLevel();
    const lv = B.level || {};
    B.herMax = lv.her_max || 100;
    B.playerLimit = lv.player_max || 100;
    B.herThreshold = B.herMax;
    B.phase = 'pick'; B.round = 0; B.coins = A.collection.coins;
    B.playerDrunk = 0;
    B.prevMusic = { playing: A.music.playing, idx: A.music.idx, manual: A.music.manualActive };
    pauseMusic();
    const startH = clamp(Math.round((lv.her_start_drunk || 0) + A.drunk * 0.15), 0, Math.floor(B.herMax * 0.4));
    B.herDrunk = startH; B.startHerDrunk = startH;
    B.hand = []; B.playerCups = []; B.herCups = []; B.result = null; B.busy = false;
    B.herCupsDrunk = 0; B.rulesTriggered = 0; B.tp = 0; B.rule = null; B.playerMaxPenalty = 0; B.cardTax = 0; B.noCards = false;
    B.statuses = []; B.flags = {}; B.extra = {}; B.soulsBought = [];
    B.handLimit = 3; B.freeRerolls = lv.reroll_free_per_round || 1; B.rerollMax = lv.reroll_max_per_round || 3;
    B.rerollCost = lv.reroll_cost || 3; B.soberCost = lv.sober_cost || 10; B.soberAmount = lv.sober_amount || 16; B.peekCost = lv.peek_cost || 2;
    B.bgmTier = -1; B.pendingMult = 2;""")

# ---------- startRound ----------
rep("""    B.pendingCard = null; B.usedCard = false; B.freeReroll = true;
    B.noCards = false; B.cardTax = 0; B.playerMaxPenalty = 0;
    B.cups = makeCups();""",
"""    B.pendingCard = null; B.usedCard = false;
    B.freeReroll = (B.freeRerolls || 0) > 0;
    B.rerollUsed = 0;
    B.noCards = false; B.cardTax = 0; B.flags = {};
    B.cups = makeCups();""")

rep("""    drawCard(1);
    const turnText = flowText('turn_start');
    battleMsg((turnText || '第 {round} 回合，选一杯吧。').replace('{round}', B.round));""",
"""    drawCard(1);
    const turnText = flowText('turn_start');
    battleMsg((turnText || '第 {round} 回合，选一杯吧。').replace('{round}', B.round) + '（' + ((B.level && B.level.name_zh) || '新手') + '）');""")

# ---------- drawCard ----------
rep("""  const IMPLEMENTED = new Set(['check', 'double', 'calm', 'bless', 'clock', 'heaven']);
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
  }""",
"""  function drawCard(n) {
    if (!A.m3) return;
    let pool = balanceSkills();
    if (!pool.length) return;
    const limit = B.handLimit || 3;
    for (let k = 0; k < n; k++) {
      if (B.hand.length >= limit) break;
      const eligible = pool.filter(c => B.playerDrunk >= (c.required_alcohol || 0) || c.id === '0009');
      const use = eligible.length ? eligible : pool;
      let total = 0; use.forEach(c => total += (c.draw_rate || 6));
      let r = Math.random() * total, card = use[0];
      for (const c of use) { r -= (c.draw_rate || 6); if (r <= 0) { card = c; break; } }
      const adapted = adaptSkillCard(card);
      B.hand.push({ card: adapted, rank: adapted.rank, uid: Math.random().toString(36).slice(2) });
    }
    renderHand();
  }""")

# ---------- useCard 分派：在 const slug 前插入 effect_type 分派 ----------
rep("""    const slug = c.slug;
    if (slug === 'check') {""",
"""    const eff = c.effect_type || '';
    if (eff && eff !== 'check_glass') {
      if (eff === 'drink_two_glasses') {
        consumeCard(idx); B.phase = 'pick2'; B.playerCups = [];
        battleMsg('双杯双饮：选两杯。'); renderBattle(); return;
      }
      if (eff === 'reduce_own_drunk_and_max') {
        consumeCard(idx);
        const p = c.params || {};
        B.playerDrunk = Math.max(0, B.playerDrunk + (p.drunk_delta || -8));
        B.playerMaxPenalty += Math.abs(p.max_delta || 1);
        battleMsg('冷静：醉意 ' + (p.drunk_delta || -8) + '，本局醉意上限 -' + Math.abs(p.max_delta || 1) + '。');
        renderBattle(); return;
      }
      if (eff === 'multiply_glass_degree') {
        consumeCard(idx); B.phase = 'bless'; B.pendingCard = c; B.pendingMult = (c.params && c.params.multiply) || 2;
        battleMsg('恶魔的祝福：选一杯，度数 ×' + B.pendingMult + '。'); renderBattle(); return;
      }
      if (eff === 'her_drinks_two') {
        consumeCard(idx);
        const p = c.params || {};
        if (Math.random() * 100 < (p.success_percent || 50)) {
          const rem = B.cups.filter(x => !x.taken);
          B.herCups = rem.slice(0, p.her_drinks || 2);
          B.herCups.forEach(x => { x.taken = true; });
          battleMsg('错乱之钟：梵喝下 ' + B.herCups.length + ' 杯！');
          if (B.cups.filter(x => !x.taken).length) { B.phase = 'pick'; B.playerCups = []; }
          else resolveRound();
        } else { battleMsg('错乱之钟……梵没有上当。'); }
        renderBattle(); return;
      }
      if (eff === 'break_glass_and_skip') {
        consumeCard(idx);
        const rem = B.cups.filter(x => !x.taken && !x.blocked);
        if (rem.length) { const c2 = pick(rem); c2.blocked = true; }
        B.flags.skipPlayerDrink = true;
        battleMsg('碎杯破局：碎掉一杯，这回合你跳过饮酒。');
        renderBattle(); return;
      }
      if (eff === 'draw_status_by_glass_count') {
        consumeCard(idx);
        const n = 1 + (Math.random() < 0.35 ? 1 : 0);
        for (let i = 0; i < n; i++) {
          const off = -(5 * (1 + Math.floor(Math.random() * 3)));
          pushStatus('恶魔之肝 ' + (off <= -15 ? 'Lv.3' : off <= -10 ? 'Lv.2' : 'Lv.1'), off, 2);
        }
        battleMsg('兴奋剂：获得 ' + n + ' 层「恶魔之肝」，接下来 2 回合每次饮酒醉意减少。');
        renderBattle(); return;
      }
      if (eff === 'coinflip_glass_change') {
        consumeCard(idx);
        const rem = B.cups.filter(x => !x.revealed);
        const target = rem.length ? pick(rem) : null;
        if (!target) { battleMsg('没有可翻的酒杯了。'); return; }
        target.revealed = true;
        animateCoin(() => {
          if (Math.random() < 0.5) { target.drink = waterDrink(); target.alcohol = target.drink.alcohol; battleMsg('硬币：骷髅——变成水。'); }
          else { target.drink = strongestDrink(); target.alcohol = target.drink.alcohol; battleMsg('硬币：恶魔——变成地狱生命之水！'); }
          renderBattle();
        });
        return;
      }
      if (eff === 'transfer_delta_and_clear') {
        consumeCard(idx);
        B.flags.transferNext = true; B.flags.clearHandNext = true;
        battleMsg('呕吐之吻：下一回合你的醉意会转移给她，手牌随后清空。');
        renderBattle(); return;
      }
      if (eff === 'randomize_hand') {
        consumeCard(idx);
        B.hand = [];
        drawCard(3);
        const p = c.params || {};
        if (Math.random() * 100 < (p.extra_draw_chance || 0)) drawCard(1);
        battleMsg('重置一饮：手牌重新发过。');
        renderBattle(); return;
      }
    }
    const slug = c.slug;
    if (slug === 'check') {""")

# bless 使用 pendingMult
rep("      cup.mult = 2; cup.alcohol = cup.alcohol * 2; cup.revealed = true;",
    "      cup.mult = B.pendingMult || 2; cup.alcohol = cup.alcohol * (B.pendingMult || 2); cup.revealed = true;")

# ---------- resolveRound 替换 ----------
start = s.index("  function resolveRound() {")
end = s.index("  function battleReroll() {")
new_resolve = r'''  function resolveRound() {
    if (B.busy || B.phase === 'over') return;
    B.busy = true; B.phase = 'resolve';
    B.cups.forEach(c => c.revealed = true);
    const lv = B.level || {};
    const scale = lv.gain_scale || 1;
    const ruleMult = B.rule ? (B.rule.id === 2 ? 3 : B.rule.id === 1 ? 2 : 1) : 1;
    const sum = (cups) => cups.reduce((t, c) => t + Math.round(c.alcohol * 5 * scale * ruleMult), 0);
    let pGain = sum(B.playerCups) + statusOffset();
    if (B.flags.skipPlayerDrink) pGain = 0;
    let hGainRaw = sum(B.herCups);
    if (B.rule && (B.rule.effect_type === 'her_drink_reduces' || B.rule.id === 13)) hGainRaw = Math.round(hGainRaw * 0.5);
    let hGain = hGainRaw;
    if (B.flags.transferNext) { hGain += pGain; pGain = 0; B.flags.transferNext = false; }
    B.lastPlayerGain = pGain;

    const spent = B.playerCups.concat(B.herCups);
    spent.forEach(c => recordDrink(c, 'player'));
    B.herCupsDrunk += B.herCups.length;
    B.tp += B.herCups.reduce((t, c) => {
      const meta = drinkMeta(c.drink);
      return t + ((meta && meta.tp) || 1);
    }, 0) * (B.rule && (B.rule.id === 1 || B.rule.id === 2) ? ruleMult : 1);
    B.playerDrunk = clamp(B.playerDrunk + pGain, 0, 300);
    B.herDrunk = clamp(B.herDrunk + hGain, 0, 300);
    B.playerMax = Math.max(B.playerMax, B.playerDrunk);
    if (A.collection) A.collection.playerDrunkMax = Math.max(A.collection.playerDrunkMax, B.playerDrunk);
    setDrunk(clamp(Math.round(B.herDrunk / Math.max(1, B.herMax) * 100), 0, 100));

    const strongCount = spent.filter(c => c.alcohol >= 5).length;
    const sameType = new Set(spent.map(c => c.alcohol >= 5 ? 'strong' : c.alcohol <= 1 ? 'weak' : 'mid')).size < 3 ? 1 : 0;
    const special = spent.some(c => { const m = drinkMeta(c.drink); return m && m.special; }) ? 1 : 0;
    const challenge = lv.challenge_bonus || 0;
    const gain = Math.round((1 + sameType + special + challenge) * ruleMult);
    B.coins += gain;
    if (A.collection) { A.collection.maxCoins = Math.max(A.collection.maxCoins, B.coins); A.collection.coins = B.coins; }
    popStatuses();
    if (B.flags.clearHandNext) { B.hand = []; B.flags.clearHandNext = false; }
    battleMsg((flowText('drink_both') || '干杯——') + ' 你 +' + pGain + '，梵 +' + hGain + '。硬币 +' + gain);
    { const a = flowAction('drink_high') || flowAction('cheers'); if (a) playBattleAction(a); else battleDrinkAction(); }
    { const v = hGain >= 25 ? flowVoice('drink_high') : (hGain <= 0 ? flowVoice('drink_low') : flowVoice('cheers'));
      if (v) say(v, { minMs: 1400 }); }
    renderBattle();
    if (Math.random() < 0.35) battleVoice('pick');
    if (hGain >= 25) battleVoice('high');
    else if (hGain <= 0) battleVoice('low');
    const playerLimit = (B.playerLimit || 100) + (B.playerMaxPenalty || 0);
    setTimeout(() => {
      if (!B.active) return;
      const herDown = B.herDrunk >= B.herThreshold;
      const meDown = B.playerDrunk >= playerLimit;
      if (meDown || herDown) {
        if (meDown && herDown) {
          battleMsg('同时醉倒……平局，同一场重来！');
          B.coins += 5;
          if (A.collection) A.collection.coins = B.coins;
          { const v = flowVoice('draw'); if (v) say(v, { minMs: 2000 }); else battleVoice('draw'); }
          { const a = flowAction('draw') || 'STANDBY_A_TYPEA_03'; switchClip(a, { loop: true, fade: 200 }); }
          setTimeout(() => {
            if (!B.active) return;
            B.playerDrunk = 0; B.herDrunk = B.startHerDrunk; B.tp = 0;
            B.hand = []; B.round = 0; B.busy = false; B.phase = 'pick';
            startRound();
          }, 1500);
          return;
        }
        if (herDown) return endBattle('win');
        return endBattle('lose');
      }
      if (B.round >= 8) {
        const pr = B.playerDrunk / Math.max(1, playerLimit), hr = B.herDrunk / Math.max(1, B.herThreshold);
        return endBattle(hr >= pr ? 'win' : 'lose');
      }
      B.busy = false; B.phase = 'pick'; drawCard(1);
      const needRule = B.tp >= ((lv.fam_rule_tp || 3)) && B.tp - (B.lastRuleTp || 0) >= (lv.fam_rule_tp || 3) && B.rulesTriggered < 12;
      if (needRule && B.active) {
        B.rulesTriggered++; B.lastRuleTp = B.tp;
        setTimeout(() => { if (B.active) famRuleCutIn(); }, 500);
        setTimeout(() => { if (B.active && B.phase === 'pick') startRound(); }, 5000);
      } else {
        setTimeout(() => { if (B.active && B.phase === 'pick') startRound(); }, 650);
      }
    }, 1200);
  }

'''
s = s[:start] + new_resolve + s[end:]

open(p, "w", encoding="utf-8").write(s)
print("battle balance core patched")
