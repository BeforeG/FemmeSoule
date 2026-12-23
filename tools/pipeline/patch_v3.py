# -*- coding: utf-8 -*-
# preload：允许 drag-cancel 事件
p = r"app/preload.js"
s = open(p, encoding="utf-8").read()
s = s.replace("'pet-shown', 'pet-hide-request', 'pet-quit-request']",
              "'pet-shown', 'pet-hide-request', 'pet-quit-request', 'drag-cancel']")
open(p, "w", encoding="utf-8").write(s)
print("preload drag-cancel")

p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()

# 主进程强制结束拖动时，渲染层同步复位（不再回发 dragEnd）
s = s.replace("""    window.fsd.on('pet-shown', () => { if (A.awake) actWelcome(); });""",
"""    window.fsd.on('pet-shown', () => { if (A.awake) actWelcome(); });
    window.fsd.on('drag-cancel', () => {
      A.dragging = false;
      document.body.classList.remove('dragging');
      A.down = null;
      closeMenu();
    });""")

# 右键面板 = 关闭面板（给“叉不掉”多一条可靠出口）
s = s.replace("""    window.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      markInteraction();""",
"""    window.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      markInteraction();
      if (e.target.closest('#settings')) { closeSettings(); return; }
      if (e.target.closest('#shelf')) { closeShelf(); return; }
      if (e.target.closest('#musicPanel')) { closeMusicPanel(); return; }
      if (e.target.closest('#picker')) { closePicker(); return; }""")
open(p, "w", encoding="utf-8").write(s)
print("renderer panel close")

# CSS：放大面板关闭按钮的可点击区域
p = r"app/renderer/style.css"
s = open(p, encoding="utf-8").read()
s += """

/* 关闭按钮统一扩大到好点的面积（视觉不变） */
#settings .set-head .close,
#shelf .shelf-head .close,
#musicPanel .mp-head .close,
#picker .pk-head .close {
  padding: 7px 11px;
  margin: -7px -11px -7px 0;
  cursor: pointer;
}
"""
open(p, "w", encoding="utf-8").write(s)
print("css close target")
