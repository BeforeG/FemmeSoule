# -*- coding: utf-8 -*-
"""
M0 · 素材管线 1/3：把 54 个官方 Fam 绿幕 MP4 处理成桌宠可用的透明 WebM + 元数据 + 命中掩码。
输出：app/assets/video/{inplace,full}/*.webm, app/assets/mask/*.json, app/assets/clips.json
"""
import json, os, re, subprocess, sys, base64, math
from PIL import Image

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
MOV  = os.path.join(ROOT, "export", "FemmeSoule", "movies", "Content", "Bacchus", "Movie", "Fam")
OUT  = os.path.join(ROOT, "app", "assets")
FRAMING = os.path.join(ROOT, "research", "assets", "data", "mp4_framing.json")
MOUTH   = os.path.join(ROOT, "export", "FemmeSoule", "asset_map", "mouth_table.json")
FF = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
FFPROBE = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffprobe.exe"

# 全局舞台裁切（源视频 2560x1440 归一化坐标）
SX, SY, SW, SH = 0.15, 0.03, 0.70, 0.97
SRC_W, SRC_H = 2560, 1440
CROP_X = int(round(SX * SRC_W)); CROP_Y = int(round(SY * SRC_H))
CROP_W = int(round(SW * SRC_W)); CROP_H = int(round(SH * SRC_H))
CROP_W += CROP_W % 2; CROP_H += CROP_H % 2
CROP = f"crop={CROP_W}:{CROP_H}:{CROP_X}:{CROP_Y}"

KEY = "chromakey=0x13ff08:0.15:0.08,despill=type=green:mix=0.5"

GROUPS = [
    ("idle",   r"STANDBY_A_TYPEA_\d+$"),
    ("blink",  r"STANDBY_A_TYPEA_(CLOSE|MABATAKI)$"),
    ("idle_b", r"STANDBY_A_TYPEB(_02)?$"),
    ("idle_c", r"STANDBY_A_TYPEC_\d+$"),
    ("drink",  r"DRINK_"),
    ("cheers", r"CHEERS_"),
    ("suggest",r"SUGGEST_"),
    ("yes",    r"YES_"),
    ("result", r"RESULT_"),
    ("puke",   r"PUKE_"),
    ("bow",    r"BOW_"),
    ("shuffle",r"SHUFFLE_"),
    ("win",    r"WIN_"),
    ("cutin",  r"RULE_CUTIN$"),
]

LOOP_GROUPS = {"idle", "blink", "idle_b"}

def group_of(name):
    for g, pat in GROUPS:
        if re.search(pat, name):
            return g
    return "other"

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    return r

def probe(path):
    r = run([FFPROBE, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height,r_frame_rate,nb_frames",
             "-show_entries", "format=duration", "-of", "json", path])
    d = json.loads(r.stdout)
    st = d["streams"][0]
    n, den = st["r_frame_rate"].split("/")
    fps = float(n) / float(den)
    dur = float(st.get("duration") or d["format"].get("duration") or 0)
    return dict(w=st["width"], h=st["height"], fps=round(fps, 3), frames=int(st.get("nb_frames") or round(dur * fps)),
                dur=round(dur, 4))

def fit_stage(cx, cy, wmax, hmax, std):
    pad = max(0.0, 1.5 * std)
    x0 = cx - wmax / 2 - pad
    x1 = cx + wmax / 2 + pad
    y0 = cy - hmax / 2 - pad
    return x0 >= SX - 0.002, x1 <= SX + SW + 0.002, y0 >= SY - 0.004

def pack_mask(webm, frames, grid_w):
    """用 libvpx 解码 webm，缩到 grid_w 宽，读取 alpha，逐帧打包成 bitset(base64)。"""
    r = run([FF, "-v", "error", "-c:v", "libvpx-vp9", "-i", webm,
             "-vf", f"scale={grid_w}:-2:flags=area", "-f", "rawvideo", "-pix_fmt", "rgba", "-"])
    raw = r.stdout if isinstance(r.stdout, bytes) else r.stdout.encode("latin1")
    # subprocess text=True 会破坏二进制，改用 bytes
    return None

def pack_mask_bin(webm, grid_w):
    r = subprocess.run([FF, "-v", "error", "-c:v", "libvpx-vp9", "-i", webm,
                        "-vf", f"scale={grid_w}:-2:flags=area", "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                       capture_output=True)
    raw = r.stdout
    if not raw:
        raise RuntimeError("mask decode failed: " + r.stderr.decode("utf-8", "ignore")[:400])
    # 推断网格高度（总像素 = frames * w*h）
    return raw

def build_mask(webm, frames, grid_w, out_w, out_h, out_json):
    raw = pack_mask_bin(webm, grid_w)
    npx = len(raw) // 4
    grid_h = int(round(grid_w * out_h / out_w / 2)) * 2
    if grid_h < 4:
        raise RuntimeError("bad mask grid")
    total_frames = npx // (grid_w * grid_h)
    nbytes = (grid_w * grid_h + 7) // 8
    masks = []
    for f in range(total_frames):
        base = f * grid_w * grid_h * 4
        bits = bytearray(nbytes)
        for i in range(grid_w * grid_h):
            a = raw[base + i * 4 + 3]
            if a > 40:
                bits[i >> 3] |= (1 << (i & 7))
        masks.append(base64.b64encode(bytes(bits)).decode("ascii"))
    json.dump({"grid": [grid_w, grid_h], "frames": total_frames, "data": masks},
              open(out_json, "w"), separators=(",", ":"))
    return grid_w, grid_h, total_frames

def main():
    os.makedirs(os.path.join(OUT, "video", "inplace"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "video", "full"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "mask"), exist_ok=True)
    framing = json.load(open(FRAMING, encoding="utf-8"))
    mouth_table = json.load(open(MOUTH, encoding="utf-8"))
    mouth_clips = {}
    for c in mouth_table["Clips"]:
        mouth_clips[c["ClipName"]] = c

    mp4s = []
    for root, _, files in os.walk(MOV):
        for f in files:
            if f.endswith(".mp4") and f.startswith("T_FAM_"):
                mp4s.append(os.path.join(root, f))
    mp4s.sort()
    print("clips:", len(mp4s))

    # 先合成一张舞台参考尺寸
    clips = {}
    for idx, path in enumerate(mp4s):
        name = os.path.basename(path).replace(".mp4", "")
        short = name.replace("T_FAM_", "")
        key = name + ".mp4"
        fr = framing.get(key)
        if not fr:
            # framing key 里路径是 FAM 相对
            for k, v in framing.items():
                if k.endswith("/" + key):
                    fr = v; break
        meta = probe(path)
        g = group_of(short)
        if fr:
            ok_l, ok_r, ok_t = fit_stage(fr["bbox_center_x_mean"], fr["bbox_center_y_mean"],
                                         fr["bbox_w_max"], fr["bbox_h_max"], fr["center_x_std"])
            inplace = ok_l and ok_r and ok_t
        else:
            inplace = False
        if (meta["w"], meta["h"]) != (SRC_W, SRC_H):
            inplace = False
        mode = "inplace" if inplace else "full"
        if inplace:
            out = os.path.join(OUT, "video", "inplace", short + ".webm")
            vf = f"{KEY},{CROP},scale=-2:720:flags=lanczos,format=yuva420p"
            out_w, out_h = 924, 720
        else:
            out = os.path.join(OUT, "video", "full", short + ".webm")
            vf = f"{KEY},scale=1280:720:flags=lanczos,format=yuva420p"
            out_w, out_h = 1280, 720
        if os.path.exists(out) and os.path.getsize(out) > 2000:
            print(f"[{idx+1}/{len(mp4s)}] skip {short}")
        else:
            r = run([FF, "-v", "error", "-y", "-i", path, "-vf", vf,
                     "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "30",
                     "-deadline", "good", "-cpu-used", "2", "-row-mt", "1",
                     "-auto-alt-ref", "0", "-lag-in-frames", "0", "-an", out])
            if r.returncode != 0 or not os.path.exists(out):
                print("FAIL", short, r.stderr[:300]); continue
            print(f"[{idx+1}/{len(mp4s)}] {mode:7s} {short:34s} {meta['frames']:3d}f {os.path.getsize(out)//1024:5d}KB")
        # mask
        mask_path = os.path.join(OUT, "mask", short + ".json")
        grid = (64, 50) if inplace else (64, 36)
        try:
            gw, gh, nf = build_mask(out, meta["frames"], grid[0], out_w, out_h, mask_path)
        except Exception as e:
            print("MASKFAIL", short, e); gw = gh = None; nf = meta["frames"]
        # anchor = 角色包围盒底边（舞台裁切后的归一化 y）
        if fr:
            bb_bottom = fr["bbox_center_y_mean"] + fr["bbox_h_max"] / 2
            anchor_y = min(1.0, max(0.0, (bb_bottom - SY) / SH))
        else:
            anchor_y = 1.0
        entry = {
            "file": f"video/{mode}/{short}.webm",
            "mode": mode,
            "group": g,
            "loop": g in LOOP_GROUPS,
            "fps": meta["fps"],
            "frames": meta["frames"],
            "duration": meta["dur"],
            "cuts": (fr or {}).get("cuts", 0),
            "anchorY": round(anchor_y, 3),
            "w": out_w, "h": out_h,
            "mask": {"file": f"mask/{short}.json", "grid": [gw, gh] if gw else grid, "frames": nf},
        }
        # 口型数据
        if short in mouth_clips:
            mc = mouth_clips[short]
            def pt(s):
                m = re.findall(r"-?\d+", s); return int(m[0]), int(m[1])
            def tex_key(d):
                # /Game/.../T_FamMouth_xxx.T_FamMouth_xxx -> T_FamMouth_xxx
                return d["Texture"].split("/")[-1].split(".")[-1]
            out_m = {}
            for tag, k in (("small", "SmallOpen"), ("large", "LargeOpen")):
                mo = mc[k]
                tx, ty = pt(mo["TexturePosition"]); tw, th = pt(mo["TextureSize"])
                out_m[tag] = {
                    "img": tex_key(mo) + ".png",
                    "x": round((tx / 3840 - SX) / SW, 5),
                    "w": round((tw / 3840) / SW, 5),
                    "h": round((th / 2160) / SH, 5),
                }
            offy = mc["SmallOpen"].get("FrameOffsetY") or []
            out_m["offY"] = [round((v / 2160 - SY) / SH, 5) for v in offy]
            entry["mouth"] = out_m
        clips[short] = entry

    manifest = {
        "version": 1,
        "stage": {"sx": SX, "sy": SY, "sw": SW, "sh": SH,
                  "crop": {"x": CROP_X, "y": CROP_Y, "w": CROP_W, "h": CROP_H},
                  "inplaceOut": [924, 720], "fullOut": [1280, 720]},
        "clips": clips,
    }
    json.dump(manifest, open(os.path.join(OUT, "clips.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("manifest written:", len(clips), "clips")
    print("inplace:", sum(1 for c in clips.values() if c["mode"] == "inplace"),
          "full:", sum(1 for c in clips.values() if c["mode"] == "full"))

if __name__ == "__main__":
    main()
