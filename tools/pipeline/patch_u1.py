# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    assert old in s, "MISS " + old[:70]
    s = s.replace(old, new)

# ---------- 口型：只有 idle/talk 才显示 ----------
rep("""    if (A.paused || !v || v.paused || v.ended || !meta || !meta.mouth || !v.env || !v.env.length) {""",
"""    const talkMode = A.mode === 'idle' || A.mode === 'talk';
    if (!talkMode || A.paused || !v || v.paused || v.ended || !meta || !meta.mouth || !v.env || !v.env.length) {""")

# ---------- 布局里更新 picker 位置 ----------
rep("""    if (A.musicOpen) positionMusicPanel();""",
"""    if (A.musicOpen) positionMusicPanel();
    if (A.pickerOpen) positionPicker();""")

# ---------- 动作/台词选择器模块 ----------
rep("""  /* ================= 交互列表 ================= */""",
"""  /* ================= 动作 / 台词选择器 ================= */
  const GROUP_ZH = {
    idle: '待机', idle_b: '微醺待机', idle_c: '烂醉幻觉', blink: '眨眼',
    action: '动作', drink: '喝酒', cheers: '干杯', puke: '呕吐',
    result: '结算', win: '胜利', yes: '应答', rule: '规则', logo: 'Logo', cutin: '演出',
  };
  let pickerBuilt = false;

  function buildPicker() {
    picker.innerHTML = `<div class="pk-head"><span id="pkTitle">动作库</span><span class="cnt" id="pkCount"></span><span class="close" id="pkClose">✕</span></div>
      <input class="pk-search" id="pkSearch" placeholder="搜索…">
      <div class="pk-tabs" id="pkTabs"></div>
      <div class="pk-list" id="pkList"></div>
      <div class="pk-foot"><span id="pkHint">点一个就播放</span><span id="pkModeHint"></span></div>`;
    picker.querySelector('#pkClose').onclick = closePicker;
    picker.querySelector('#pkSearch').addEventListener('input', (e) => {
      A.pickerFilter = e.target.value.trim().toLowerCase();
      renderPickerList();
    });
    A.pickerBuilt = true;
  }

  function openPicker(mode) {
    if (!pickerBuilt) buildPicker();
    closeShelf(); closeMusicPanel(); closeSettings();
    A.pickerOpen = true;
    A.pickerMode = mode;
    A.pickerFilter = '';
    A.pickerCat = 'all';
    picker.classList.add('open');
    picker.style.zoom = A.uiScale;
    picker.querySelector('#pkSearch').value = '';
    renderPicker();
    positionPicker();
    window.fsd.setFocusable(true);
    setTimeout(() => { try { picker.querySelector('#pkSearch').focus({ preventScroll: true }); } catch (e) { } }, 60);
  }

  function closePicker() {
    if (!A.pickerOpen) return;
    A.pickerOpen = false;
    picker.classList.remove('open');
    if (A.cfg.noActivate && !A.settingsOpen && !A.shelfOpen && !A.musicOpen) window.fsd.setFocusable(false);
  }

  function positionPicker() {
    if (!A.layout) return;
    const r = picker.getBoundingClientRect();
    const w = r.width || 440, h = r.height || 460;
    picker.style.left = clamp(Math.round((A.layout.winW - w) / 2), 6, A.layout.winW - w - 6) + 'px';
    picker.style.top = clamp(Math.round(A.layout.topSpace * 0.06), 6, Math.max(6, A.layout.winH - h - 6)) + 'px';
  }

  function renderPicker() {
    const isAct = A.pickerMode === 'actions';
    picker.querySelector('#pkTitle').textContent = isAct ? '动作库' : '台词库';
    picker.querySelector('#pkSearch').placeholder = isAct ? '搜索动作名…' : '搜索台词 / 语音 ID…';
    picker.querySelector('#pkModeHint').textContent = isAct ? '播放完自动回待机' : '选中即播放';
    renderPickerTabs();
    renderPickerList();
  }

  function pickerCats() {
    if (A.pickerMode === 'actions') {
      const order = ['idle', 'idle_b', 'idle_c', 'blink', 'action', 'drink', 'cheers', 'puke', 'result', 'win', 'yes', 'rule', 'logo'];
      const gs = [...new Set(Object.keys(A.clips).map(k => A.clips[k].group))];
      gs.sort((a, b) => {
        const ia = order.indexOf(a), ib = order.indexOf(b);
        return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
      });
      return gs.map(g => ({ key: g, label: GROUP_ZH[g] || g, n: Object.keys(A.clips).filter(k => A.clips[k].group === g).length }));
    }
    const counts = new Map();
    A.voices.forEach(v => counts.set(v.cat, (counts.get(v.cat) || 0) + 1));
    const pref = ['BAR_TALK', 'BATTLE', 'SYS', 'BAR_F'];
    const cats = [...counts.keys()].sort((a, b) => {
      const ia = pref.indexOf(a), ib = pref.indexOf(b);
      if (ia >= 0 || ib >= 0) return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
      return counts.get(b) - counts.get(a);
    });
    return cats.map(c => ({ key: c, label: c, n: counts.get(c) }));
  }

  function renderPickerTabs() {
    const tabs = picker.querySelector('#pkTabs');
    const cats = pickerCats();
    const total = A.pickerMode === 'actions' ? Object.keys(A.clips).length : A.voices.length;
    const all = [{ key: 'all', label: '全部', n: total }, ...cats];
    tabs.innerHTML = all.map(c =>
      `<span class="pk-tab${A.pickerCat === c.key ? ' on' : ''}" data-cat="${c.key}">${c.label}<span style="opacity:.5"> ${c.n}</span></span>`
    ).join('');
    tabs.querySelectorAll('.pk-tab').forEach(el => {
      el.onclick = () => { A.pickerCat = el.dataset.cat; renderPickerTabs(); renderPickerList(); };
    });
  }

  function renderPickerList() {
    const list = picker.querySelector('#pkList');
    const q = A.pickerFilter;
    let html = '';
    let n = 0;
    if (A.pickerMode === 'actions') {
      Object.keys(A.clips).sort().forEach(name => {
        const c = A.clips[name];
        if (A.pickerCat !== 'all' && c.group !== A.pickerCat) return;
        const zh = GROUP_ZH[c.group] || c.group;
        const text = (name + ' ' + zh).toLowerCase();
        if (q && !text.includes(q)) return;
        n++;
        const tag = c.mode === 'full' ? '演出' : '原地';
        html += `<div class="pk-item" data-name="${name}"><span class="pk-main">${name}</span><span class="pk-tag">${zh}·${tag}</span><span class="pk-meta">${(c.duration || 0).toFixed(2)}s</span></div>`;
      });
    } else {
      A.voices.forEach(v => {
        if (A.pickerCat !== 'all' && v.cat !== A.pickerCat) return;
        const zh = (v.zh || '').trim();
        const text = (zh || v.ja || '');
        if (q && !(v.id.toLowerCase().includes(q) || text.toLowerCase().includes(q))) return;
        n++;
        const shown = (text || v.id).replace(/\\s+/g, ' ').slice(0, 42);
        html += `<div class="pk-item" data-id="${v.id}"><span class="pk-main">${shown}</span><span class="pk-tag">${v.cat}</span><span class="pk-meta">${(v.dur || 0).toFixed(1)}s</span></div>`;
      });
    }
    list.innerHTML = html || '<div class="pk-item" style="cursor:default;color:#777">没有匹配项</div>';
    picker.querySelector('#pkCount').textContent = n + ' 项';
    list.querySelectorAll('.pk-item[data-name]').forEach(el => {
      el.onclick = () => playActionFromPicker(el.dataset.name);
    });
    list.querySelectorAll('.pk-item[data-id]').forEach(el => {
      el.onclick = () => playVoiceFromPicker(el.dataset.id);
    });
  }

  async function playActionFromPicker(name) {
    if (!A.clips[name]) return;
    closePicker();
    interrupt();
    const seq = A.actionSeq;
    A.mode = 'action';
    const meta = A.clips[name];
    if (meta.mode === 'full') {
      await playCutin(name, seq);
    } else {
      await switchClip(name, { loop: !!meta.loop, fade: 200 });
      if (meta.loop) await wait(3600);
      else await wait(meta.duration * 1000 + 120);
    }
    if (seq !== A.actionSeq) return;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    resumeIdleOrDance();
  }

  async function playVoiceFromPicker(id) {
    const v = A.voiceById.get(id);
    if (!v) return;
    closePicker();
    interrupt();
    const seq = A.actionSeq;
    A.mode = 'talk';
    await ensureTalkableIdle(seq);
    if (seq !== A.actionSeq) return;
    await say(v, { minMs: 2600 });
    if (seq !== A.actionSeq) return;
    resumeIdleOrDance();
  }

  /* ================= 交互列表 ================= */""")

# ---------- 菜单项 ----------
rep("""    { id: 'music', label: '音乐', sub: '›' },""",
"""    { id: 'music', label: '音乐', sub: '›' },
    { id: 'actions', label: '动作', sub: '›' },
    { id: 'voices', label: '台词', sub: '›' },""")

rep("""    else if (id === 'music') openMusicPanel();""",
"""    else if (id === 'music') openMusicPanel();
    else if (id === 'actions') openPicker('actions');
    else if (id === 'voices') openPicker('voices');""")

# 打开其它面板/菜单时关掉 picker
rep("""  function openMenu(x, y) {
    closeShelf(); closeMusicPanel();""",
"""  function openMenu(x, y) {
    closeShelf(); closeMusicPanel(); closePicker();""")
rep("""  function openShelf() {
    if (!A.shelfBuilt) buildShelf();
    if (!A.drinks.length) return;
    closeMusicPanel();""",
"""  function openShelf() {
    if (!A.shelfBuilt) buildShelf();
    if (!A.drinks.length) return;
    closeMusicPanel(); closePicker();""")
rep("""  function openMusicPanel() {
    if (!A.musicBuilt) buildMusicPanel();
    if (!A.tracks.length) return;
    closeShelf(); closeSettings();""",
"""  function openMusicPanel() {
    if (!A.musicBuilt) buildMusicPanel();
    if (!A.tracks.length) return;
    closeShelf(); closeSettings(); closePicker();""")
rep("""  function openSettings() {
    if (!settingsBuilt) buildSettings();
    closeShelf(); closeMusicPanel();""",
"""  function openSettings() {
    if (!settingsBuilt) buildSettings();
    closeShelf(); closeMusicPanel(); closePicker();""")

# 命中 / 关闭面板的 UI 判定
rep("""    if (A.musicOpen && inRect(musicPanel, x, y)) return true;""",
"""    if (A.musicOpen && inRect(musicPanel, x, y)) return true;
    if (A.pickerOpen && inRect(picker, x, y)) return true;""")
rep("""        inRect(shelf, pos.x, pos.y) || inRect(musicPanel, pos.x, pos.y) ||
        inRect(musicBar, pos.x, pos.y);""",
"""        inRect(shelf, pos.x, pos.y) || inRect(musicPanel, pos.x, pos.y) ||
        inRect(picker, pos.x, pos.y) || inRect(musicBar, pos.x, pos.y);""")
rep("""      if (e.target.closest('#menu, #settings, #shelf, #musicPanel, #musicBar')) return;
      if (A.pendingHideFlow)""",
"""      if (e.target.closest('#menu, #settings, #shelf, #musicPanel, #picker, #musicBar')) return;
      if (A.pendingHideFlow)""")
rep("""        if (A.menuOpen) closeMenu();
        else if (A.settingsOpen) closeSettings();
        else if (A.shelfOpen) closeShelf();
        else if (A.musicOpen) closeMusicPanel();""",
"""        if (A.menuOpen) closeMenu();
        else if (A.settingsOpen) closeSettings();
        else if (A.shelfOpen) closeShelf();
        else if (A.musicOpen) closeMusicPanel();
        else if (A.pickerOpen) closePicker();""")
rep("""  function closeSettings() {
    if (!A.settingsOpen) return;
    A.settingsOpen = false;
    settings.classList.remove('open');
    if (A.cfg.noActivate && !A.shelfOpen && !A.musicOpen) window.fsd.setFocusable(false);
  }""",
"""  function closeSettings() {
    if (!A.settingsOpen) return;
    A.settingsOpen = false;
    settings.classList.remove('open');
    if (A.cfg.noActivate && !A.shelfOpen && !A.musicOpen && !A.pickerOpen) window.fsd.setFocusable(false);
  }""")

# 状态与调试钩子
rep("""      hidden: !!A.visHidden, pendingHide: !!A.pendingHideFlow, voicePlaying: !!(A.voiceAudio && !A.voiceAudio.paused),""",
"""      hidden: !!A.visHidden, pendingHide: !!A.pendingHideFlow, voicePlaying: !!(A.voiceAudio && !A.voiceAudio.paused),
      pickerOpen: !!A.pickerOpen, pickerMode: A.pickerMode || '',""")
rep("""    window.__fsdMouth = () => ({ opacity: mouth.style.opacity, top: mouth.style.top, left: mouth.style.left, img: mouth.src.split('/').pop() });""",
"""    window.__fsdMouth = () => ({ opacity: mouth.style.opacity, top: mouth.style.top, left: mouth.style.left, img: mouth.src.split('/').pop() });
    window.__fsdPicker = (mode) => openPicker(mode || 'actions');
    window.__fsdPickAction = (name) => playActionFromPicker(name);
    window.__fsdPickVoice = (id) => playVoiceFromPicker(id);""")

open(p, "w", encoding="utf-8").write(s)
print("picker patched", len(s))
