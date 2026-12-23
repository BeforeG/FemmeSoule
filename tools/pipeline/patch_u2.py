# -*- coding: utf-8 -*-
p = r"app/main.js"
s = open(p, encoding="utf-8").read()
s = s.replace("const FLASHTEST = process.argv.includes('--flashtest');",
              "const FLASHTEST = process.argv.includes('--flashtest');\nconst WINTEST = process.argv.includes('--wintest');")
s = s.replace("  if (FLASHTEST) runFlashTest();",
              "  if (FLASHTEST) runFlashTest();\n  if (WINTEST) runWinTest();")
s = s.replace("""/* ---------------- flash test (dev) ---------------- */""",
"""/* ---------------- window robustness test (dev) ---------------- */
async function runWinTest() {
  await new Promise(r => setTimeout(r, 4200));
  const snap = async (tag) => {
    const st = {
      tag, visible: win.isVisible(), minimized: win.isMinimized(),
      top: win.isAlwaysOnTop(), bounds: win.getBounds(), interactive,
    };
    console.log('WINTEST', JSON.stringify(st));
    return st;
  };
  await snap('baseline');
  console.log('WINTEST minimize...');
  try { win.minimize(); } catch (e) { console.log('WINTEST minimize err', e.message); }
  await new Promise(r => setTimeout(r, 2600));
  await snap('after-minimize');
  console.log('WINTEST drop always-on-top...');
  try { win.setAlwaysOnTop(false); } catch (e) { }
  await new Promise(r => setTimeout(r, 2600));
  await snap('after-top-drop');
  console.log('WINTEST hide unexpectedly...');
  try { win.hide(); } catch (e) { }
  await new Promise(r => setTimeout(r, 2600));
  await snap('after-hide');
  console.log('WINTEST done');
  hardQuit();
}

/* ---------------- flash test (dev) ---------------- */""")
open(p, "w", encoding="utf-8").write(s)
print("wintest added")

p = r"app/renderer/app.js"
s = open(p, encoding="utf-8").read()
old = "    result: '结算', win: '胜利', yes: '应答', rule: '规则', logo: 'Logo', cutin: '演出',"
new = old + "\n    bow: '鞠躬', shuffle: '律动', suggest: '提议',"
assert old in s
s = s.replace(old, new)
open(p, "w", encoding="utf-8").write(s)
print("group labels")
