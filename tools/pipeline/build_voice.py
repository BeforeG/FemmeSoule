# -*- coding: utf-8 -*-
"""
M0 · 素材管线 2/3：709 条官方语音 -> Opus + 文本 + 口型能量曲线；嘴型贴图复制。
输出：app/assets/voice/*.opus, app/assets/voices.json, app/assets/mouth/*.png
"""
import json, os, csv, wave, struct, subprocess, math, shutil

ROOT = r"C:\Users\ASUS\Desktop\FemmeSoule"
WAV_DIR = os.path.join(ROOT, "export", "FemmeSoule", "voice_wav")
BANK = os.path.join(ROOT, "export", "FemmeSoule", "text", "voice_bank.csv")
MOUTH_SRC = os.path.join(ROOT, "export", "FemmeSoule", "sprites", "Mouth")
OUT = os.path.join(ROOT, "app", "assets")
FF = r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"

def rms_env(wav_path, fps=24):
    with wave.open(wav_path, "rb") as w:
        sr = w.getframerate(); n = w.getnframes(); ch = w.getnchannels()
        raw = w.readframes(n)
    if ch != 1:
        return []
    samples = struct.unpack("<%dh" % (len(raw) // 2), raw)
    step = max(1, int(sr / fps))
    env = []
    for i in range(0, len(samples), step):
        seg = samples[i:i + step]
        if not seg:
            break
        rms = math.sqrt(sum(s * s for s in seg) / len(seg)) / 32768.0
        env.append(min(9, int(round(rms * 32))))  # 0-9
    # 去掉末尾全 0
    while env and env[-1] == 0:
        env.pop()
    return env

def main():
    os.makedirs(os.path.join(OUT, "voice"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "mouth"), exist_ok=True)
    # 文本
    texts = {}
    for row in csv.DictReader(open(BANK, encoding="utf-8-sig")):
        texts[row["voice"]] = row
    files = []
    for root, _, fs in os.walk(WAV_DIR):
        for f in fs:
            if f.endswith(".wav"):
                files.append(os.path.join(root, f))
    files.sort()
    out = []
    for i, p in enumerate(files):
        name = os.path.splitext(os.path.basename(p))[0]
        cat = os.path.basename(os.path.dirname(p))
        opus = os.path.join(OUT, "voice", name + ".opus")
        if not (os.path.exists(opus) and os.path.getsize(opus) > 500):
            r = subprocess.run([FF, "-v", "error", "-y", "-i", p, "-c:a", "libopus",
                                "-b:a", "48k", "-ac", "1", "-ar", "48000", "-application", "audio",
                                "-map_metadata", "-1", opus], capture_output=True)
            if r.returncode != 0:
                print("FAIL", name, r.stderr.decode("utf-8", "ignore")[:200]); continue
        t = texts.get(name, {})
        env = rms_env(p)
        out.append({
            "id": name, "cat": cat,
            "dur": round(len(env) / 24.0, 3),
            "file": f"voice/{name}.opus",
            "zh": (t.get("zh") or "").replace("\n", " "),
            "ja": (t.get("ja") or "").replace("\n", " "),
            "en": (t.get("en") or "").replace("\n", " "),
            "env": env,
        })
        if (i + 1) % 100 == 0:
            print(f"{i+1}/{len(files)}")
    json.dump(out, open(os.path.join(OUT, "voices.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    # 嘴型贴图
    n = 0
    for f in os.listdir(MOUTH_SRC):
        if f.endswith(".png"):
            shutil.copy2(os.path.join(MOUTH_SRC, f), os.path.join(OUT, "mouth", f)); n += 1
    # 统计
    cats = {}
    for o in out:
        cats[o["cat"]] = cats.get(o["cat"], 0) + 1
    print("voices:", len(out), "mouth png:", n, "cats:", cats)
    print("with text:", sum(1 for o in out if o["zh"] or o["ja"]))
    size = sum(os.path.getsize(os.path.join(OUT, o["file"])) for o in out)
    print("opus total MB:", round(size / 1e6, 1))

if __name__ == "__main__":
    main()
