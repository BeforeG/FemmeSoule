# -*- coding: utf-8 -*-
"""把最新 app 源码/素材刷新进 release/FemmeSoule/resources/app （幂等）"""
import json, os, shutil, time

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
APP = os.path.join(ROOT, "app")
DST = os.path.join(ROOT, "release", "FemmeSoule", "resources", "app")
os.makedirs(DST, exist_ok=True)

# 1) 源码
for f in ["main.js", "preload.js", "win32.js", "ai.js", "ai_persona.js"]:
    shutil.copy2(os.path.join(APP, f), os.path.join(DST, f))
for d in ["renderer"]:
    src, out = os.path.join(APP, d), os.path.join(DST, d)
    if os.path.isdir(out):
        shutil.rmtree(out)
    shutil.copytree(src, out)

# 2) 素材
src_assets, out_assets = os.path.join(APP, "assets"), os.path.join(DST, "assets")
if os.path.isdir(out_assets):
    shutil.rmtree(out_assets)
shutil.copytree(src_assets, out_assets)

# 3) 生产版 package.json
pkg = json.load(open(os.path.join(APP, "package.json"), encoding="utf-8"))
prod = {
    "name": "femmesoule-desktop",
    "version": pkg.get("version", "0.1.0"),
    "private": True,
    "main": "main.js",
    "dependencies": {"koffi": pkg.get("dependencies", {}).get("koffi", "^2.16.4")},
}
json.dump(prod, open(os.path.join(DST, "package.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

# 4) koffi
src_k = os.path.join(APP, "node_modules", "koffi")
out_k = os.path.join(DST, "node_modules", "koffi")
if os.path.isdir(src_k):
    if os.path.isdir(out_k):
        shutil.rmtree(out_k)
    shutil.copytree(src_k, out_k)

# 5) 清掉不该带的
# 注意：绝不能清 release 的 .userdata。里面是用户真实 DeepSeek Key（DPAPI 加密）、
# 记忆和长期配置；只清开发产物。需要全新 userdata 时显式手动备份/删除。
for junk in [".userdata-crash", "debug.log"]:
    p = os.path.join(DST, junk)
    if os.path.isdir(p):
        shutil.rmtree(p, ignore_errors=True)
    elif os.path.exists(p):
        os.remove(p)

print("refreshed", DST)
total = 0
for r, _, fs in os.walk(DST):
    for f in fs:
        try:
            total += os.path.getsize(os.path.join(r, f))
        except OSError:
            pass
print("resources/app MB:", round(total / 1e6, 1))
