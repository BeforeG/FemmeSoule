# -*- coding: utf-8 -*-
"""Extract 0%/25%/50%/75%/100% frames (5 frames) from each Fam mp4 + 3 frames
from Event/Logo/Player clips at half resolution, for contact sheets & analysis.
Output: research/assets/_work/mp4frames/<group>/<clip>/f000.png ...
"""
import json, os, subprocess, sys

FFMPEG = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
WORK = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\_work\mp4frames"
PROBE = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\_scripts\mp4_probe.json"

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stderr[-500:]

def main():
    probe = json.load(open(PROBE, encoding="utf-8"))
    ok = 0
    for rel, info in probe.items():
        if "error" in info:
            continue
        group, base = rel.split("/")[0], rel.split("/")[-1].replace(".mp4", "")
        outdir = os.path.join(WORK, group, base)
        if os.path.isdir(outdir) and len([f for f in os.listdir(outdir) if f.endswith(".png")]) >= 3:
            ok += 1
            continue
        os.makedirs(outdir, exist_ok=True)
        n = info["frames"]
        if "Fam" in rel:
            idxs = [0, round((n - 1) * 0.25), round((n - 1) * 0.5), round((n - 1) * 0.75), n - 1]
            names = ["p00", "p25", "p50", "p75", "p100"]
            sel = "+".join(f"eq(n\\,{i})" for i in idxs)
        else:
            idxs = [0, round((n - 1) * 0.5), n - 1]
            names = ["p00", "p50", "p100"]
            sel = "+".join(f"eq(n\\,{i})" for i in idxs)
        cmd = [FFMPEG, "-v", "error", "-y", "-i", info["path"],
               "-vf", f"select='{sel}',scale=1280:720:flags=area",
               "-fps_mode", "passthrough", "-start_number", "0",
               os.path.join(outdir, "f%02d.png")]
        rc, err = run(cmd)
        if rc != 0:
            print("FAIL", rel, err)
            continue
        # rename f00.. to semantic names
        for i, nm in enumerate(names):
            src = os.path.join(outdir, f"f{i:02d}.png")
            if os.path.exists(src):
                os.replace(src, os.path.join(outdir, nm + ".png"))
        # also extract a full-res first frame for one sample later
        ok += 1
    print("done", ok, "clips")

if __name__ == "__main__":
    main()
