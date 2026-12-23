# -*- coding: utf-8 -*-
p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    assert old in s, "MISS " + old[:60]
    s = s.replace(old, new)

# 去掉 idle 调试日志
rep("""    const waitMs = customDelay != null ? customDelay : Math.max(1800, dur * rand(2.0, 3.6));
    console.log('[idle] schedule in', Math.round(waitMs), 'ms');
    A.timers.idle = setTimeout(async () => {
      if (!A.awake || A.paused || A.mode !== 'idle' || A.music.playing) { console.log('[idle] skip', A.awake, A.paused, A.mode, A.music.playing); return; }
      if (A.menuOpen || A.settingsOpen || A.shelfOpen || A.musicOpen) { scheduleIdle(1000); return; }
      const pool = idleCandidates().filter(k => k !== A.layer.current);
      const next = pool.length ? pick(pool) : A.layer.current;
      console.log('[idle] switch ->', next, 'from', A.layer.current);
      await switchClip(next, { loop: true, fade: 340 });
      console.log('[idle] switched, mode=', A.mode);
      if (A.mode === 'idle') scheduleIdle();
    }, waitMs);""",
"""    const waitMs = customDelay != null ? customDelay : Math.max(1800, dur * rand(2.0, 3.6));
    A.timers.idle = setTimeout(async () => {
      if (!A.awake || A.paused || A.mode !== 'idle' || A.music.playing) return;
      if (A.menuOpen || A.settingsOpen || A.shelfOpen || A.musicOpen) { scheduleIdle(1000); return; }
      const pool = idleCandidates().filter(k => k !== A.layer.current);
      const next = pool.length ? pick(pool) : A.layer.current;
      await switchClip(next, { loop: true, fade: 340 });
      if (A.mode === 'idle') scheduleIdle();
    }, waitMs);""")

# 待机安全网：万一某条链路把 idle 定时器清掉，5 秒内自动补上
rep("""  /* ================= 气泡 ================= */""",
"""  // 安全网：idle 模式却没有排下一次切动作时，自动补
  setInterval(() => {
    if (A.mode !== 'idle' || !A.awake || A.paused || A.music.playing) return;
    if (A.menuOpen || A.settingsOpen || A.shelfOpen || A.musicOpen) return;
    if (!A.timers.idle) scheduleIdle(2200);
  }, 5000);

  /* ================= 气泡 ================= */""")

# 喝酒前偶尔先做个"提议"小动作（官方 SUGGEST），再喝
rep("""    const meta = clip ? A.clips[clip] : null;
    const playing = clip ? (cutin ? playCutin(clip, seq) : switchClip(clip, { loop: false, fade: 180 })) : Promise.resolve(false);""",
"""    const meta = clip ? A.clips[clip] : null;
    const playAction = async () => {
      if (A.clips['SUGGEST_A_TYPEA'] && Math.random() < 0.35) {
        await switchClip('SUGGEST_A_TYPEA', { loop: false, fade: 140 });
        if (seq !== A.actionSeq) return false;
        await wait(560);
      }
      return cutin ? playCutin(clip, seq) : switchClip(clip, { loop: false, fade: 180 });
    };
    const playing = clip ? playAction() : Promise.resolve(false);""")

open(p, "w", encoding="utf-8").write(s)
print("renderer patched")

# CSS：音乐进度条更明显
p = r"app/renderer/style.css"
s = open(p, encoding="utf-8").read()
s = s.replace("""#musicBar {
  position: absolute;
  display: none;
  align-items: center;
  height: 12px;
  z-index: 22;
  pointer-events: auto;
  opacity: 0;
  transition: opacity 220ms linear;
}""",
"""#musicBar {
  position: absolute;
  display: none;
  align-items: center;
  height: 20px;
  z-index: 22;
  pointer-events: auto;
  opacity: 0;
  transition: opacity 220ms linear;
  cursor: pointer;
}
#musicBar::before {
  content: "";
  position: absolute;
  left: -6px; right: -6px; top: 4px;
  height: 14px;
  background: rgba(8, 6, 10, .38);
  border-radius: 7px;
}""")
s = s.replace("""#musicBar .mb-track {
  position: absolute;
  left: 0; right: 0; top: 5px;
  height: 2px;
  background: url("../assets/ui/divider.png") center / 100% 2px no-repeat;
  opacity: .45;
}""",
"""#musicBar .mb-track {
  position: absolute;
  left: 0; right: 0; top: 8px;
  height: 3px;
  background: url("../assets/ui/divider.png") center / 100% 3px no-repeat;
  opacity: .8;
}""")
s = s.replace("""#musicBar .mb-fill {
  position: absolute;
  left: 0; top: 4px;
  height: 4px;
  width: 0%;
  background: linear-gradient(90deg, rgba(255,86,166,.55), #ff56a6);
  box-shadow: 0 0 8px rgba(255,86,166,.8);
  border-radius: 2px;
  pointer-events: none;
}""",
"""#musicBar .mb-fill {
  position: absolute;
  left: 0; top: 7px;
  height: 5px;
  width: 0%;
  background: linear-gradient(90deg, rgba(255,86,166,.6), #ff7ab8);
  box-shadow: 0 0 10px rgba(255,86,166,.95);
  border-radius: 3px;
  pointer-events: none;
}""")
s = s.replace("""#musicBar .mb-thumb {
  position: absolute;
  top: -8px;
  width: 14px;
  height: 14px;
  margin-left: -7px;""",
"""#musicBar .mb-thumb {
  position: absolute;
  top: -6px;
  width: 18px;
  height: 18px;
  margin-left: -9px;""")
open(p, "w", encoding="utf-8").write(s)
print("css patched")
