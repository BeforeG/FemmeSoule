# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new, n=1):
    global s
    assert s.count(old) >= n, "MISS " + old[:80]
    s = s.replace(old, new, n)

# flow helpers 插在 battleVoice 附近
rep("  function battleVoice(tag) {",
'''  function flowEvt(name) {
    const f = A.m3 && A.m3.flow;
    return f && f.events ? f.events[name] : null;
  }
  function flowAction(name) {
    const e = flowEvt(name);
    const pool = ((e && e.actions) || []).filter(k => A.clips[k]);
    return pool.length ? pick(pool) : null;
  }
  function flowVoice(name) {
    const e = flowEvt(name);
    const pool = ((e && e.voice_candidates) || []).map(id => A.voiceById.get(id)).filter(Boolean);
    return pool.length ? pick(pool) : null;
  }
  function flowText(name) {
    const f = A.m3 && A.m3.flow;
    const arr = f && f.ui_copy && f.ui_copy[name] && f.ui_copy[name].zh;
    return (arr && arr.length) ? pick(arr) : null;
  }
  function battleUiText(name, fallback) {
    const t = flowText(name);
    if (t) battleMsg(t);
    else if (fallback) battleMsg(fallback);
  }

  function battleVoice(tag) {''')

# 开局：用 flow 的 start action/voice/copy
rep("    battleMsg('来吧，达令。今晚谁先醉倒呢？');\n    battleVoice('start');",
    "    battleMsg(flowText('start') || '来吧，达令。今晚谁先醉倒呢？');\n    { const v = flowVoice('start'); if (v) say(v, { minMs: 1800 }); else battleVoice('start'); }")
rep("""      const intro = ['SUGGEST_A_TYPEA', 'CHEERS_A_TYPEA', 'BOW_A'].filter(k => A.clips[k] && inplace(k));
      if (intro.length) playBattleAction(pick(intro));""",
"""      const intro = flowAction('start') || pick(['SUGGEST_A_TYPEA', 'CHEERS_A_TYPEA', 'BOW_A'].filter(k => A.clips[k] && inplace(k)));
      if (intro) playBattleAction(intro);""")

# 回合开始：flow copy + 选瓶动作/语音
rep("""    battleMsg('选一杯吧，达令。');
    if (Math.random() < 0.35) battleVoice('start');
    if (Math.random() < 0.45) battlePickAction();""",
"""    const turnText = flowText('turn_start');
    battleMsg((turnText || '第 {round} 回合，选一杯吧。').replace('{round}', B.round));
    if (Math.random() < 0.45) { const v = flowVoice('bottle_wait_select'); if (v) say(v, { minMs: 1800 }); else battleVoice('start'); }
    if (Math.random() < 0.55) {
      const a = flowAction('bottle_wait_select');
      if (a) playBattleAction(a); else battlePickAction();
    }""")

# 玩家选杯：确认动作/语音 + 提示
rep("""    if (B.phase === 'pick') {
      cup.taken = true; B.playerCups = [cup];
      const her = herChoose();""",
"""    if (B.phase === 'pick') {
      cup.taken = true; B.playerCups = [cup];
      { const a = flowAction('bottle_confirm'); if (a) playBattleAction(a); }
      { const v = flowVoice('bottle_confirm'); if (v) say(v, { minMs: 1400 }); }
      battleUiText('confirm', null);
      const her = herChoose();""")

# 结算：干杯/高/低音效动作 + 文案
rep("""    battleMsg('干杯——你 +' + pGain + '，梵 +' + herGainFinal + '。硬币 +' + gain);
    battleDrinkAction();""",
"""    battleMsg((flowText('drink_both') || '干杯——') + ' 你 +' + pGain + '，梵 +' + herGainFinal + '。硬币 +' + gain);
    { const a = flowAction('drink_high') || flowAction('cheers'); if (a) playBattleAction(a); else battleDrinkAction(); }
    { const v = hGain >= 25 ? flowVoice('drink_high') : (hGain <= 0 ? flowVoice('drink_low') : flowVoice('cheers'));
      if (v) say(v, { minMs: 1400 }); }""")

# 平局：flow action/voice
rep("""        battleVoice('draw');
        switchClip('STANDBY_A_TYPEA_03', { loop: true, fade: 200 });""",
"""        { const v = flowVoice('draw'); if (v) say(v, { minMs: 2000 }); else battleVoice('draw'); }
        { const a = flowAction('draw') || 'STANDBY_A_TYPEA_03'; switchClip(a, { loop: true, fade: 200 }); }""")

# 胜负：flow voice/action
rep("""    if (result === 'win') {
      const winV = ['BATTLE_WIN_PHASE010_010', 'BATTLE_WIN_PHASE010_030'].map(id => A.voiceById.get(id)).filter(Boolean);
      if (winV.length) say(pick(winV), { minMs: 1600 }); else battleVoice('win');
    } else if (result === 'lose') {
      const v = A.voiceById.get('BATTLE_D-TRICK_PHASE040_000') || pickVoice(x => x.cat === 'BATTLE');
      if (v) say(v, { minMs: 1600 }); else battleVoice('lose');
    } else battleVoice('draw');""",
"""    if (result === 'win') {
      const v = flowVoice('win'); if (v) say(v, { minMs: 1600 }); else battleVoice('win');
    } else if (result === 'lose') {
      const v = flowVoice('lose'); if (v) say(v, { minMs: 2200 }); else battleVoice('lose');
    } else { const v = flowVoice('draw'); if (v) say(v, { minMs: 2200 }); else battleVoice('draw'); }""")

# 输掉时的动作：flow lose action
rep("""      const pool = Object.keys(A.clips).filter(k => A.clips[k].group === 'cheers' && inplace(k));
      if (pool.length) switchClip(pick(pool), { loop: false, fade: 180 });
      say(null, { text: '嘻嘻……达令，你输了哦。下次我会温柔一点的。', minMs: 3200 });""",
"""      const la = flowAction('lose') || (Object.keys(A.clips).filter(k => A.clips[k].group === 'cheers' && inplace(k))[0]);
      if (la) switchClip(la, { loop: false, fade: 180 });
      say(null, { text: '嘻嘻……达令，你输了哦。下次我会温柔一点的。', minMs: 3200 });""")

# 梵诡：用 flow 的 effect_type + 官方规则语音
rep("""    const r = pick(rules);
    B.rule = r;
    const seq = A.actionSeq;
    A.mode = 'action';
    await playCutin('RULE_CUTIN', seq);""",
"""    const r = pick(rules);
    B.rule = r;
    const seq = A.actionSeq;
    A.mode = 'action';
    const cut = flowAction('fam_rule_cutin') || 'RULE_CUTIN';
    { const rv = (r.voice_lines || []).map(id => A.voiceById.get(id)).filter(Boolean); if (rv.length) say(pick(rv), { minMs: 1600 }); }
    await playCutin(cut, seq);""")

# 规则效果改为 effect_type
rep("""  function applyFamRuleToCups() {
    const r = B.rule;
    if (!r) return;
    const id = r.id;
    const setCup = (c, drink) => { if (drink) { c.drink = drink; c.alcohol = drink.alcohol; } };
    if (id === 1 || id === 2) {
      const m = id === 2 ? 3 : 2;
      B.cups.forEach(c => { c.alcohol *= m; });
    } else if (id === 3) {
      setCup(pick(B.cups), waterDrink());
    } else if (id === 4) {
      setCup(pick(B.cups), strongestDrink());
    } else if (id === 6) {
      B.herDrunk = Math.round(B.herDrunk / 2);
      const asta = A.drinks.find(d => (d.zh || '').includes('阿斯塔'));
      if (asta) setCup(pick(B.cups), asta);
    } else if (id === 8) {
      B.cups.forEach(c => { if (c.alcohol < 5) setCup(c, pick(A.drinks.filter(d => d.alcohol >= 5))); });
    } else if (id === 11) {
      const w = waterDrink(), s9 = strongestDrink();
      setCup(B.cups[0], w); setCup(B.cups[1], s9); setCup(B.cups[2], w);
    } else if (id === 12 || id === 16 || id === 18) {
      B.noCards = true;
    } else if (id === 17) {
      B.playerMaxPenalty = 10;
    } else if (id === 19) {
      B.cardTax = 5;
    } else if (id === 14) {
      B.herThreshold = 110;
    }
  }""",
"""  function applyFamRuleToCups() {
    const r = B.rule;
    if (!r) return;
    const type = r.effect_type || '';
    const param = r.effect_param || {};
    const setCup = (c, drink) => { if (drink) { c.drink = drink; c.alcohol = drink.alcohol; } };
    if (type === 'degree_x2' || type === 'degree_x3') {
      const m = param.multiplier || (type === 'degree_x3' ? 3 : 2);
      B.cups.forEach(c => { c.alcohol *= m; });
    } else if (type === 'add_water_bottle') {
      setCup(pick(B.cups), waterDrink());
    } else if (type === 'add_hellspiritus_bottle') {
      setCup(pick(B.cups), strongestDrink());
    } else if (type === 'astaquila_bottle') {
      B.herDrunk = Math.round(B.herDrunk / 2);
      const asta = A.drinks.find(d => (d.zh || '').includes('阿斯塔'));
      if (asta) setCup(pick(B.cups), asta);
    } else if (type === 'next_round_all_strong' || type === 'special_drink_rate_x2') {
      B.cups.forEach(c => { if (c.alcohol < 5) setCup(c, pick(A.drinks.filter(d => d.alcohol >= 5))); });
    } else if (type === 'only_water_and_hellspiritus') {
      const w = waterDrink(), s9 = strongestDrink();
      setCup(B.cups[0], w); setCup(B.cups[1], s9); setCup(B.cups[2], w);
    } else if (type === 'lock_card_type' || type === 'seal_random_cards' || type === 'blind_shuffle_hand') {
      B.noCards = true;
    } else if (type === 'player_max_down') {
      B.playerMaxPenalty = 10;
    } else if (type === 'trick_cost_coin') {
      B.cardTax = 5;
    } else if (type === 'overkill_only') {
      B.herThreshold = 110;
    } else if (type === 'randomize_hand') {
      B.hand = [];
      drawCard(2);
    } else if (type === 'random_card_to_dead_drunk') {
      if (B.hand.length) B.hand.push(pick(B.hand));
    }
  }""")

open(p, "w", encoding="utf-8").write(s)
print("battle flow integrated")
