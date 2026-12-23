# -*- coding: utf-8 -*-
p = r"docs/桌宠设计方案_v1.md"
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    assert old in s, old[:50]
    s = s.replace(old, new)

# 顶部加进度
rep("## 0. 一句话概念", """## 0. 一句话概念

> **进度（2026-12-12 凌晨）：M0 素材管线 + M1 桌宠壳已经跑起来了。**
> 实机截图见 `docs/images/M1_screens.png`，说明见 `docs/M1_桌宠壳报告.md`。
> 这一版已经按你的要求改成：**除角色/吧台/气泡/菜单外全透明、无紫色背景；右键只在角色身上出列表；所有 UI 用官方素材。**
""")

# 2.1 的紫色概念图换成实机截图
rep("![四种停靠形态设计示意](images/mockup_anchors.png)", "![M1 实机：待机 / 右键菜单 / 醉意值 / 设置](images/M1_screens.png)")
rep("![桌面主界面设计示意](images/mockup_main.png)", "![M1 实机：透明窗口 + 官方素材](images/m1_idle.png)")
rep("![官方待机动作动态预览](images/preview_idle.gif)", "![M0 预览：官方待机动作 + 绿幕抠像](images/preview_idle.gif)")

# 7.2 体积改成实测
rep("目标体积：动作 ~35MB、语音 ~35MB、CG ~80MB（可单独下载）、其余 ~10MB。",
    "实测体积（M0 产物）：动作 WebM 17MB、语音 Opus 24MB、命中遮罩 1.2MB、UI 0.8MB、嘴型 0.1MB = **约 43MB**（CG 留给后续，单独下载）。")

# 8 里程碑加状态
rep("| 阶段 | 交付 | 预计 |\n|---|---|---|",
"""| 阶段 | 交付 | 预计 |
|---|---|---|
| ~~M0 素材管线~~ | ✅ 已完成：54 个透明 WebM + 命中遮罩 + 709 条语音 + 官方 UI 套件 | — |
| ~~M1 桌面壳~~ | ✅ 已完成：透明窗口/点击穿透/拖动吸附/右键菜单/气泡说话/口型/醉意值/尺寸设置 | — |""")
rep("| **M2 酒系统** |", "| **M2 酒系统**（下一步） |")

open(p, "w", encoding="utf-8").write(s)
print("design doc updated")
