# -*- coding: utf-8 -*-
"""Probe all 85 exported mp4 (54 Fam + 14 Event + 3 Logo + 14 Player).
Outputs research/assets/_scripts/mp4_probe.json and a compact table."""
import json, os, subprocess, glob

FFPROBE = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffprobe.exe"
ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule\export\FemmeSoule\movies\Content\Bacchus\Movie"
OUT = r"C:\Users\ASUS\Desktop\FemmeSoule\research\assets\_scripts\mp4_probe.json"

def probe(path):
    cmd = [FFPROBE, "-v", "error", "-select_streams", "v:0", "-count_frames",
           "-show_entries", "stream=codec_name,width,height,r_frame_rate,avg_frame_rate,nb_read_frames,pix_fmt",
           "-show_entries", "format=duration,size,bit_rate", "-of", "json", path]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        return {"error": r.stderr.strip()[:300]}
    j = json.loads(r.stdout)
    st = (j.get("streams") or [{}])[0]
    fmt = j.get("format") or {}
    num, den = (st.get("r_frame_rate") or "0/1").split("/")
    fps = round(int(num) / max(int(den), 1), 3)
    dur = float(fmt.get("duration") or 0)
    n = int(st.get("nb_read_frames") or 0)
    return {
        "w": st.get("width"), "h": st.get("height"), "codec": st.get("codec_name"),
        "pix_fmt": st.get("pix_fmt"), "fps": fps, "frames": n,
        "duration_s": round(dur, 3), "duration_ms": int(round(dur * 1000)),
        "size_bytes": int(fmt.get("size") or 0),
        "computed_dur_ms": int(round(n * 1000.0 / fps)) if fps else None,
    }

def main():
    rows = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "**", "*.mp4"), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        rel = rel.replace("Fam/STANDBY_A_TYPEA_20261014/", "Fam/")
        rows[rel] = probe(p)
        rows[rel]["path"] = p
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    groups = {}
    for k, v in rows.items():
        g = k.split("/")[0]
        groups.setdefault(g, []).append((k, v))
    print("total", len(rows))
    for g, items in groups.items():
        print(f"\n== {g}: {len(items)}")
        for k, v in items:
            if "error" in v:
                print("ERR", k, v)
            else:
                print(f"{k:52s} {v['w']}x{v['h']} {v['fps']:g}fps {v['frames']:4d}f {v['duration_s']:6.2f}s {v['size_bytes']//1024:6d}KB")

if __name__ == "__main__":
    main()
