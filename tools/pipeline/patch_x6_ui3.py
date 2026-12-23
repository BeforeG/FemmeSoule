# -*- coding: utf-8 -*-
# 用 ui3 官方 UI 素材优化对决/音乐控件
p = r"app/renderer/index.html"
s = open(p, encoding="utf-8").read()
s = s.replace("""    <div id="musicCtl">
      <button class="mc-btn" id="mcPrev" title="上一首">‹</button>
      <button class="mc-btn" id="mcPlay" title="暂停 / 继续">❚❚</button>
      <button class="mc-btn" id="mcNext" title="下一首">›</button>
    </div>""",
"""    <div id="musicCtl">
      <button class="mc-btn" id="mcPrev" title="上一首"><img src="../assets/ui3/music_prev.png" alt=""></button>
      <button class="mc-btn" id="mcPlay" title="暂停 / 继续"><img src="../assets/ui3/music_pause.png" alt=""></button>
      <button class="mc-btn" id="mcNext" title="下一首"><img src="../assets/ui3/music_next.png" alt=""></button>
    </div>""")
open(p,"w",encoding="utf-8").write(s)

p = r"app/renderer/style.css"
s = open(p, encoding="utf-8").read()
# 音乐按钮官方图标
s = s.replace("""#musicCtl .mc-btn {
  width: 17px;
  height: 17px;
  padding: 0;
  border: 1px solid rgba(255,255,255,.22);
  background: url("../assets/m3/ui/btn_small_normal.png") center / 100% 100% no-repeat, rgba(12,8,14,.55);
  color: var(--bone);
  font-family: var(--font-ui);
  font-size: 9px;
  line-height: 15px;
  text-align: center;
  cursor: pointer;
  text-shadow: 0 0 3px rgba(0,0,0,.9);
}
#musicCtl .mc-btn:hover { background-image: url("../assets/m3/ui/btn_small_hover.png"); color: #fff; border-color: var(--pink-dim); }
#musicCtl .mc-btn:active { background-image: url("../assets/m3/ui/btn_small_press.png"); }""",
"""#musicCtl .mc-btn {
  width: 18px;
  height: 18px;
  padding: 0;
  border: 1px solid rgba(255,255,255,.18);
  background: rgba(12,8,14,.55);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}
#musicCtl .mc-btn img { width: 100%; height: 100%; display: block; pointer-events: none; }
#musicCtl .mc-btn:hover { border-color: var(--pink-dim); background: rgba(255,86,166,.20); }
#musicCtl .mc-btn:active { background: rgba(255,86,166,.35); }""")

# 对决架子 / 结果框 / 按钮 官方 9-slice
s = s.replace("""#battle .btl-shelf {
  background: url("../assets/m3/ui/hand_panel_3w.png") center / 100% 100% no-repeat;
}""",
"""#battle .btl-shelf {
  box-sizing: border-box;
  border-style: solid;
  border-color: transparent;
  border-image-source: url("../assets/ui3/shelf_frame.png");
  border-image-slice: 44 52 80 52 fill;
  border-image-width: 1;
  border-image-repeat: stretch;
  background: rgba(16,9,14,.30);
}""")
s = s.replace("""#battle .btl-btn {
  padding: 2px 9px;
  border: 1px solid rgba(255,255,255,.16);
  background: url("../assets/m3/ui/btn_small_normal.png") center / 100% 100% no-repeat, rgba(12,8,14,.55);
  color: var(--bone-dim);
  font-family: var(--font-ui);
  font-size: 10px;
  cursor: pointer;
  letter-spacing: .5px;
  white-space: nowrap;
}
#battle .btl-btn:hover { background-image: url("../assets/m3/ui/btn_small_hover.png"); color: #fff; border-color: var(--pink-dim); }
#battle .btl-btn:active { background-image: url("../assets/m3/ui/btn_small_press.png"); }""",
"""#battle .btl-btn {
  padding: 2px 9px;
  border: 0;
  background: url("../assets/ui3/btn_normal.png") center / 100% 100% no-repeat;
  color: #f2e9f4;
  font-family: var(--font-ui);
  font-size: 10px;
  cursor: pointer;
  letter-spacing: .5px;
  white-space: nowrap;
  text-shadow: 0 0 3px rgba(0,0,0,.8);
}
#battle .btl-btn:hover { background-image: url("../assets/ui3/btn_hover.png"); }
#battle .btl-btn:active { background-image: url("../assets/ui3/btn_press.png"); }""")
s = s.replace("""#battle .btl-result {
  display: none;
  left: 8%; right: 8%;
  padding: 14px 18px 16px;
  background: url("../assets/m3/ui/heading_frame.png") center / 100% 100% no-repeat;
  text-align: center;
  z-index: 3;
}""",
"""#battle .btl-result {
  display: none;
  left: 8%; right: 8%;
  padding: 14px 18px 16px;
  box-sizing: border-box;
  border-style: solid;
  border-color: transparent;
  border-image-source: url("../assets/ui3/result_frame.png");
  border-image-slice: 43 fill;
  border-image-width: 1;
  background: rgba(20,10,18,.30);
  text-align: center;
  z-index: 3;
}""")
s = s.replace("""#battle .btl-result .btl-r-title { font-family: var(--font-dialog); color: var(--pink); letter-spacing: 6px; margin-bottom: 4px; }""",
"""#battle .btl-result .btl-r-title {
  font-family: var(--font-dialog);
  color: #ffe9f3;
  letter-spacing: 6px;
  margin: 0 auto 6px;
  padding: 2px 0;
  background: url("../assets/ui3/result_heading.png") center / 100% 100% no-repeat;
  text-shadow: 0 0 6px rgba(255,60,150,.8), 0 0 2px #000;
}""")
s += """

/* 酒杯度数小图标 */
#battle .btl-cup .deg img,
#battle .btl-shelf-bottle .deg img {
  width: 1em;
  height: 1em;
  vertical-align: -0.12em;
  margin-right: 1px;
  filter: drop-shadow(0 0 2px rgba(0,0,0,.8));
}
"""
open(p,"w",encoding="utf-8").write(s)
print("ui3 css")
