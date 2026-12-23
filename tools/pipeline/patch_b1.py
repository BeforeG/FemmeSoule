# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    assert old in s, old[:60]
    s = s.replace(old, new)

# 状态：暂停
rep("    mode: 'idle', awake: true, menuOpen: false, settingsOpen: false,",
    "    mode: 'idle', awake: true, paused: false, menuOpen: false, settingsOpen: false,")

# 布局：UI 缩放 + 道具/醉意值随尺寸
old_layout = """    const bottleH = Math.round(layout.charH * 0.20);
    propBottle.style.height = bottleH + 'px';
    propBottle.style.left = Math.round((layout.winW - layout.barW) / 2 + layout.barW * 0.075) + 'px';
    propBottle.style.top = Math.round(barTop + layout.barH * 0.32 - bottleH) + 'px';
    const glassH = Math.round(layout.charH * 0.12);
    propGlass.style.height = glassH + 'px';
    propGlass.style.left = Math.round((layout.winW - layout.barW) / 2 + layout.barW * 0.845) + 'px';
    propGlass.style.top = Math.round(barTop + layout.barH * 0.32 - glassH) + 'px';

    meter.style.left = Math.round((layout.winW - layout.barW) / 2 + layout.barW * 0.60) + 'px';
    meter.style.top = Math.round(barTop - layout.charH * 0.135) + 'px';
    meter.style.width = Math.round(layout.barW * 0.40) + 'px';
    meterLine.style.width = Math.round(layout.barW * 0.34) + 'px';
"""
new_layout = """    const bottleH = Math.round(layout.charH * 0.20);
    propBottle.style.height = bottleH + 'px';
    propBottle.style.left = Math.round((layout.winW - layout.barW) / 2 + layout.barW * 0.075) + 'px';
    propBottle.style.top = Math.round(barTop + layout.barH * 0.30 - bottleH) + 'px';
    const glassH = Math.round(layout.charH * 0.12);
    propGlass.style.height = glassH + 'px';
    propGlass.style.left = Math.round((layout.winW - layout.barW) / 2 + layout.barW * 0.845) + 'px';
    propGlass.style.top = Math.round(barTop + layout.barH * 0.30 - glassH) + 'px';

    // UI 跟着角色尺寸缩放
    A.uiScale = clamp(layout.S / 420, 0.78, 1.32);
    [bubble, menu, settings].forEach(el => { el.style.zoom = A.uiScale; });

    // 醉意值 HUD 随尺寸缩放
    const gH = Math.max(12, Math.round(layout.charH * 0.054));
    const dH = Math.max(14, Math.round(layout.charH * 0.064));
    [...meterGlasses.children].forEach(el => { el.style.height = gH + 'px'; });
    [...meterDigits.children].forEach(el => { el.style.height = dH + 'px'; });
    meter.style.left = Math.round((layout.winW - layout.barW) / 2 + layout.barW * 0.58) + 'px';
    meter.style.top = Math.round(barTop - layout.charH * 0.135) + 'px';
    meter.style.width = Math.round(layout.barW * 0.44) + 'px';
    meterLine.style.width = Math.round(layout.barW * 0.34) + 'px';
"""
rep(old_layout, new_layout)

# 气泡定位：用 getBoundingClientRect 拿缩放后的实际尺寸
old_bubble_pos = """  function positionBubble() {
    if (!A.layout) return;
    const bw = bubble.offsetWidth || 0;
    const bh = bubble.offsetHeight || 0;
    const petRect = A.petRect || { left: 0, top: 0, w: A.layout.charW, h: A.layout.charH };
    const cx = petRect.left + petRect.w / 2;
    const left = clamp(Math.round(cx - bw / 2), 6, A.layout.winW - bw - 6);
    // 以底边为锚点：气泡底部贴着她头顶稍微上一点，文字变多时往上长
    const anchor = clamp(petRect.top + 18, bh + 6, A.layout.winH - 6);
    bubble.style.left = left + 'px';
    bubble.style.top = (anchor - bh) + 'px';
    bubble.style.bottom = 'auto';
  }"""
new_bubble_pos = """  function positionBubble() {
    if (!A.layout) return;
    const br = bubble.getBoundingClientRect();
    const bw = br.width || 0;
    const bh = br.height || 0;
    const petRect = A.petRect || { left: 0, top: 0, w: A.layout.charW, h: A.layout.charH };
    const cx = petRect.left + petRect.w / 2;
    const left = clamp(Math.round(cx - bw / 2), 6, A.layout.winW - bw - 6);
    // 以底边为锚点：气泡底部贴着她头顶稍微上一点，文字变多时往上长
    const anchor = clamp(petRect.top + 18 * (A.uiScale || 1), bh + 6, A.layout.winH - 6);
    bubble.style.left = left + 'px';
    bubble.style.top = (anchor - bh) + 'px';
    bubble.style.bottom = 'auto';
  }"""
rep(old_bubble_pos, new_bubble_pos)

# 气泡宽度：按缩放反算，避免超出窗口
rep("""    const maxW = Math.min(560, A.layout.winW - 16);
    const width = clamp(120 + (text ? text.length : 0) * 18, 280, maxW);""",
"""    const k = A.uiScale || 1;
    const maxW = Math.min(560, A.layout.winW / k - 24);
    const width = clamp(120 + (text ? text.length : 0) * 18, 280, maxW);""")

# 菜单定位
rep("""  function positionMenu(x, y) {
    menu.classList.add('open');
    const w = menu.offsetWidth || 236;
    const h = menu.offsetHeight || 300;
    const left = clamp(Math.round(x - w * 0.55), 6, A.layout.winW - w - 6);
    let top = clamp(Math.round(y - 18), 6, A.layout.winH - h - 6);
    menu.style.left = left + 'px';
    menu.style.top = top + 'px';
  }""",
"""  function positionMenu(x, y) {
    menu.classList.add('open');
    const r = menu.getBoundingClientRect();
    const w = r.width || 236;
    const h = r.height || 300;
    const left = clamp(Math.round(x - w * 0.55), 6, A.layout.winW - w - 6);
    const top = clamp(Math.round(y - 18), 6, A.layout.winH - h - 6);
    menu.style.left = left + 'px';
    menu.style.top = top + 'px';
  }""")

# 设置定位
rep("""  function positionSettings() {
    if (!A.layout) return;
    const w = settings.offsetWidth || 340;
    const h = settings.offsetHeight || 340;
    settings.style.left = clamp(Math.round((A.layout.winW - w) / 2), 8, A.layout.winW - w - 8) + 'px';
    settings.style.top = clamp(Math.round(A.layout.topSpace * 0.4), 8, A.layout.winH - h - 8) + 'px';
  }""",
"""  function positionSettings() {
    if (!A.layout) return;
    const r = settings.getBoundingClientRect();
    const w = r.width || 340;
    const h = r.height || 340;
    settings.style.left = clamp(Math.round((A.layout.winW - w) / 2), 8, A.layout.winW - w - 8) + 'px';
    settings.style.top = clamp(Math.round(A.layout.topSpace * 0.3), 8, A.layout.winH - h - 8) + 'px';
  }""")

# 设置面板：新增两个开关 + 屏幕选择
rep("""      <div class="set-row"><span>总在最前</span><button class="set-btn" id="setTop"></button></div>""",
"""      <div class="set-row"><span>总在最前</span><button class="set-btn" id="setTop"></button></div>
      <div class="set-row"><span>不抢焦点</span><button class="set-btn" id="setNoAct"></button></div>
      <div class="set-row"><span>全屏时隐藏</span><button class="set-btn" id="setFullscreen"></button></div>
      <div class="set-row"><span>屏幕</span><span id="setScreens"></span></div>""")

rep("""      btn('setTop').textContent = A.cfg.alwaysOnTop ? '开' : '关';
      btn('setTop').classList.toggle('on', !!A.cfg.alwaysOnTop);
    };""",
"""      btn('setTop').textContent = A.cfg.alwaysOnTop ? '开' : '关';
      btn('setTop').classList.toggle('on', !!A.cfg.alwaysOnTop);
      btn('setNoAct').textContent = A.cfg.noActivate ? '开' : '关';
      btn('setNoAct').classList.toggle('on', !!A.cfg.noActivate);
      btn('setFullscreen').textContent = A.cfg.hideOnFullscreen ? '开' : '关';
      btn('setFullscreen').classList.toggle('on', !!A.cfg.hideOnFullscreen);
      const sc = $('setScreens');
      if (sc && A.displays) {
        sc.innerHTML = A.displays.map((d, i) => `<button class="set-btn" data-screen="${d.id}">${i + 1}</button>`).join('');
        sc.querySelectorAll('[data-screen]').forEach(b2 => {
          b2.onclick = () => window.fsd.moveToDisplay(Number(b2.dataset.screen));
        });
      }
    };""")

rep("""    $('setTop').onclick = async () => { A.cfg.alwaysOnTop = !A.cfg.alwaysOnTop; await window.fsd.cfgSet({ alwaysOnTop: A.cfg.alwaysOnTop }); paint(); };""",
"""    $('setTop').onclick = async () => { A.cfg.alwaysOnTop = !A.cfg.alwaysOnTop; await window.fsd.cfgSet({ alwaysOnTop: A.cfg.alwaysOnTop }); paint(); };
    $('setNoAct').onclick = async () => { A.cfg.noActivate = !A.cfg.noActivate; await window.fsd.cfgSet({ noActivate: A.cfg.noActivate }); paint(); };
    $('setFullscreen').onclick = async () => { A.cfg.hideOnFullscreen = !A.cfg.hideOnFullscreen; await window.fsd.cfgSet({ hideOnFullscreen: A.cfg.hideOnFullscreen }); paint(); };""")

# 打开设置时允许窗口获得焦点（不抢焦点模式下点按钮/拖滑杆需要）
rep("""  function openSettings() {
    if (!settingsBuilt) buildSettings();
    A.settingsOpen = true;
    settings.classList.add('open');
    A.paintSettings && A.paintSettings();
    positionSettings();
    clearTimeout(A.menuTimer);
  }
  function closeSettings() {
    A.settingsOpen = false;
    settings.classList.remove('open');
  }""",
"""  function openSettings() {
    if (!settingsBuilt) buildSettings();
    A.settingsOpen = true;
    settings.classList.add('open');
    A.paintSettings && A.paintSettings();
    positionSettings();
    clearTimeout(A.menuTimer);
    window.fsd.setFocusable(true);
  }
  function closeSettings() {
    A.settingsOpen = false;
    settings.classList.remove('open');
    if (A.cfg.noActivate) window.fsd.setFocusable(false);
  }""")

# 暂停 / 恢复
rep("""  /* ---------------- 初始化 ---------------- */""",
"""  /* ---------------- 暂停 / 恢复（隐藏、全屏） ---------------- */
  function pausePet() {
    A.paused = true;
    A.mode = 'idle';
    clearIdleTimers();
    stopAudio();
    hideBubble();
    hideMouth();
    try { vA.pause(); vB.pause(); } catch (e) {}
  }
  function resumePet() {
    if (!A.paused) return;
    A.paused = false;
    if (A.mode === 'sleep') return;
    A.mode = 'idle';
    playClip(pick(idlePool()), { loop: true }).then(() => scheduleIdle());
  }

  /* ---------------- 初始化 ---------------- */""")

# 各处加 paused 守卫
rep("    if (A.mode !== 'idle' || !A.awake) return;\n    const meta = A.layer.currentMeta;",
    "    if (A.mode !== 'idle' || !A.awake || A.paused) return;\n    const meta = A.layer.currentMeta;")
rep("      if (A.mode !== 'idle' || !A.awake) return;\n      if (A.menuOpen || A.settingsOpen) { scheduleIdle(); return; }",
    "      if (A.mode !== 'idle' || !A.awake || A.paused) return;\n      if (A.menuOpen || A.settingsOpen) { scheduleIdle(); return; }")
rep("      if (A.mode !== 'idle' || !A.awake || A.menuOpen || A.settingsOpen) return;\n      const meta = A.layer.currentMeta;",
    "      if (A.mode !== 'idle' || !A.awake || A.paused || A.menuOpen || A.settingsOpen) return;\n      const meta = A.layer.currentMeta;")
rep("      if (A.mode !== 'idle' || !A.awake || A.menuOpen || A.settingsOpen) return;\n      if (Math.random() < 0.45) return;",
    "      if (A.mode !== 'idle' || !A.awake || A.paused || A.menuOpen || A.settingsOpen) return;\n      if (Math.random() < 0.45) return;")
rep("      if (A.mode !== 'idle' || !A.awake || drunkTier() !== 'C') return;",
    "      if (A.mode !== 'idle' || !A.awake || A.paused || drunkTier() !== 'C') return;")
rep("  async function actTalk(voiceArg) {\n    if (A.mode !== 'idle' || !A.awake) return;",
    "  async function actTalk(voiceArg) {\n    if (A.mode !== 'idle' || !A.awake || A.paused) return;")

# 初始化：保存 displays、注册暂停事件
rep("""    const init = await window.fsd.init();
    A.cfg = init.cfg;
    A.drunk = init.cfg.drunk || 0;""",
"""    const init = await window.fsd.init();
    A.cfg = init.cfg;
    A.displays = init.displays || [];
    A.drunk = init.cfg.drunk || 0;""")
rep("""    window.fsd.on('cursor', onCursor);
    window.fsd.on('open-settings', () => openSettings());""",
"""    window.fsd.on('cursor', onCursor);
    window.fsd.on('open-settings', () => openSettings());
    window.fsd.on('pet-pause', () => pausePet());
    window.fsd.on('pet-resume', () => resumePet());""")

open(p, "w", encoding="utf-8").write(s)
print("renderer patched, size", len(s))
