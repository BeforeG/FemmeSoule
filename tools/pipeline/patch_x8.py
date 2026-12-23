# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new, n=1):
    global s
    assert s.count(old) >= n, "MISS " + old[:90]
    s = s.replace(old, new, n)

# ---------- 1) 平时喝酒不计入醉意值 ----------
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

# ---------- 醉意条只在酒桌对决出现 ----------
rep("    meter.classList.toggle('show', !!A.cfg.showMeter);",
    "    meter.classList.toggle('show', !!A.cfg.showMeter && !!(B && B.active));")

# ---------- 2) 去掉顶部的横向醉意条（保留紧凑信息） ----------
rep("""      <div class="btl-hud" id="btlHud">
        <span>梵 <b id="btlHerNum">0</b></span>
        <span class="btl-mini"><i id="btlHerBar"></i></span>
        <span>你 <b id="btlMeNum">0</b></span>
        <span class="btl-mini"><i id="btlMeBar"></i></span>
        <span id="btlRound">ROUND 0</span>
        <span>◎<b id="btlCoins">0</b></span>
        <img id="btlCoinImg" src="" style="height:18px;display:none" alt="">
        <span class="btl-close" id="btlClose">✕</span>
      </div>""",
"""      <div class="btl-hud" id="btlHud">
        <span id="btlRound">ROUND 0</span>
        <span>你 <b id="btlMeNum">0</b></span>
        <span>◎<b id="btlCoins">0</b></span>
        <img id="btlCoinImg" src="" style="height:14px;display:none" alt="">
        <span class="btl-close" id="btlClose">✕</span>
      </div>""")

# updateBattleHud 去掉横向 bar 更新
rep("""    const herMax = B.herMax || 100, meMax = (B.playerLimit || 100) + (B.playerMaxPenalty || 0);
    battle.querySelector('#btlHerNum').textContent = Math.round(B.herDrunk) + '/' + herMax;
    battle.querySelector('#btlMeNum').textContent = Math.round(B.playerDrunk) + '/' + meMax;
    battle.querySelector('#btlHerBar').style.width = clamp(B.herDrunk / Math.max(1, herMax) * 100, 0, 100) + '%';
    battle.querySelector('#btlMeBar').style.width = clamp(B.playerDrunk / Math.max(1, meMax) * 100, 0, 100) + '%';""",
"""    const meMax = (B.playerLimit || 100) + (B.playerMaxPenalty || 0);
    battle.querySelector('#btlMeNum').textContent = Math.round(B.playerDrunk) + '/' + meMax;""")

# 布局里去掉 hud 的横向条处理（保留 hud 定位）
rep("""    const hudW = L.barW * 0.94, hudH = 24 * S;
    hud.style.left = ((L.winW - hudW) / 2) + 'px'; hud.style.top = (4 * S) + 'px';""",
"""    const hudH = 22 * S;
    hud.style.right = L.sideMargin + 'px'; hud.style.top = (5 * S) + 'px';""")

open(p, "w", encoding="utf-8").write(s)
print("meter-only-battle + remove horizontal bar")
