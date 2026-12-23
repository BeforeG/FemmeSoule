# -*- coding: utf-8 -*-
"""Build research/assets/action_catalog.json (machine-readable) from all analysis JSONs."""
import json, os, subprocess
import numpy as np

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
A = os.path.join(ROOT, "research", "assets")
DA = os.path.join(A, "data")
os.makedirs(DA, exist_ok=True)
GIF_DIR = r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\DigitalArtbook\GIF"
FFMPEG = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
AM = os.path.join(ROOT, "export", "FemmeSoule", "asset_map")

rhythm = json.load(open(os.path.join(DA, "gif_rhythm.json"), encoding="utf-8"))["items"]
scan = json.load(open(os.path.join(DA, "gif_scan_raw.json"), encoding="utf-8"))["items"]
match = json.load(open(os.path.join(DA, "gif_mp4_match.json"), encoding="utf-8"))
motion = json.load(open(os.path.join(DA, "mp4_motion.json"), encoding="utf-8"))
framing_raw = json.load(open(os.path.join(DA, "mp4_framing.json"), encoding="utf-8"))
framing = {os.path.basename(k).replace(".mp4", ""): v for k, v in framing_raw.items()}
probe = json.load(open(os.path.join(DA, "mp4_probe.json"), encoding="utf-8"))
sprite_cov = json.load(open(os.path.join(DA, "sprite_coverage.json"), encoding="utf-8"))
flipbooks = json.load(open(os.path.join(AM, "flipbooks.json"), encoding="utf-8"))
anim = json.load(open(os.path.join(AM, "anim_assets.json"), encoding="utf-8"))
mt = json.load(open(os.path.join(AM, "mouth_table.json"), encoding="utf-8"))

RHY = {it["file"]: it for it in rhythm}
SCAN = {it["file"]: it for it in scan}

# ---------------- groups ----------------
def group_of(gif):
    n = gif.replace("FemmeSoule_", "").replace(".gif", "")
    if n.startswith("Standby_A"): return "standby"
    if n.startswith("Standby_B") or n.startswith("Standby_C"): return "standby_variant"
    if n.startswith("Drink_"): return "drink"
    if n.startswith("Cheers_"): return "cheers"
    if n.startswith("ProposalAccepted_"): return "proposal_accepted"
    if n.startswith("Proposal_"): return "proposal"
    if n.startswith("Result_"): return "result"
    if n.startswith("Shuffle_"): return "shuffle"
    if n.startswith("Bow"): return "bow"
    if n.startswith("Puke_"): return "puke"
    if n.startswith("Victory_"): return "victory"
    if n.startswith("Darling_"): return "darling_other_char"
    return "other"

STATE = {
    "standby": "idle", "standby_variant": "idle_variant", "drink": "action.drink",
    "cheers": "action.cheers", "proposal": "event.propose", "proposal_accepted": "event.accept",
    "result": "state.result", "shuffle": "action.trick.shuffle", "bow": "action.bow",
    "puke": "state.puke", "victory": "state.victory", "darling_other_char": "other_character",
}

VOICE = {
    "standby": ["BAR_F_START000", "BAR_F_START010", "BAR_F_NEXTBATTLE"],
    "standby_variant": ["BAR_F_NEXTBATTLE", "BAR_TALK"],
    "drink": ["BATTLE_BOTTLE"],
    "cheers": ["BATTLE_CHEERS"],
    "proposal": ["BATTLE_B-CHOICE"],
    "proposal_accepted": ["BATTLE_B-CONFIRM", "BATTLE_B-CANCEL"],
    "result": ["BATTLE_D-HIGH", "BATTLE_D-LOW", "BATTLE_WIN"],
    "shuffle": ["BATTLE_F-TRICK", "BATTLE_TRICK"],
    "bow": ["BAR_F_NEXTBATTLE"],
    "puke": [],
    "victory": ["BATTLE_WIN", "BAR_F_NEXTBATTLE"],
    "darling_other_char": ["BATTLE_D-TRICK"],
}

SFX = {
    "standby": [], "standby_variant": ["SitDown", "PutGlass"],
    "drink": ["Drinking", "PutGlass", "SelectGlass", "JustLocked"],
    "cheers": ["Drinking", "PutGlass"],
    "proposal": ["Kiss", "SelectGlass"],
    "proposal_accepted": ["Kiss", "TrickCardVanish"],
    "result": ["Soul_Gain", "SoundCue/SC_MainGame_Board_Count_Up"],
    "shuffle": ["Trick_Card", "TrickCardVanish", "FemmeTrick_Card"],
    "bow": ["Footstep_Outside", "SitDown"],
    "puke": ["KeyPuke", "PaperPuke", "PlayerVomit", "LEVEL4_OVERKILL_PUKE_SE"],
    "victory": ["Level4_OVERKILL_PUKE_SE", "RewardKey"],
    "darling_other_char": ["Trick_Bell", "Cointoss"],
}

NEEDS_SURFACE_OVERRIDE = {
    # close-up / detail or camera-cut gifs (from vision on contact sheets)
    "FemmeSoule_Standby_C01.gif": True, "FemmeSoule_Standby_C02.gif": True,
    "FemmeSoule_Standby_C03.gif": True, "FemmeSoule_Standby_C05.gif": True,
    "FemmeSoule_Standby_C06.gif": True, "FemmeSoule_Standby_C07.gif": True,
    "FemmeSoule_Drink_A2.gif": True, "FemmeSoule_Drink_B2.gif": True,
    "FemmeSoule_Drink_C1.gif": True, "FemmeSoule_Drink_C2.gif": True,
    "FemmeSoule_Cheers_C1.gif": True, "FemmeSoule_Cheers_C2.gif": True,
    "FemmeSoule_Cheers_B.gif": True,
    "FemmeSoule_Puke_04.gif": True,
}

# semantic key-moment templates: (label, position 0..1)
TEMPLATE = {
    "standby": [("循环起点/中立姿态", 0.0), ("呼吸下沉一格", 0.17), ("最低点", 0.33),
                ("回摆", 0.5), ("回到中立", 0.67), ("回摆(下一循环)", 0.83)],
    "standby_variant": [("起始姿态", 0.0), ("姿态变化", 0.33), ("停顿", 0.66), ("收势/循环点", 0.95)],
    "drink": [("举杯", 0.0), ("杯到嘴边", 0.22), ("喝下/仰头", 0.35), ("停顿(咽下)", 0.55),
              ("放下杯子", 0.72), ("收势/定格", 0.92)],
    "cheers": [("举杯", 0.0), ("杯到脸前", 0.30), ("仰头/干杯", 0.50), ("放下/定格", 0.80)],
    "proposal": [("双手合拢准备", 0.0), ("举起信物", 0.35), ("递出/展示", 0.68), ("保持", 0.95)],
    "proposal_accepted": [("前倾", 0.0), ("点头", 0.38), ("抬头", 0.66), ("定格", 0.95)],
    "result": [("入座/姿态建立", 0.0), ("手部/身体动作", 0.35), ("定格", 0.70), ("结束", 0.95)],
    "shuffle": [("低头看牌", 0.0), ("洗牌手部动作", 0.35), ("收牌", 0.70), ("定格", 0.95)],
    "bow": [("抬头", 0.0), ("低头", 0.35), ("弯腰最深处", 0.55), ("保持", 0.75), ("起身", 0.95)],
    "puke": [("前倾/捂嘴", 0.0), ("干呕", 0.40), ("呕吐", 0.60), ("瘫倒/擦嘴", 0.85), ("定格", 0.98)],
    "victory": [("起手", 0.0), ("举拳/比V", 0.40), ("定格", 0.70)],
}
# per-GIF adjustments (frame number -> label), from contact-sheet vision
CUT_MOMENTS = {
    "FemmeSoule_Standby_A_Blink.gif": [(40, "眨眼开始(闭眼)"), (44, "闭眼保持"), (47, "睁眼/回到起始")],
    "FemmeSoule_Drink_A2.gif": [(19, "镜头切近景(脸部特写)"), (47, "镜头切回中景")],
    "FemmeSoule_Drink_B2.gif": [(23, "镜头切近景(脸部特写)"), (54, "镜头切回中景")],
    "FemmeSoule_Drink_C1.gif": [(9, "镜头切到手/杯特写"), (74, "手部特写保持")],
    "FemmeSoule_Drink_C2.gif": [(9, "镜头切到手/杯特写"), (69, "镜头切到脸部特写"), (103, "醉态比V/定格")],
    "FemmeSoule_Cheers_C1.gif": [(0, "空镜(瓶/杯前景)"), (8, "瓶+杯入画"), (21, "人物入画(前景虚化)")],
    "FemmeSoule_Cheers_C2.gif": [(27, "镜头切到低角度瓶/杯"), (63, "镜头切回脸部特写")],
    "FemmeSoule_Puke_03.gif": [(17, "抱头/干呕"), (23, "淡出到白场(角色消失)")],
    "FemmeSoule_Puke_05.gif": [(0, "抱大瓶/反胃预备"), (12, "低头"), (23, "回到起始(可循环)")],
    "FemmeSoule_Result_C1.gif": [(0, "特写定格(4帧极短循环)")],
    "FemmeSoule_Shuffle_A.gif": [(0, "低头看牌"), (6, "洗牌"), (14, "收牌")],
    "FemmeSoule_Shuffle_B.gif": [(0, "低头看牌"), (6, "洗牌"), (11, "收牌"), (16, "保持")],
}

def gif_framing(gif):
    """bbox + camera cuts of a GIF (white bg mask)."""
    import glob
    # decode via ffmpeg to raw gray small
    cmd = [FFMPEG, "-v", "error", "-i", os.path.join(GIF_DIR, gif),
           "-vf", "scale=320:180:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        return {"bbox_w": None, "cuts": 0}
    buf = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(buf) // (320 * 180 * 3)
    arr = buf[:n * 320 * 180 * 3].reshape(n, 180, 320, 3).astype(np.int16)
    boxes = []
    for f in arr:
        dist = np.sqrt((f[:, :, 0] - 255) ** 2 + (f[:, :, 1] - 255) ** 2 + (f[:, :, 2] - 255) ** 2)
        m = dist > 60
        ys, xs = np.where(m)
        if len(xs) < 50:
            boxes.append(None); continue
        boxes.append([xs.min(), ys.min(), xs.max(), ys.max()])
    valid = [b for b in boxes if b]
    if not valid:
        return {"bbox_w": None, "cuts": 0}
    a = np.array(valid, dtype=float)
    cx = (a[:, 0] + a[:, 2]) / 2 / 320; cy = (a[:, 1] + a[:, 3]) / 2 / 180
    w = (a[:, 2] - a[:, 0]) / 320; h = (a[:, 3] - a[:, 1]) / 180
    cuts = sum(1 for i in range(1, len(w)) if abs(w[i] - w[i - 1]) > 0.08 or abs(h[i] - h[i - 1]) > 0.08
               or abs(cx[i] - cx[i - 1]) > 0.04)
    return {"bbox_w": round(float(w.mean()), 3), "bbox_h": round(float(h.mean()), 3),
            "center_x": round(float(cx.mean()), 3), "center_y": round(float(cy.mean()), 3), "cuts": int(cuts)}

LOOP_GROUPS = {"standby", "standby_variant"}
LOOP_GIF_EXTRA = {"FemmeSoule_Puke_05.gif", "FemmeSoule_Shuffle_A.gif", "FemmeSoule_Shuffle_B.gif",
                  "FemmeSoule_Result_A1.gif", "FemmeSoule_Result_B1.gif", "FemmeSoule_Result_C1.gif"}

def loop_ok(rh, gif=None):
    """语义判定：待机/微循环类 = 循环；其余为一次性演出。返回 (bool, quality)。"""
    f = rh.get("loop_mad_first_last_frame")
    g = group_of(gif) if gif else None
    is_loop = (g in LOOP_GROUPS) or (gif in LOOP_GIF_EXTRA)
    if not is_loop:
        return False, "one-shot"
    if f is None:
        return True, "unknown"
    if f <= 6.0:
        return True, "seamless"
    return True, "crossfade_suggested"

def key_moments(gif, rh):
    g = group_of(gif)
    n = rh["n_frames"]
    out = []
    seen = set()
    for label, pos in TEMPLATE.get(g, []):
        fr = int(round((n - 1) * pos))
        out.append({"frame": fr, "pct": round(pos * 100, 1), "label": label,
                    "t_ms": int(round(fr * 1000 / 24.0))})
        seen.add(fr)
    for fr, label in CUT_MOMENTS.get(gif, []):
        if fr not in seen:
            out.append({"frame": fr, "pct": round(fr / max(n - 1, 1) * 100, 1), "label": label,
                        "t_ms": int(round(fr * 1000 / 24.0))})
    out.sort(key=lambda x: x["frame"])
    for o in out:
        o["_basis"] = "模板+视觉判读"
    return out

def keys_summary(rh):
    ks = []
    for k in rh["keys"]:
        ks.append({"start": k["start"], "end": k["end"], "dur_ms": k["dur_ms"],
                   "t_ms": k["t_start_ms"]})
    return ks

def main():
    actions = []
    gif_file_to_action = {}
    for it in rhythm:
        gname = it["file"]
        if not gname.startswith("FemmeSoule_"):
            continue
        g = group_of(gname)
        m = match.get(gname, {})
        top = (m.get("top_matches") or [{}])[0]
        mad_std = top.get("mad_std")
        mp4 = None
        conf = "none"
        if top and mad_std is not None and mad_std <= 0.5:
            mp4 = os.path.basename(top["mp4"])
            conf = "high" if mad_std <= 0.3 else "medium"
        # flipbook counterpart by frame count + duration
        fb_cands = []
        for fname, d in flipbooks.items():
            fps = d["fps"] or 24
            dur = d["totalFrames"] * 1000 / fps
            if abs(d["totalFrames"] - it["n_frames"]) <= 1 and abs(dur - it["total_ms"]) <= 120:
                if fname.startswith(("FP_FAM_", "PF_FAM_")):
                    fb_cands.append(fname)
        flipbook = None
        fbmap = {
            "FemmeSoule_Result_A1.gif": "FP_FAM_RESULT_A_TYPEA_01",
            "FemmeSoule_Result_B1.gif": "FP_FAM_RESULT_A_TYPEB_01",
            "FemmeSoule_Result_C1.gif": "FP_FAM_RESULT_A_TYPEC_01",
            "FemmeSoule_Puke_01.gif": "PF_FAM_PUKE_A_01",
            "FemmeSoule_Puke_02.gif": "PF_FAM_PUKE_A_02",
            "FemmeSoule_Standby_C02.gif": "PF_FAM_STANDBY_A_TYPEC_02",
        }
        flipbook = fbmap.get(gname)
        asset_type = "mp4" if mp4 else ("flipbook" if flipbook else "gif")
        fr = gif_framing(gname)
        needs = NEEDS_SURFACE_OVERRIDE.get(gname, (fr["cuts"] or 0) > 0)
        lp, lq = loop_ok(it, gname)
        entry = {
            "name": gname.replace("FemmeSoule_", "").replace(".gif", ""),
            "gif_file": gname,
            "group": g,
            "asset_type": asset_type,
            "frames": it["n_frames"],
            "fps": 24.0,
            "duration_ms": it["total_ms"],
            "loop": lp, "loop_quality": lq,
            "loop_mad": it.get("loop_mad_first_last_frame"),
            "n_keyposes": it["n_keys"],
            "keys": keys_summary(it),
            "key_moments": key_moments(gname, it),
            "needs_surface": bool(needs),
            "bbox_w": fr["bbox_w"], "bbox_h": fr["bbox_h"], "gif_cuts": fr["cuts"],
            "suggested_state": STATE[g],
            "voice_prefixes": VOICE[g],
            "sfx": SFX[g],
            "game_asset": {
                "mp4": mp4, "match_confidence": conf,
                "mp4_mad_std": mad_std,
                "flipbook": flipbook,
                "only_promo": (mp4 is None and flipbook is None),
            },
        }
        actions.append(entry)
        gif_file_to_action[gname] = entry["name"]

    # ---- mp4-only extras (Fam clips without a GIF counterpart) ----
    used_mp4 = set()
    for a in actions:
        mp4 = a["game_asset"]["mp4"]
        if mp4:
            used_mp4.add(os.path.basename(mp4)[:-4])
    mp4_entries = []
    mp4_name_map = {}
    for rel, info in probe.items():
        if not rel.startswith("Fam/") or "error" in info:
            continue
        base = os.path.basename(rel)[:-4]
        short = rel.replace("Fam/", "").replace("STANDBY_A_TYPEA_20261014/", "")
        mot = None
        for k, v in motion.items():
            if os.path.basename(k)[:-4] == base:
                mot = v; break
        fr = framing.get(base) or {}
        # group by name
        grp = "idle"
        if "STANDBY_A_TYPEA_0" in base or "MABATAKI" in base or "CLOSE" in base: grp = "standby"
        elif "STANDBY_A_TYPEB" in base or "STANDBY_A_TYPEC" in base: grp = "standby_variant"
        elif "DRINK" in base: grp = "drink"
        elif "CHEERS" in base: grp = "cheers"
        elif "SUGGEST" in base: grp = "proposal"
        elif "YES" in base: grp = "proposal_accepted"
        elif "BOW" in base: grp = "bow"
        elif "SHUFFLE" in base: grp = "shuffle"
        elif "RESULT" in base: grp = "result"
        elif "WIN" in base: grp = "victory"
        elif "PUKE" in base: grp = "puke"
        elif "RULE_CUTIN" in base: grp = "cutin"
        km = []
        if mot:
            starts = mot["content_key_starts"]
            if len(starts) <= 12:
                for s in starts:
                    km.append({"frame": s, "t_ms": int(round(s * 1000 / 24.0)),
                               "pct": round(s / max(mot["frames"] - 1, 1) * 100, 1), "label": f"姿态关键帧#{starts.index(s)}"})
        needs = bool(fr.get("cuts", 0) > 0) or (fr.get("bbox_w_mean") is not None and fr.get("bbox_w_mean", 1) < 0.35)
        loop = base.startswith(("T_FAM_STANDBY_A_TYPEA", "T_FAM_STANDBY_A_TYPEB", "T_FAM_STANDBY_A_MABATAKI",
                                "T_FAM_STANDBY_A_TYPEC", "T_FAM_CHEERS_A_TYPEA_Still"))
        mp4_entries.append({
            "name": base, "asset_type": "mp4", "path": rel, "group": grp,
            "frames": info["frames"], "fps": info["fps"], "duration_ms": info["duration_ms"],
            "resolution": f"{info['w']}x{info['h']}", "codec": info["codec"],
            "size_bytes": info["size_bytes"], "loop": bool(loop),
            "content_keys": mot["n_content_keys"] if mot else None,
            "mean_motion": mot["mean_motion"] if mot else None,
            "camera_cuts": fr.get("cuts"), "bbox_w_mean": fr.get("bbox_w_mean"),
            "bbox_h_mean": fr.get("bbox_h_mean"),
            "needs_surface": needs,
            "has_gif": base in used_mp4,
            "suggested_state": STATE.get(grp, "cutin" if grp == "cutin" else "other"),
            "voice_prefixes": VOICE.get(grp, []),
            "sfx": SFX.get(grp, []),
            "key_moments": km,
        })
        mp4_name_map[base] = short
    # ---- flipbook catalog ----
    fb_entries = []
    for name, d in flipbooks.items():
        fps = d["fps"] or 24
        cov = sprite_cov.get(name, {})
        is_fam = name.startswith(("FP_FAM_", "PF_FAM_"))
        grp = "other_fx"
        for key, g in [("RESULT", "result"), ("PUKE", "puke"), ("WIN", "victory"), ("CHEERS", "cheers"),
                       ("STANDBY", "standby_variant"), ("TRICK", "shuffle"), ("GHOST", "other_fx"),
                       ("FIRE", "other_fx"), ("TRICKEFFECT", "other_fx"), ("COINFLIP", "other_fx"),
                       ("GLASS", "other_fx")]:
            if key in name:
                grp = g; break
        fb_entries.append({
            "name": name, "asset_type": "flipbook", "group": grp, "is_femme_soule": is_fam,
            "fps": fps, "total_frames": d["totalFrames"],
            "duration_ms": int(round(d["totalFrames"] * 1000 / fps)),
            "unique_sprites": cov.get("unique_sprites"), "local_png_present": cov.get("local_present"),
            "local_missing": len(cov.get("missing") or []),
            "local_coverage": "full" if is_fam and not (cov.get("missing") or []) else ("none" if not is_fam else "partial"),
            "resolutions": cov.get("sizes"),
            "loop": name.startswith(("PF_FAM_STANDBY", "PF_GHOST", "PF_FIRE_A_TYPEA_LOOP", "PF_FIRE_A_TYPEB_LOOP1",
                                     "PF_GLASS_A_TYPEA_LOOP", "PF_COINFLIP")),
            "suggested_state": STATE.get(grp, "other"),
            "voice_prefixes": VOICE.get(grp, []),
            "sfx": SFX.get(grp, []),
        })
    # ---- DA_FamAnim_* classification (72) ----
    da = []
    for name, info in anim.items():
        ms = (info.get("mediaSource") or "")
        mp4 = os.path.basename(ms.split(".")[0]) + ".mp4" if ms else None
        kind = "event_no_media"
        if "STANDBY" in name or "Idle_" in name:
            cat = "Idle A/B/C + Standby"
        elif "Drink" in name:
            cat = "Drink Weak/Strong/Final/Key"
        elif "Cheer" in name:
            cat = "Cheer A/B/C"
        elif "Puke" in name:
            cat = "Puke"
        elif "Result" in name:
            cat = "Result A/B/C/Final"
        elif "Shuffle" in name:
            cat = "Shuffle"
        elif "Suggest" in name:
            cat = "Suggest / SuggestYes"
        elif "Bow" in name:
            cat = "Bow"
        elif "Win" in name:
            cat = "Win"
        elif "Event" in name:
            cat = "Event（无 mediaSource，走事件脚本）"
        else:
            cat = "其他"
        # scene suggestion for desktop pet
        if "Idle" in name or "STANDBY" in name:
            scene = "桌宠待机主状态（循环）"
        elif "Drink" in name:
            scene = "桌宠「喝一杯」主动作；Weak/Strong/Final 区分酒精度反应"
        elif "Cheer" in name:
            scene = "举杯/干杯反应，节日/庆祝触发"
        elif "Puke" in name:
            scene = "喝醉/吐，负面状态演出"
        elif "Result" in name:
            scene = "回合结算/展示结果（可做拍照/比V）"
        elif "Shuffle" in name:
            scene = "洗牌小动作，可做随机 idle 彩蛋"
        elif "Suggest" in name:
            scene = "递酒/劝酒（Proposal）与确认（Yes）"
        elif "Bow" in name:
            scene = "鞠躬/行礼，见面/道谢"
        elif "Win" in name:
            scene = "胜利姿态"
        elif "Event" in name:
            scene = "剧情过场，桌宠不必用（素材在 Event 脚本/视频）"
        else:
            scene = "—"
        da.append({"da_asset": name, "category": cat, "media_source": ms, "mp4_file": mp4,
                   "has_video": bool(ms), "suggested_scene": scene})
    # ---- mouth ----
    mouth = []
    for c in mt["Clips"]:
        def parse_xy(s):
            s = s.split("(")[0]
            parts = s.replace("X:", "").replace("Y:", "").split(",")
            return [int(parts[0].strip()), int(parts[1].strip())]
        mouth.append({
            "clip": c["ClipName"], "frames": c["FrameCount"], "fps": c["FrameRate"],
            "canvas": "3840x2160",
            "A1": {"texture_pos_3840": parse_xy(c["SmallOpen"]["TexturePosition"]),
                   "texture_size_3840": parse_xy(c["SmallOpen"]["TextureSize"]),
                   "frame_offset_y_first3": c["SmallOpen"]["FrameOffsetY"][:3],
                   "png": os.path.basename(c["SmallOpen"]["Texture"].split(".")[0]) + ".png"},
            "A2": {"texture_pos_3840": parse_xy(c["LargeOpen"]["TexturePosition"]),
                   "texture_size_3840": parse_xy(c["LargeOpen"]["TextureSize"]),
                   "frame_offset_y_first3": c["LargeOpen"]["FrameOffsetY"][:3],
                   "png": os.path.basename(c["LargeOpen"]["Texture"].split(".")[0]) + ".png"},
            "has_frame_variants": bool(c["SmallOpen"].get("FrameVariants")),
        })
    # ---- voices ----
    import csv
    vrows = list(csv.DictReader(open(os.path.join(AM, "voices.csv"), encoding="utf-8")))
    pref = {}
    for r in vrows:
        stem = r["name"].split("_PHASE")[0]
        stem = "_".join(stem.split("_")[:2]) if not r["name"].startswith("BATTLE_") else "_".join(stem.split("_")[:2])
        p = "_".join(r["name"].split("_")[:2])
        d = pref.setdefault(p, {"count": 0, "tags": {}, "dur_sum": 0.0})
        d["count"] += 1
        d["tags"][r["char_tag"] or "(none)"] = d["tags"].get(r["char_tag"] or "(none)", 0) + 1
        d["dur_sum"] += float(r["duration_sec"])
    voice_catalog = []
    for p, d in sorted(pref.items()):
        voice_catalog.append({"prefix": p, "count": d["count"], "char_tags": d["tags"],
                              "avg_duration_s": round(d["dur_sum"] / d["count"], 2)})
    sfx_rows = [r for r in csv.DictReader(open(os.path.join(AM, "script_sound_refs.csv"), encoding="utf-8")) if r["ref_type"] == "SE"]
    sfx_count = {}
    for r in sfx_rows:
        sfx_count.setdefault(r["asset"], []).append(r["script"])
    sfx_catalog = [{"sfx": k, "refs": len(v), "scripts": v[:3]} for k, v in sorted(sfx_count.items())]
    bgm = [{"bgm": r["asset"], "script": r["script"]} for r in
           csv.DictReader(open(os.path.join(AM, "script_sound_refs.csv"), encoding="utf-8")) if r["ref_type"] == "BGM"]

    catalog = {
        "meta": {
            "project": "PUKEY GODDESS SHOT TRICK · FemmeSoule Windows 桌宠素材/动作节奏分析",
            "generated": "2026-12-11",
            "sources": {
                "gif": GIF_DIR + " (73 个, 1280x720, 无 alpha, 白底)",
                "mp4": ROOT + r"\export\FemmeSoule\movies\Content\Bacchus\Movie (85 个, 游戏 pak 导出)",
                "sprites": ROOT + r"\export\FemmeSoule\sprites (Texture 160 + Mouth 24, RGBA)",
                "asset_map": AM,
            },
            "fps_basis": "GIF delay 40/50ms 量化，48 帧=2000ms => 有效 24fps；MP4 原生 24fps",
            "notes": [
                "GIF 与 MP4 内容一致（同动画、不同版本渲染），GIF 为白底 1280x720、MP4 为绿幕 2560x1440",
                "游戏内 Fam 动画正式资产 = MP4 视频（MediaSource 指向 Content/Bacchus/Movie/Fam）",
                "PaperFlipbook = 精灵序列动画，其中 24 个 FAM 系 flipbook 的帧 PNG 本地齐全（带 alpha）",
                "所有动作都是「关键姿态 + 停留」的纸片动画节奏，不是平滑 24fps 逐帧动画",
            ],
        },
        "counts": {
            "gif_total": 73, "gif_femme_soule": len(actions),
            "mp4_fam": len([r for r in probe if r.startswith("Fam/")]),
            "flipbooks_total": len(fb_entries), "flipbooks_fam": len([f for f in fb_entries if f["is_femme_soule"]]),
            "da_fam_anim": len(da), "mouth_clips": len(mouth),
        },
        "actions": actions,
        "mp4_fam_all": mp4_entries,
        "flipbooks": fb_entries,
        "da_fam_anim": da,
        "mouth_table": mouth,
        "voices": voice_catalog,
        "sfx": sfx_catalog,
        "bgm": bgm,
    }
    out = os.path.join(A, "action_catalog.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=1)
    print("WROTE", out, len(actions), "actions,", len(mp4_entries), "mp4,", len(fb_entries), "flipbooks,", len(da), "DA")
    # data jsons live in research/assets/data/ already


if __name__ == "__main__":
    main()
