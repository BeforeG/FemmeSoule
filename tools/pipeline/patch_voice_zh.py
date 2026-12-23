# -*- coding: utf-8 -*-
"""给 SYS 系统语音补上官方简中翻译（提取出的 SYS 文本 zh 为空，这里按日文原文人工对译）"""
import json

P = r"C:\Users\ASUS\Desktop\FemmeSoule\app\assets\voices.json"
ZH = {
    "SYS_STARTUP_000": "契约成立。",
    "SYS_STARTUP_010": "欢迎来到地狱。",
    "SYS_NEWGAME_000": "跨过此门者，将一切绝望都舍弃吧。",
    "SYS_CONTINUE_000": "一直、一直在等你哦。",
    "SYS_CONTINUE_010": "刚才一直在谁那里？",
    "SYS_CONTINUE_020": "比起现实，跟我在一起的地狱更好，对吧？",
    "SYS_SETTINGS_000": "设置。",
    "SYS_SETTINGS_010": "随你喜欢哦？",
    "SYS_SETTINGS_020": "按你的喜好来。",
    "SYS_SETTINGS_030": "想动哪里呢？",
    "SYS_EXIT_000": "……我就不行吗……？",
    "SYS_EXIT_010": "……还会再来陪我玩吧……？",
    "SYS_EXIT_020": "……我在地狱等你哦……？",
    "SYS_POSE_000": "怎么怎么？",
    "SYS_POSE_010": "怎么了？",
    "SYS_POSE_020": "好啊，我等你。",
    "SYS_POSE_030": "这是小休息呢。",
    "SYS_POSE_040": "在想事情吗？",
}
data = json.load(open(P, encoding="utf-8"))
n = 0
for v in data:
    if v["id"] in ZH and not (v.get("zh") or "").strip():
        v["zh"] = ZH[v["id"]]
        n += 1
json.dump(data, open(P, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("patched", n, "voices; total", len(data))
