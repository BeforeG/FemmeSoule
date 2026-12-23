# -*- coding: utf-8 -*-
"""Build MP4 contact sheets (green-screen game assets), separate from GIF sheets."""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
MF = os.path.join(ROOT, "research", "assets", "_work", "mp4frames")
PROBE = os.path.join(ROOT, "research", "assets", "_scripts", "mp4_probe.json")
MOT = os.path.join(ROOT, "research", "assets", "mp4_motion.json")
OUT = os.path.join(ROOT, "research", "assets", "contactsheets")
F_CN = r"C:\Windows\Fonts\Deng.ttf"
F_EN = r"C:\Windows\Fonts\arial.ttf"

FAM_ORDER = [
    # idle / standby
    "T_FAM_STANDBY_A_TYPEA_01", "T_FAM_STANDBY_A_TYPEA_02", "T_FAM_STANDBY_A_TYPEA_03",
    "T_FAM_STANDBY_A_TYPEA_04", "T_FAM_STANDBY_A_TYPEA_05", "T_FAM_STANDBY_A_TYPEA_06",
    "T_FAM_STANDBY_A_TYPEA_07", "T_FAM_STANDBY_A_TYPEA_08", "T_FAM_STANDBY_A_TYPEA_09",
    "T_FAM_STANDBY_A_TYPEA_10", "T_FAM_STANDBY_A_TYPEA_11", "T_FAM_STANDBY_A_TYPEA_12",
    "T_FAM_STANDBY_A_TYPEA_13", "T_FAM_STANDBY_A_TYPEA_14", "T_FAM_STANDBY_A_TYPEA_15",
    "T_FAM_STANDBY_A_TYPEA_MABATAKI", "T_FAM_STANDBY_A_TYPEA_CLOSE",
    "T_FAM_STANDBY_A_TYPEB", "T_FAM_STANDBY_A_TYPEB_02", "T_FAM_STANDBY_A_TYPEC_01",
    "T_FAM_STANDBY_A_TYPEC_03", "T_FAM_STANDBY_A_TYPEC_04", "T_FAM_STANDBY_A_TYPEC_05",
    "T_FAM_STANDBY_A_TYPEC_06", "T_FAM_STANDBY_A_TYPEC_07",
    # drink
    "T_FAM_DRINK_A_TYPEA_01", "T_FAM_DRINK_A_TYPEA_02", "T_FAM_DRINK_A_TYPEC_01",
    "T_FAM_DRINK_A_TYPEC_02", "T_FAM_DRINK_B_TYPEA_01", "T_FAM_DRINK_B_TYPEA_02",
    "T_FAM_DRINK_A_KEY",
    # cheers
    "T_FAM_CHEERS_A_TYPEA", "T_FAM_CHEERS_A_TYPEA_Still", "T_FAM_CHEERS_A_TYPEB",
    "T_FAM_CHEERS_A_TYPEC_01", "T_FAM_CHEERS_A_TYPEC_02",
    # suggest/yes/bow/shuffle/result/win/puke
    "T_FAM_SUGGEST_A_TYPEA", "T_FAM_SUGGEST_A_TYPEB", "T_FAM_SUGGEST_A_TYPEC",
    "T_FAM_YES_A_TYPEA", "T_FAM_YES_A_TYPEB", "T_FAM_YES_A_TYPEC",
    "T_FAM_BOW_A", "T_FAM_SHUFFLE_A_TYPEB",
    "T_FAM_RESULT_A_TYPEA_02", "T_FAM_RESULT_A_TYPEB_02", "T_FAM_RESULT_A_TYPEC",
    "T_FAM_WIN_A_TYPEB", "T_FAM_PUKE_A_03", "T_FAM_PUKE_A_04", "T_FAM_PUKE_A_05",
    "T_FAM_PUKE_A_06", "T_FAM_RULE_CUTIN",
]

def load_probe():
    return json.load(open(PROBE, encoding="utf-8"))

def load_motion():
    return json.load(open(MOT, encoding="utf-8"))

def tiles_for(group, base, probe):
    d = os.path.join(MF, group, base)
    if not os.path.isdir(d):
        return []
    names = ["p00", "p25", "p50", "p75", "p100"] if group == "Fam" else ["p00", "p50", "p100"]
    out = []
    for nm in names:
        p = os.path.join(d, nm + ".png")
        if os.path.exists(p):
            out.append((nm, Image.open(p).convert("RGB")))
    return out

def main():
    probe = load_probe()
    motion = load_motion()
    os.makedirs(OUT, exist_ok=True)
    TW, TH = 200, 112
    ROW_H = TH + 26
    LABEL_W = 330

    def sheet(rows, title, fname, cols_tiles=5):
        W = LABEL_W + cols_tiles * TW + 12
        H = 58 + len(rows) * ROW_H + 10
        im = Image.new("RGB", (W, H), (22, 22, 26))
        d = ImageDraw.Draw(im)
        f_t = ImageFont.truetype(F_CN, 24)
        f_n = ImageFont.truetype(F_EN, 13)
        f_m = ImageFont.truetype(F_EN, 12)
        f_tile = ImageFont.truetype(F_EN, 11)
        d.text((12, 12), title, font=f_t, fill=(255, 236, 150))
        y = 58
        for label, meta, group, base in rows:
            d.rectangle([0, y, LABEL_W - 4, y + ROW_H - 3], fill=(34, 34, 40))
            d.text((8, y + 5), label, font=f_n, fill=(235, 235, 245))
            d.text((8, y + 22), meta, font=f_m, fill=(150, 205, 165))
            d.text((8, y + 38), base, font=f_m, fill=(140, 145, 160))
            ts = tiles_for(group, base, probe)
            for j, (nm, tile) in enumerate(ts):
                x = LABEL_W + j * TW
                im.paste(tile.resize((TW - 4, TH - 4), Image.LANCZOS), (x, y + 4))
                d.rectangle([x, y + 4, x + TW - 5, y + TH - 2], outline=(70, 70, 80))
                d.rectangle([x, y + 4, x + TW - 5, y + 17], fill=(0, 0, 0))
                tin = {"p00": "0%", "p25": "25%", "p50": "50%", "p75": "75%", "p100": "100%"}.get(nm, nm)
                d.text((x + 4, y + 5), f"{tin} {nm}", font=f_tile, fill=(255, 255, 120))
            y += ROW_H
        im.save(os.path.join(OUT, fname), optimize=True)
        print("WROTE", fname, im.size)

    # Fam sheets
    rows = []
    for base in FAM_ORDER:
        info = None
        for rel, v in probe.items():
            if rel.startswith("Fam/") and rel.endswith("/" + base + ".mp4") or rel == "Fam/" + base + ".mp4":
                info = v; break
        if info is None:
            info = {"frames": 0, "duration_s": 0, "fps": 24}
        key = None
        for rel, v in motion.items():
            if os.path.basename(rel)[:-4] == base:
                key = v; break
        meta = f"{info['frames']}f {info['duration_s']:.2f}s {info['w']}x{info['h']}"
        if key:
            meta += f" keys={key['n_content_keys']} meanMAD={key['mean_motion']:.2f}"
        rows.append((base, meta, "Fam", base))
    for i in range(0, len(rows), 14):
        part = rows[i:i + 14]
        sheet(part, f"游戏内 Fam 动画 MP4（绿幕 2560x1440, 24fps） 第 {i//14+1}/{(len(rows)+13)//14} 页 · 采样 0/25/50/75/100%",
              f"mp4_fam_{i//14+1}.png")

    # Event / Player / Logo
    ev = []
    for rel, v in probe.items():
        if not rel.startswith("Event/"):
            continue
        base = os.path.basename(rel)[:-4]
        meta = f"{v['frames']}f {v['duration_s']:.2f}s {v['w']}x{v['h']} {v['fps']:g}fps"
        ev.append((base, meta, "Event", base))
    sheet(ev, "Event 目录（10 个过场/Event + 4 个 SPECIALART）· 采样 0/50/100%", "mp4_event.png", cols_tiles=3)

    pl = []
    for rel, v in probe.items():
        if not (rel.startswith("Player/") or rel.startswith("Logo/")):
            continue
        base = os.path.basename(rel)[:-4]
        grp = rel.split("/")[0]
        meta = f"{v['frames']}f {v['duration_s']:.2f}s {v['w']}x{v['h']} {v['fps']:g}fps"
        pl.append((base, meta, grp, base))
    sheet(pl, "Player 道具/互动 MP4 + Logo 片头 · 采样 0/50/100%", "mp4_player_logo.png", cols_tiles=3)

if __name__ == "__main__":
    main()
