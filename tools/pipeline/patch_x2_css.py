# -*- coding: utf-8 -*-
"""对决 UI 重做：去掉大黑框；小酒瓶放吧台；大酒瓶放官方架子；全部按角色尺寸缩放"""
import re
p = r"app/renderer/style.css"
s = open(p, encoding="utf-8").read()

start = s.index("/* ================= 酒桌对决 ================= */")
end = s.index("/* ================= 收藏 ================= */")
new_css = r"""/* ================= 酒桌对决（无大黑框，官方 UI 元素） ================= */
#battle {
  position: absolute;
  inset: 0;
  z-index: 55;
  display: none;
  pointer-events: none;
  font-family: var(--font-ui);
}
#battle.open { display: block; }
#battle > * { position: absolute; pointer-events: auto; }
body.battle #pet { transform: translateY(-18px) scale(.985); transform-origin: 50% 100%; transition: transform 220ms ease; }

#battle .btl-hud {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 0 8px;
  background: linear-gradient(180deg, rgba(12,9,14,.86), rgba(10,8,12,.70));
  border: 1px solid rgba(255,86,166,.28);
  box-shadow: 0 2px 10px rgba(0,0,0,.45);
  color: var(--bone-dim);
  font-size: 11px;
  letter-spacing: .5px;
  white-space: nowrap;
}
#battle .btl-hud b { color: var(--pink); font-weight: 600; }
#battle .btl-hud .btl-mini {
  flex: 1;
  min-width: 26px;
  height: 4px;
  background: rgba(255,255,255,.10);
  border-radius: 2px;
  overflow: hidden;
}
#battle .btl-hud .btl-mini i { display: block; height: 100%; width: 0%; background: linear-gradient(90deg, #ff56a6, #ffb3d6); }
#battle .btl-hud .btl-close { margin-left: auto; cursor: pointer; color: var(--grey); font-size: 13px; }
#battle .btl-hud .btl-close:hover { color: var(--pink); }
#battle .btl-msg {
  padding: 1px 8px;
  background: rgba(10,8,12,.58);
  border-left: 2px solid rgba(255,86,166,.6);
  color: var(--bone);
  font-family: var(--font-dialog);
  font-size: 12px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 三个大酒瓶：官方酒架/手牌框做背景 */
#battle .btl-shelf {
  background: url("../assets/m3/ui/hand_panel_3w.png") center / 100% 100% no-repeat;
}
#battle .btl-shelf .btl-shelf-label {
  text-align: center;
  color: var(--grey);
  letter-spacing: 2px;
}
#battle .btl-shelf .btl-shelf-row {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 62%;
}
#battle .btl-shelf .btl-shelf-bottle { text-align: center; position: relative; }
#battle .btl-shelf .btl-shelf-bottle img { display: block; margin: 0 auto; filter: drop-shadow(0 2px 5px rgba(0,0,0,.6)); }
#battle .btl-shelf .btl-shelf-bottle .deg { color: var(--pink); font-size: 9px; }
#battle .btl-shelf .btl-shelf-bottle.hidden img { opacity: .35; filter: grayscale(1) brightness(.6); }
#battle .btl-shelf .btl-shelf-bottle .q { color: var(--grey); font-size: 10px; }

/* 小酒瓶：直接站在吧台上 */
#battle .btl-cups { display: flex; justify-content: space-around; align-items: flex-end; }
#battle .btl-cup { position: relative; text-align: center; cursor: pointer; transition: transform 120ms ease; }
#battle .btl-cup:hover { transform: translateY(-4px); }
#battle .btl-cup img { display: block; margin: 0 auto; filter: drop-shadow(0 3px 5px rgba(0,0,0,.55)); }
#battle .btl-cup .deg { color: var(--grey); font-size: 9px; }
#battle .btl-cup.revealed .deg { color: var(--pink); }
#battle .btl-cup.picked { outline: 1px solid rgba(255,86,166,.9); outline-offset: 2px; border-radius: 3px; }
#battle .btl-cup.hidden img { opacity: .8; }

/* 手牌 */
#battle .btl-hand { display: flex; justify-content: flex-start; align-items: flex-end; gap: 4px; }
#battle .btl-card { cursor: pointer; transition: transform 120ms ease; }
#battle .btl-card img { width: 100%; display: block; border-radius: 2px; box-shadow: 0 2px 6px rgba(0,0,0,.55); }
#battle .btl-card:hover { transform: translateY(-5px); }
#battle .btl-card .cname { text-align: center; color: var(--bone-dim); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
#battle .btl-card.disabled { opacity: .35; pointer-events: none; }

/* 小按钮：官方小按钮底 */
#battle .btl-actions { display: flex; gap: 4px; justify-content: flex-end; }
#battle .btl-btn {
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
#battle .btl-btn:active { background-image: url("../assets/m3/ui/btn_small_press.png"); }
#battle .btl-btn:disabled { opacity: .3; pointer-events: none; }

/* 结果：官方标题框，不用大黑框 */
#battle .btl-result {
  display: none;
  left: 8%; right: 8%;
  padding: 14px 18px 16px;
  background: url("../assets/m3/ui/heading_frame.png") center / 100% 100% no-repeat;
  text-align: center;
  z-index: 3;
}
#battle .btl-result.show { display: block; }
#battle .btl-result .btl-r-title { font-family: var(--font-dialog); color: var(--pink); letter-spacing: 6px; margin-bottom: 4px; }
#battle .btl-result .btl-r-sub { color: var(--bone-dim); line-height: 1.55; margin-bottom: 8px; }
#battle .btl-result .btl-r-btns { display: flex; justify-content: center; gap: 6px; }

"""
s = s[:start] + new_css + s[end:]
open(p, "w", encoding="utf-8").write(s)
print("battle css replaced")
