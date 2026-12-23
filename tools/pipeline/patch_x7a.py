# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new, n=1):
    global s
    assert s.count(old) >= n, "MISS " + old[:90]
    s = s.replace(old, new, n)

# --- B 状态扩展 ---
rep("    herCupsDrunk: 0, rulesTriggered: 0, rule: null, playerMaxPenalty: 0, cardTax: 0, noCards: false, herThreshold: 100,",
    "    herCupsDrunk: 0, rulesTriggered: 0, rule: null, playerMaxPenalty: 0, cardTax: 0, noCards: false, herThreshold: 100,\n"
    "    level: null, herMax: 100, playerLimit: 100, tp: 0, statuses: [], flags: {}, extra: {},\n"
    "    handLimit: 3, freeRerolls: 1, rerollMax: 3, pendingMult: 2, bgmTier: -1, soulsBought: [],")

# --- ensureM3 载入 battle_balance / ending_cg ---
rep("""    let flow = null;
    try { flow = await window.fsd.assetJson('m3/battle_flow.json'); } catch (e) { flow = null; }
    A.m3 = { cards: cards.cards, coin, ach: ach.achievements, endings: endings.endings, cg: cg.cg,
             famRules: fam ? fam.rules : [], flow };""",
"""    let flow = null;
    try { flow = await window.fsd.assetJson('m3/battle_flow.json'); } catch (e) { flow = null; }
    let balance = null;
    try { balance = await window.fsd.assetJson('m3/battle_balance.json'); } catch (e) { balance = null; }
    let endingcg = null;
    try { endingcg = await window.fsd.assetJson('m3/ending_cg.json'); } catch (e) { endingcg = null; }
    A.m3 = { cards: cards.cards, coin, ach: ach.achievements, endings: endings.endings, cg: cg.cg,
             famRules: fam ? fam.rules : [], flow, balance, endingcg };""")

# --- 平衡表辅助函数（插在 waterDrink 前） ---
anchor = "  function waterDrink() { return A.drinks.find(d => d.alcohol <= 0) || A.drinks[0]; }"
helpers = r'''  function balance() { return A.m3 && A.m3.balance; }
  function battleLevel() {
    const b = balance();
    if (!b || !b.levels || !b.levels.length) return null;
    const wins = (A.collection && A.collection.wins) || 0;
    const idx = wins >= 10 ? 2 : wins >= 5 ? 1 : 0;
    return b.levels[Math.min(idx, b.levels.length - 1)];
  }
  function levelOf() { return B.level || battleLevel(); }
  function balanceSkills() {
    const b = balance();
    return (b && b.skills ? b.skills : []).filter(k => k.kind === 'player');
  }
  function skillRank(skill) {
    const lv = levelOf();
    const cap = (lv && lv.rank_cap) || 4;
    const th = (skill.rank_alcohol || []).slice();
    let rank = 1;
    for (let i = 0; i < th.length; i++) if (B.playerDrunk >= th[i]) rank = i + 1;
    rank = Math.max(1, Math.min(rank, cap, (skill.ranks || []).length || 4));
    const r = (skill.ranks || []).find(x => x.lv === rank) || (skill.ranks || [])[0] || { effect_type: 'check_glass', params: {} };
    return { rank, effect_type: r.effect_type, params: r.params || {}, desc_zh: r.desc_zh || '' };
  }
  function adaptSkillCard(skill) {
    const r = skillRank(skill);
    return {
      id: skill.id, slug: skill.slug, name_zh: skill.name_zh, name_ja: skill.name_ja,
      front: skill.card_front_default || 'cards/card_01_front.jpg',
      required_alcohol: Math.max(0, skill.required_alcohol || 0),
      rank_required_alcohol: skill.rank_alcohol || [1, 13, 25, 37],
      is_special: !!skill.is_special, draw_rate: skill.draw_rate,
      effect_type: r.effect_type, params: r.params, rank: r.rank, max_rank: (skill.ranks || []).length,
    };
  }
  function drinkMeta(drink) {
    const b = balance();
    if (!b || !b.drinks) return null;
    return b.drinks.find(x => Number(x.id) === Number(drink.id) || x.name_zh === drink.zh) || null;
  }
  function statusOffset() {
    return (B.statuses || []).reduce((s, st) => s + (st.pet_offset || 0), 0);
  }
  function pushStatus(name, offset, turns) {
    B.statuses.push({ name_zh: name, pet_offset: offset, turns: turns || 2 });
  }
  function popStatuses() {
    B.statuses = (B.statuses || []).map(st => ({ ...st, turns: st.turns - 1 })).filter(st => st.turns > 0);
  }

''' + anchor
s = s.replace(anchor, helpers)

open(p, "w", encoding="utf-8").write(s)
print("balance helpers")
