# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new, n=1):
    global s
    assert s.count(old) >= n, "MISS " + old[:90]
    s = s.replace(old, new, n)

# ---------- UI 按钮：看牌 / 魂 ----------
rep("""      <div class="btl-actions" id="btlActions">
        <button class="btl-btn" id="btlReroll">换一组酒</button>
        <button class="btl-btn" id="btlSober">醒酒</button>
        <button class="btl-btn" id="btlQuit">收手</button>
      </div>""",
"""      <div class="btl-actions" id="btlActions">
        <button class="btl-btn" id="btlReroll">换一组酒</button>
        <button class="btl-btn" id="btlSober">醒酒</button>
        <button class="btl-btn" id="btlPeek">看牌</button>
        <button class="btl-btn" id="btlSoul">魂</button>
        <button class="btl-btn" id="btlQuit">收手</button>
      </div>""")
rep("""    battle.querySelector('#btlSober').onclick = () => battleSober();""",
"""    battle.querySelector('#btlSober').onclick = () => battleSober();
    battle.querySelector('#btlPeek').onclick = () => battlePeek();
    battle.querySelector('#btlSoul').onclick = () => battleBuySoul();""")

# ---------- updateBattleHud ----------
rep("""    battle.querySelector('#btlHerNum').textContent = Math.round(B.herDrunk);
    battle.querySelector('#btlMeNum').textContent = Math.round(B.playerDrunk);
    battle.querySelector('#btlHerBar').style.width = clamp(B.herDrunk, 0, 100) + '%';
    battle.querySelector('#btlMeBar').style.width = clamp(B.playerDrunk, 0, 100) + '%';
    battle.querySelector('#btlRound').textContent = 'ROUND ' + B.round;
    battle.querySelector('#btlCoins').textContent = B.coins;
    battle.querySelector('#btlReroll').textContent = '换一组酒' + (B.freeReroll ? '（免费）' : '（3）');
    battle.querySelector('#btlSober').disabled = B.playerDrunk <= 0;""",
"""    const herMax = B.herMax || 100, meMax = (B.playerLimit || 100) + (B.playerMaxPenalty || 0);
    battle.querySelector('#btlHerNum').textContent = Math.round(B.herDrunk) + '/' + herMax;
    battle.querySelector('#btlMeNum').textContent = Math.round(B.playerDrunk) + '/' + meMax;
    battle.querySelector('#btlHerBar').style.width = clamp(B.herDrunk / Math.max(1, herMax) * 100, 0, 100) + '%';
    battle.querySelector('#btlMeBar').style.width = clamp(B.playerDrunk / Math.max(1, meMax) * 100, 0, 100) + '%';
    battle.querySelector('#btlRound').textContent = 'ROUND ' + B.round + '/8 · ' + ((B.level && B.level.name_zh) || '新手');
    battle.querySelector('#btlCoins').textContent = B.coins;
    const rc = (B.freeReroll || (B.freeRerolls || 0) > 0) ? '免费' : String(B.rerollCost || 3);
    battle.querySelector('#btlReroll').textContent = '换一组酒（' + rc + '）';
    battle.querySelector('#btlSober').textContent = '醒酒（' + (B.soberCost || 10) + '）';
    battle.querySelector('#btlPeek').textContent = '看牌（' + (B.peekCost || 2) + '）';
    battle.querySelector('#btlSober').disabled = B.playerDrunk <= 0;
    battle.querySelector('#btlPeek').disabled = B.coins < (B.peekCost || 2);
    updateMeter();""")

# ---------- reroll / sober / peek / soul ----------
rep("""  function battleReroll() {
    if (!B.active || B.busy || B.phase !== 'pick') return;
    const mult = B.rule && (B.rule.id === 1 || B.rule.id === 2) ? (B.rule.id === 2 ? 3 : 2) : 1;
    const cost = B.freeReroll ? 0 : 3 * mult;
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
    const soberCost = (B.rule && (B.rule.id === 1 || B.rule.id === 2)) ? (B.rule.id === 2 ? 30 : 20) : 10;
    if (B.coins < soberCost || B.playerDrunk <= 0) { battleMsg('硬币不够，或者你还没醉。'); return; }
    B.coins -= soberCost;
    if (A.collection) A.collection.spent = (A.collection.spent || 0) + 10;
    B.playerDrunk = Math.max(0, B.playerDrunk - 20);
    battleMsg('醒酒：醉意 -20。');
    renderBattle();
  }""",
"""  function battleReroll() {
    if (!B.active || B.busy || B.phase !== 'pick') return;
    if ((B.rerollUsed || 0) >= (B.rerollMax || 3)) { battleMsg('这回合换太多次了。'); return; }
    const mult = B.rule ? (B.rule.id === 2 ? 3 : B.rule.id === 1 ? 2 : 1) : 1;
    const free = (B.freeRerolls || 0) > 0;
    const cost = free ? 0 : Math.round((B.rerollCost || 3) * mult);
    if (B.coins < cost) { battleMsg('硬币不够了……'); return; }
    B.coins -= cost;
    if (free) B.freeRerolls = Math.max(0, (B.freeRerolls || 0) - 1);
    else if (A.collection) A.collection.spent = (A.collection.spent || 0) + cost;
    B.rerollUsed = (B.rerollUsed || 0) + 1;
    B.freeReroll = (B.freeRerolls || 0) > 0;
    B.cups = makeCups();
    battleMsg(free ? '免费换了一组酒。' : '换了一组酒（-' + cost + ' 硬币）。');
    renderBattle();
  }
  function battleSober() {
    if (!B.active || B.busy || B.phase !== 'pick') return;
    const cost = B.soberCost || 10;
    if (B.coins < cost || B.playerDrunk <= 0) { battleMsg('硬币不够，或者你还没醉。'); return; }
    B.coins -= cost;
    if (A.collection) A.collection.spent = (A.collection.spent || 0) + cost;
    B.playerDrunk = Math.max(0, B.playerDrunk - (B.soberAmount || 16));
    battleMsg('醒酒：醉意 -' + (B.soberAmount || 16) + '。');
    renderBattle();
  }
  function battlePeek() {
    if (!B.active || B.busy || B.phase !== 'pick') return;
    const cost = B.peekCost || 2;
    if (B.coins < cost) { battleMsg('硬币不够看牌。'); return; }
    const hidden = B.cups.filter(c => !c.revealed && !c.taken);
    if (!hidden.length) { battleMsg('已经没有未翻开的酒杯了。'); return; }
    B.coins -= cost;
    const t = pick(hidden); t.revealed = true;
    battleMsg('看牌：这杯是 ' + (t.drink ? t.drink.zh : '?') + '（' + t.alcohol + ' 度）。');
    renderBattle();
  }
  function battleBuySoul() {
    if (!B.active || B.busy || B.phase !== 'pick') return;
    const b = balance();
    if (!b || !b.souls || !b.souls.length) return;
    const pool = b.souls.filter(s => (s.cost || 0) <= B.coins && !(B.soulsBought || []).includes(s.id));
    if (!pool.length) { battleMsg('没有买得起的魂了……'); return; }
    const soul = pick(pool);
    B.coins -= (soul.cost || 0);
    B.soulsBought = B.soulsBought || []; B.soulsBought.push(soul.id);
    const p = soul.params || {};
    switch (soul.effect_type) {
      case 'player_max_and_free_reroll':
        B.playerLimit = (B.playerLimit || 100) + (p.max_delta || 0);
        B.freeRerolls = (B.freeRerolls || 0) + (p.free_rerolls_per_round_delta || 0);
        break;
      case 'hand_limit_delta':
        B.handLimit = (B.handLimit || 3) + (p.delta || 1); break;
      case 'start_hand_and_requirement':
        B.handLimit = (B.handLimit || 3) + (p.start_hand_delta || 0); drawCard(1); break;
      case 'card_rank_up':
        B.rankBonus = (B.rankBonus || 0) + 1; break;
      default:
        if (p.max_delta) B.playerLimit = (B.playerLimit || 100) + p.max_delta;
        drawCard(1);
    }
    battleMsg('喝下魂「' + soul.name_zh + '」：' + (soul.official_desc_zh || soul.desc_zh || '').split('\\n')[0]);
    renderBattle();
  }""")

# ---------- endBattle 硬币奖励 ----------
rep("""    c.coins = B.coins;
    const ending = unlockEnding(result);""",
"""    if (result === 'win') B.coins += (B.level && B.level.win_bonus) || 5;
    if (result === 'win' && B.herDrunk >= B.herThreshold + 10) B.coins += (B.level && B.level.overkill_bonus) || 5;
    if (result === 'draw') B.coins += 5;
    c.coins = B.coins;
    const ending = unlockEnding(result);""")

# ---------- famRuleCutIn 使用 balance 家规 ----------
rep("""  async function famRuleCutIn() {
    if (!B.active || !A.m3 || !A.m3.famRules.length) return;
    const rules = A.m3.famRules.filter(r => r.enabled !== false && r.name_zh);
    if (!rules.length) return;""",
"""  async function famRuleCutIn() {
    if (!B.active || !A.m3) return;
    const bal = balance();
    let rules = [];
    if (bal && bal.fam_rules) {
      rules = bal.fam_rules.filter(r => r.in_game !== false && r.name_zh && r.id !== null && r.effect_type && r.effect_type !== 'no_effect');
    }
    if (!rules.length) rules = A.m3.famRules.filter(r => r.enabled !== false && r.name_zh);
    if (!rules.length) return;""")
# 规则语音：用旧 famRules 中同 id 语音
rep("    { const rv = (r.voice_lines || []).map(id => A.voiceById.get(id)).filter(Boolean); if (rv.length) say(pick(rv), { minMs: 1600 }); }",
    "    { const old = (A.m3.famRules || []).find(x => x.id === r.id); const rv = ((r.voice_lines || (old && old.voice_lines) || [])).map(id => A.voiceById.get(id)).filter(Boolean); if (rv.length) say(pick(rv), { minMs: 1600 }); }")

# applyFamRule params 兼容
rep("    const param = r.effect_param || {};",
    "    const param = r.effect_param || r.params || {};")

# ---------- updateMeter 战斗期用她的真实上限 ----------
rep("""    const val = Math.round(A.drunk);
    const hi = val >= 75;
    meterDigits.innerHTML = String(val).split('').map(d => digitImg(d, hi, dh)).join('');
    const maxH = Math.max(7, Math.round(dh * 0.58));
    meterMax.innerHTML = '100'.split('').map(d => digitImg(d, false, maxH)).join('');
    const pct = clamp(val, 0, 100);""",
"""    const inBattle = B && B.active;
    const maxVal = inBattle ? (B.herMax || 100) : 100;
    const val = inBattle ? Math.round(B.herDrunk) : Math.round(A.drunk);
    const hi = val >= maxVal * 0.75;
    meterDigits.innerHTML = String(val).split('').map(d => digitImg(d, hi, dh)).join('');
    const maxH = Math.max(7, Math.round(dh * 0.58));
    meterMax.innerHTML = String(maxVal).split('').map(d => digitImg(d, false, maxH)).join('');
    const pct = clamp(val / Math.max(1, maxVal) * 100, 0, 100);""")

open(p, "w", encoding="utf-8").write(s)
print("battle balance ui/actions patched")
