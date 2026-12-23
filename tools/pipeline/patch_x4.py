# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new, n=1):
    global s
    assert s.count(old) >= n, "MISS " + old[:80]
    s = s.replace(old, new, n)

# 每回合重置临时规则标志
rep("""    B.cups = makeCups();
    applyFamRuleToCups();""",
"""    B.noCards = false; B.cardTax = 0; B.playerMaxPenalty = 0;
    B.cups = makeCups();
    applyFamRuleToCups();""")

# 规则实现函数
anchor = "  function waterDrink() { return A.drinks.find(d => d.alcohol <= 0) || A.drinks[0]; }"
assert anchor in s
fam_funcs = '''  function applyFamRuleToCups() {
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
  }

  async function famRuleCutIn() {
    if (!B.active || !A.m3 || !A.m3.famRules.length) return;
    const rules = A.m3.famRules.filter(r => r.enabled !== false && r.name_zh);
    if (!rules.length) return;
    const r = pick(rules);
    B.rule = r;
    const seq = A.actionSeq;
    A.mode = 'action';
    await playCutin('RULE_CUTIN', seq);
    if (!B.active) { resumeIdleOrDance(); return; }
    if (seq !== A.actionSeq) return;
    battleMsg('梵诡发动：' + r.name_zh);
    showLine({ text: '『' + r.name_zh + '』\\n' + String(r.desc_zh || '').split('\\n')[0], minMs: 4200 });
    A.mode = 'idle';
    switchClip(pick(idleCandidates()), { loop: true, fade: 260 });
    updateBattleHud();
  }

''' + anchor
s = s.replace(anchor, fam_funcs)

# 胜负判定
rep("""      if (B.herDrunk >= 100) return endBattle('win');
      if (B.playerDrunk >= 100) return endBattle('lose');""",
"""      if (B.herDrunk >= (B.herThreshold || 100)) return endBattle('win');
      if (B.playerDrunk >= (100 - (B.playerMaxPenalty || 0))) return endBattle('lose');""")

open(p, "w", encoding="utf-8").write(s)
print("fam funcs added")
