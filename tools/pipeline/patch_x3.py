# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old,new,n=1):
    global s
    assert s.count(old)>=n, "MISS "+old[:80]
    s=s.replace(old,new,n)

# ensureM3 增加 fam_rules + 可选 battle_flow
rep("""    const [cards, coin, ach, endings, cg] = await Promise.all([
      window.fsd.assetJson('m3/cards.json'),
      window.fsd.assetJson('m3/coin.json'),
      window.fsd.assetJson('m3/achievements.json'),
      window.fsd.assetJson('m3/endings.json'),
      window.fsd.assetJson('m3/cg.json'),
    ]);
    A.m3 = { cards: cards.cards, coin, ach: ach.achievements, endings: endings.endings, cg: cg.cg };
    return A.m3;""",
"""    const [cards, coin, ach, endings, cg, fam] = await Promise.all([
      window.fsd.assetJson('m3/cards.json'),
      window.fsd.assetJson('m3/coin.json'),
      window.fsd.assetJson('m3/achievements.json'),
      window.fsd.assetJson('m3/endings.json'),
      window.fsd.assetJson('m3/cg.json'),
      window.fsd.assetJson('m3/fam_rules.json').catch(() => null),
    ]);
    let flow = null;
    try { flow = await window.fsd.assetJson('m3/battle_flow.json'); } catch (e) { flow = null; }
    A.m3 = { cards: cards.cards, coin, ach: ach.achievements, endings: endings.endings, cg: cg.cg,
             famRules: fam ? fam.rules : [], flow };
    return A.m3;""")

# B 状态字段
rep("    musicWasPlaying: false, uiBuilt: false, result: null, log: [],",
    "    musicWasPlaying: false, uiBuilt: false, result: null, log: [],\n    herCupsDrunk: 0, rulesTriggered: 0, rule: null, playerMaxPenalty: 0, cardTax: 0, noCards: false, herThreshold: 100,")

# 开局重置
rep("    B.hand = []; B.playerCups = []; B.herCups = []; B.result = null; B.busy = false;",
    "    B.hand = []; B.playerCups = []; B.herCups = []; B.result = null; B.busy = false;\n    B.herCupsDrunk = 0; B.rulesTriggered = 0; B.rule = null; B.playerMaxPenalty = 0; B.cardTax = 0; B.noCards = false; B.herThreshold = 100;")

# 每回合开始应用梵诡规则（乘度数/强制酒瓶）
rep("""    B.cups = makeCups();
    drawCard(1);""",
"""    B.cups = makeCups();
    applyFamRuleToCups();
    drawCard(1);""")

# 结算后累计她喝的杯数，满 3 杯触发梵诡
rep("""    B.playerDrunk = clamp(B.playerDrunk + pGain, 0, 200);
    B.herDrunk = clamp(B.herDrunk + hGain, 0, 200);""",
"""    B.herCupsDrunk += B.herCups.length;
    const herGainFinal = Math.round(hGain * (B.rule && B.rule.id === 13 ? 0.5 : 1));
    B.playerDrunk = clamp(B.playerDrunk + pGain, 0, 200);
    B.herDrunk = clamp(B.herDrunk + herGainFinal, 0, 200);""")
rep("    const pGain = sum(B.playerCups), hGain = sum(B.herCups);",
    "    const pGain = sum(B.playerCups), hGain = sum(B.herCups);\n")
rep("    battleMsg('干杯——你 +' + pGain + '，梵 +' + hGain + '。硬币 +' + gain);",
    "    battleMsg('干杯——你 +' + pGain + '，梵 +' + herGainFinal + '。硬币 +' + gain);")

# 结算后触发梵诡：插入到重开下一轮之前
rep("""      B.busy = false; B.phase = 'pick'; drawCard(1);
      setTimeout(() => { if (B.active && B.phase === 'pick') startRound(); }, 700);""",
"""      B.busy = false; B.phase = 'pick'; drawCard(1);
      const needRule = Math.floor(B.herCupsDrunk / 3) > B.rulesTriggered;
      if (needRule && B.active) {
        B.rulesTriggered++;
        setTimeout(() => { if (B.active) famRuleCutIn(); }, 600);
        setTimeout(() => { if (B.active && B.phase === 'pick') startRound(); }, 5200);
      } else {
        setTimeout(() => { if (B.active && B.phase === 'pick') startRound(); }, 700);
      }""")

# 胜负语音/演出按官方表
rep("""    battleVoice(result === 'win' ? 'win' : result === 'lose' ? 'lose' : 'draw');""",
"""    if (result === 'win') {
      const winV = ['BATTLE_WIN_PHASE010_010', 'BATTLE_WIN_PHASE010_030'].map(id => A.voiceById.get(id)).filter(Boolean);
      if (winV.length) say(pick(winV), { minMs: 1600 }); else battleVoice('win');
    } else if (result === 'lose') {
      const v = A.voiceById.get('BATTLE_D-TRICK_PHASE040_000') || pickVoice(x => x.cat === 'BATTLE');
      if (v) say(v, { minMs: 1600 }); else battleVoice('lose');
    } else battleVoice('draw');""")

# 平局：切到官方 Idle_A_03 + 抽卡语音
rep("""        battleMsg('同时醉倒……这场不算，重来！');
        battleVoice('draw');""",
"""        battleMsg('同时醉倒……这场不算，重来！');
        battleVoice('draw');
        switchClip('STANDBY_A_TYPEA_03', { loop: true, fade: 200 });""")

# 输：黑屏 + 官方黑屏 SE 没有音频资产，用闪光替代
rep("""    } else if (result === 'lose') {
      const pool = Object.keys(A.clips).filter(k => A.clips[k].group === 'cheers' && inplace(k));
      if (pool.length) switchClip(pick(pool), { loop: false, fade: 180 });
      say(null, { text: '嘻嘻……达令，你输了哦。下次我会温柔一点的。', minMs: 3200 });
      setTimeout(() => resumeIdleOrDance(), 1400);""",
"""    } else if (result === 'lose') {
      document.body.classList.add('flash');
      setTimeout(() => document.body.classList.remove('flash'), 260);
      const pool = Object.keys(A.clips).filter(k => A.clips[k].group === 'cheers' && inplace(k));
      if (pool.length) switchClip(pick(pool), { loop: false, fade: 180 });
      say(null, { text: '嘻嘻……达令，你输了哦。下次我会温柔一点的。', minMs: 3200 });
      setTimeout(() => resumeIdleOrDance(), 1400);""")

# 卡牌限制（规则 9/12/16/18/19）
rep("    if (B.playerDrunk < (c.required_alcohol || 1)) { battleMsg('醉意还不够，用不了「' + c.name_zh + '」。'); return; }",
"""    if (B.noCards) { battleMsg('这一回合，酒诡卡被禁用了……'); return; }
    const needAlc = (c.required_alcohol || 1) + (B.rule && B.rule.id === 9 ? 20 : 0);
    if (B.playerDrunk < needAlc) { battleMsg('醉意还不够，用不了「' + c.name_zh + '」。'); return; }
    const tax = (B.rule && B.rule.id === 19) ? 5 : 0;
    if (tax > 0) { if (B.coins < tax) { battleMsg('用了「诡计税」……硬币不够用卡。'); return; } B.coins -= tax; }""")

# 换酒/醒酒费用受双倍/三倍规则影响
rep("    const cost = B.freeReroll ? 0 : 3;",
    "    const mult = B.rule && (B.rule.id === 1 || B.rule.id === 2) ? (B.rule.id === 2 ? 3 : 2) : 1;\n    const cost = B.freeReroll ? 0 : 3 * mult;")
rep("    if (B.coins < 10 || B.playerDrunk <= 0) { battleMsg('硬币不够，或者你还没醉。'); return; }\n    B.coins -= 10;",
    "    const soberCost = (B.rule && (B.rule.id === 1 || B.rule.id === 2)) ? (B.rule.id === 2 ? 30 : 20) : 10;\n    if (B.coins < soberCost || B.playerDrunk <= 0) { battleMsg('硬币不够，或者你还没醉。'); return; }\n    B.coins -= soberCost;")

# 结算硬币受双倍/三倍规则影响
rep("    B.coins += gain;",
    "    B.coins += gain * (B.rule && (B.rule.id === 1 || B.rule.id === 2) ? (B.rule.id === 2 ? 3 : 2) : 1);")

open(p,"w",encoding="utf-8").write(s)
print("fam rule hooks patched")
PY
