# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new, n=1):
    global s
    assert s.count(old) >= n, "MISS " + old[:90]
    s = s.replace(old, new, n)

# 1) 平时喝酒不计入醉意值
rep("""    if (seq !== A.actionSeq) return;
    setDrunk(A.drunk + (drink.alcohol || 0) * 5);
    if (drink.alcohol <= 0) await say(null, { text: LINE_WATER, minMs: 3000 });""",
"""    if (seq !== A.actionSeq) return;
    // 平时喝酒不计入醉意值：醉意只由酒桌对决产生
    if (drink.alcohol <= 0) await say(null, { text: LINE_WATER, minMs: 3000 });""")
rep("""    await say(null, { text: pick(SELF_LINES), minMs: 2600 });
    if (seq !== A.actionSeq) return;
    setDrunk(A.drunk + 3);
    resumeIdleOrDance();""",
"""    await say(null, { text: pick(SELF_LINES), minMs: 2600 });
    if (seq !== A.actionSeq) return;
    resumeIdleOrDance();""")

# 2) 醉意条只在酒桌对决出现
rep("    meter.classList.toggle('show', !!A.cfg.showMeter);",
    "    meter.classList.toggle('show', !!A.cfg.showMeter && !!(B && B.active));")

# 3) 去掉顶部横向醉意条（用索引整段替换 HUD 内部）
a = s.index('<div class="btl-hud" id="btlHud">')
b = s.index('</div>', a) + len('</div>')
new_hud = '''<div class="btl-hud" id="btlHud">
        <span id="btlRound">ROUND 0</span>
        <span>你 <b id="btlMeNum">0</b></span>
        <span>◎<b id="btlCoins">0</b></span>
        <img id="btlCoinImg" src="" style="height:14px;display:none" alt="">
        <span class="btl-close" id="btlClose">✕</span>
      </div>'''
s = s[:a] + new_hud + s[b:]

# updateBattleHud 去掉横向 bar
rep("""    const herMax = B.herMax || 100, meMax = (B.playerLimit || 100) + (B.playerMaxPenalty || 0);
    battle.querySelector('#btlHerNum').textContent = Math.round(B.herDrunk) + '/' + herMax;
    battle.querySelector('#btlMeNum').textContent = Math.round(B.playerDrunk) + '/' + meMax;
    battle.querySelector('#btlHerBar').style.width = clamp(B.herDrunk / Math.max(1, herMax) * 100, 0, 100) + '%';
    battle.querySelector('#btlMeBar').style.width = clamp(B.playerDrunk / Math.max(1, meMax) * 100, 0, 100) + '%';""",
"""    const meMax = (B.playerLimit || 100) + (B.playerMaxPenalty || 0);
    battle.querySelector('#btlMeNum').textContent = Math.round(B.playerDrunk) + '/' + meMax;""")

# 布局里 hud 紧凑右上
rep("""    const hudW = L.barW * 0.94, hudH = 24 * S;
    hud.style.left = ((L.winW - hudW) / 2) + 'px'; hud.style.top = (4 * S) + 'px';""",
"""    const hudH = 22 * S;
    hud.style.left = 'auto'; hud.style.right = L.sideMargin + 'px'; hud.style.top = (5 * S) + 'px';""")

open(p, "w", encoding="utf-8", newline="\n").write(s)
print("x8b applied")
