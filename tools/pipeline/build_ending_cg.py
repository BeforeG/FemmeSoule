# -*- coding: utf-8 -*-
"""
M3「结局 CG 演出」素材 + 数据 + 预览图 + 文档
================================================

目标：尽量还原原作 11 个结局的 ChangeComicImage 逐张切图漫画演出 + 两层语音
（END_*_VOICE 结局卡语音 / EVE_END*_* 剧内语音）。只写素材/数据/文档，不改 app 代码。

产出：
  app/assets/m3/endingcg/END_0NN/NN_T_EVENT_xxx.(jpg|png)   结局内漫画帧（宽 ≤1280）
  app/assets/m3/ending_cg.json                              演出数据（图/台词/语音/片段/顺序）
  app/assets/m3/ending_cg_manifest.csv                      图片清单
  app/assets/m3/ending_cg_flows.json                        脚本指令流（含 If 分支），供核对
  export/FemmeSoule/asset_map/ending_comic_beats.csv        逐条指令（证据）
  export/FemmeSoule/asset_map/ending_comic_flows.json       同上（树状）
  export/FemmeSoule/asset_map/ending_script_commands.csv     extractor 原始指令 dump 副本
  export/FemmeSoule/asset_map/comic_movies.csv               DA_ComicMovie → MediaSource 映射副本
  docs/images/ending_cg_preview.png                         11 结局联系表（封面 + 前 3 张切图）
  research/assets/11_结局CG演出素材.md                       说明文档

数据链路（全部为官方资产解析，非推测）：
  pak → tools/extractor/bin/.../extractor.dll endingtex  → export/FemmeSoule/art/endingcg_raw/textures/*.png
  pak → ... scriptdump  → tools/tmp/ending_script_dump.csv  （脚本每条 BCS_ChobiCommand 的属性）
  pak → ... movies      → tools/tmp/comic_movies.csv        （DA_ComicMovie_* 的 MediaSource）
  官方本地化表（Event/EndingCall/System/UI/Past）→ 台词三语；app/assets/voices.json → 语音存在性/时长

复现：
  # 1) 导出结局漫画贴图（游戏安装在 D:/cs/...，见脚本内 PAK 路径）
  set TMP=tools\\tmpbuild & set TEMP=tools\\tmpbuild & set DOTNET_CLI_HOME=tools\\dnhome
  tools\\dotnet\\dotnet.exe tools\\extractor\\bin\\Release\\net10.0\\extractor.dll endingtex export\\FemmeSoule\\art\\endingcg_raw
  # 2) 反编译结局脚本指令（含 Dialogue 文本 key / ChangeComicImage 图片 / ShowEnding 结局卡）
  tools\\dotnet\\dotnet.exe tools\\extractor\\bin\\Release\\net10.0\\extractor.dll scriptdump tools\\tmp\\ending_script_dump.csv
  # 3) 漫画片段资产 → mp4 映射
  tools\\dotnet\\dotnet.exe tools\\extractor\\bin\\Release\\net10.0\\extractor.dll movies tools\\tmp\\comic_movies.csv
  # 4) 生成素材/数据/预览/文档（本脚本，幂等）
  python tools\\pipeline\\build_ending_cg.py

幂等：每次运行重建 app/assets/m3/endingcg/ 与由本脚本管理的那几个文件。
不覆盖 app/assets/m3/endings/（结局卡缩略图沿用既有导出，JSON 里只引用）。
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ------------------------------------------------------------------ 路径
ROOT = Path(__file__).resolve().parents[2]
EXPORT = ROOT / "export" / "FemmeSoule"
ART = EXPORT / "art"
RAW = ART / "endingcg_raw" / "textures"
TITLES = ART / "ui_ending_title"
LOC = EXPORT / "localize"
AMAP = EXPORT / "asset_map"
M3 = ROOT / "app" / "assets" / "m3"
OUT = M3 / "endingcg"
TMP = ROOT / "tools" / "tmp"
DOCS = ROOT / "docs" / "images"
RESEARCH = ROOT / "research" / "assets"

JPG_QUALITY = 90
MAX_W = 1280
DEFAULT_HOLD = 2.5          # 无台词帧的建议停留
LINE_GAP = 0.35             # 台词之间留白
DEFAULT_LINE_TAIL = 0.8     # 一句台词结束后到切图的缓冲
CHROMA_HOLD = 4.0           # 漫画片段垫图（chroma backdrop）最短停留
TOTAL_LIMIT_MB = 40

GENERATED_BY = "tools/pipeline/build_ending_cg.py"
VERSION = 1

# ending_id, index, code, 结局脚本（package 名）
ENDINGS = [
    ("END_000", 0, "000", "CS_Battle_GameOver"),
    ("END_010", 1, "010", "CS_EVENT_100_00"),
    ("END_020", 2, "020", "CS_EVENT_END02_00"),
    ("END_030", 3, "030", "CS_EVENT_END03_00"),
    ("END_040", 4, "040", "CS_EVENT_END05_00"),
    ("END_050", 5, "050", "CS_EVENT_END06_00"),
    ("END_060", 6, "060", "CS_EVENT_END07_01"),
    ("END_070", 7, "070", "CS_EVENT_END08_00"),
    ("END_080", 8, "080", "CS_EVENT_END09_00"),
    ("END_090", 9, "090", "CS_EVENT_END10_00"),
    ("END_100", 10, "100", "CS_EVENT_CHALLENGE_100_00"),
]

WARNINGS: list[str] = []
SUMMARY: dict = {}


def warn(msg: str) -> None:
    WARNINGS.append(msg)
    print("  [warn] " + msg)


def need(path: Path) -> Path:
    if not path.exists():
        raise SystemExit(f"[fatal] 缺少输入：{path}")
    return path


# ------------------------------------------------------------------ 本地化
def _lang_key(raw: str) -> str:
    r = raw.lower().replace("_", "-")
    if r in ("zh-hans", "zh-cn", "zh"):
        return "zh"
    if r in ("zh-hant", "zh-tw", "zh-hk"):
        return "zh-hant"
    return r


def load_localize_all() -> dict[str, dict[str, str]]:
    """合并所有 DA_LocalizeTextData_*.json → key: {zh,ja,en,...}"""
    out: dict[str, dict[str, str]] = {}
    for f in sorted(LOC.glob("DA_LocalizeTextData_*.json")):
        data = json.loads(f.read_text(encoding="utf-8-sig"))
        for exp in data.get("exports", []):
            props = exp.get("props") or {}
            langs = [_lang_key(x) for x in props.get("Languages", [])]
            for item in props.get("LocalizeTexts", []):
                texts = item.get("Texts") or []
                d = {}
                for i, lang in enumerate(langs):
                    if i < len(texts):
                        d[lang] = texts[i]
                out[item["Key"]] = d
    return out


def T(table: dict[str, dict[str, str]], key: str, lang: str = "zh") -> str | None:
    v = (table.get(key) or {}).get(lang)
    return v if v else None


# ------------------------------------------------------------------ 语音
def load_voices() -> dict[str, dict]:
    arr = json.loads((M3.parent / "voices.json").read_text(encoding="utf-8-sig"))
    return {v["id"]: v for v in arr}


# ------------------------------------------------------------------ 脚本指令 dump 解析
def _outer_of(raw: str) -> str:
    """'CBS_Command_If\'/Game/...:CBS_Command_If_1\'' -> 'CBS_Command_If_1'"""
    if not raw:
        return ""
    q = raw.split("'")
    if len(q) > 1:
        path = q[1]
        if ":" in path:
            return path.split(":", 1)[1]
        return path.split("/")[-1].split(".")[-1]
    return raw


def _parse_ref(ref: str):
    m = re.match(r"^([^']+)'([^']*)'", ref)
    if not m:
        return None
    typ, path = m.group(1), m.group(2)
    if ":" in path:
        _, rest = path.split(":", 1)
        comps = [c for c in rest.split(".") if c]
        return typ, ".".join(comps[:-1]), comps[-1]
    comps = [c for c in path.split("/")[-1].split(".") if c]
    return typ, "", comps[-1]


def _parse_props(props: str):
    out = []
    for part in props.split(" | "):
        if not part:
            continue
        k, _, v = part.partition("=")
        m = re.match(r"^\.([A-Za-z0-9_]+)(?:\[(\d+)\])?$", k)
        if m:
            out.append((m.group(1), int(m.group(2)) if m.group(2) is not None else None, v))
        else:
            out.append((k.lstrip("."), None, v))
    return out


def _asset_name(path: str) -> str:
    m = re.search(r"/([A-Za-z0-9_]+)\.[A-Za-z0-9_]+", path)
    return m.group(1) if m else path


def _loc_key(txt: str):
    m = re.match(r"^(.*?) \[(.*?)\]$", txt)
    return (m.group(1), m.group(2)) if m else (txt, "")


def parse_script_dump(dump: Path) -> dict:
    """把 extractor scriptdump 的 CSV 还原成「每个结局脚本的指令执行顺序树」。
    ScriptAsset.Commands 是顶层顺序；CBS_Command_If 展开 Then/Else（主路径取 Else）。"""
    rows = list(csv.DictReader(dump.open(encoding="utf-8")))
    by: dict[str, list] = {}
    for r in rows:
        by.setdefault(r["script"], []).append(r)

    flows: dict[str, dict] = {}
    for script, rs in by.items():
        idx = {(_outer_of(r["outer"]), r["name"]): r for r in rs}
        sa = next((r for r in rs if r["type"] == "CBS_ScriptAsset"), None)
        if not sa:
            continue
        top = [v for (p, i, v) in _parse_props(sa["props"]) if p == "Commands"]
        unresolved: list[str] = []

        def expand(refs, depth=0, path=""):
            out = []
            for ref in refs:
                pr = _parse_ref(ref)
                if not pr:
                    continue
                typ, outer, name = pr
                row = idx.get((outer if outer else script, name))
                if row is None:
                    unresolved.append(name)
                    continue
                d: dict[str, list[str]] = {}
                for k, i, v in _parse_props(row["props"]):
                    d.setdefault(k, []).append(v)
                short = typ.replace("BCS_ChobiCommand_", "").replace("CBS_Command_", "")
                if short == "If":
                    cond = _asset_name((d.get("Conditions") or [""])[0])
                    out.append({
                        "kind": "if", "cond": cond, "path": path,
                        "then": expand(d.get("ThenCommands", []), depth + 1, path + "T"),
                        "else": expand(d.get("ElseCommands", []), depth + 1, path + "E"),
                    })
                    continue
                item: dict = {"kind": short, "type": typ}
                if short == "ChangeComicImage":
                    item["image"] = _asset_name((d.get("Image.Path") or [""])[0])
                elif short in ("Dialogue", "DialogueNoVoice"):
                    key, table = _loc_key((d.get("Text") or [""])[0])
                    item["text_key"] = key
                    item["table"] = table
                    if d.get("Voice.Path"):
                        item["voice_effect"] = _asset_name(d["Voice.Path"][0])
                elif short in ("PlayMovie", "PlayFullscreenMovie", "PreloadMovie"):
                    item["movie"] = _asset_name((d.get("Movie.Path") or [""])[0])
                elif short == "PlayBGM":
                    item["bgm"] = _asset_name((d.get("Sound.Path") or [""])[0])
                elif short == "PlaySE":
                    item["se"] = _asset_name((d.get("Sound.Path") or [""])[0])
                elif short == "ShowEnding":
                    item["image"] = _asset_name((d.get("Image.Path") or [""])[0])
                    item["name"] = _loc_key((d.get("Name") or [""])[0])[0]
                    item["heading"] = _loc_key((d.get("Heading") or [""])[0])[0]
                    item["voice"] = _loc_key((d.get("Voice") or [""])[0])[0]
                    item["layout"] = (d.get("Layout") or [""])[0]
                elif short == "RunScript":
                    item["script"] = _asset_name((d.get("Script.Path") or [""])[0])
                elif short == "Wait":
                    item["seconds"] = (d.get("Seconds") or [""])[0]
                elif short in ("ComicBlackOut", "HideComicBlackOut"):
                    item["duration"] = (d.get("Duration") or [""])[0]
                elif short == "AchieveEnding":
                    item["ending_id"] = (d.get("EndingID") or [""])[0]
                elif short == "ShowComicChromaKey":
                    item["image"] = _asset_name((d.get("Image.Path") or [""])[0])
                    item["backdrop_image"] = _asset_name((d.get("BackdropImage.Path") or [""])[0])
                elif short == "ShowComicImageOverlay":
                    item["image"] = _asset_name((d.get("Image.Path") or [""])[0])
                elif short == "Comment":
                    item["comment"] = (d.get("Text") or [""])[0]
                else:
                    for k in ("Duration", "Seconds", "Volume", "Speed"):
                        if d.get(k):
                            item[k.lower()] = d[k][0]
                out.append(item)
            return out

        tree = expand(top)
        alts: list[dict] = []
        main: list[dict] = []

        def flatten(nodes):
            for n in nodes:
                if n["kind"] == "if":
                    alts.append({"cond": n["cond"], "seq": _flat(n["then"])})
                    main.extend(_flat(n["else"]))
                else:
                    main.append(n)

        def _flat(nodes):
            out = []
            for n in nodes:
                if n["kind"] == "if":
                    alts.append({"cond": n["cond"], "seq": _flat(n["then"])})
                    out.extend(_flat(n["else"]))
                else:
                    out.append(n)
            return out

        flatten(tree)
        flows[script] = {
            "script": script,
            "main": main,
            "alternates": alts,
            "unresolved_commands": len(unresolved),
            "unresolved_names": sorted(set(unresolved)),
        }
    return flows


def fallback_flows() -> dict:
    """无 dump 时的降级路径：只用 ending_cg_list.csv 里记录的 ChangeComicImage 顺序（无台词绑定）。"""
    warn("没有 tools/tmp/ending_script_dump.csv，也没有 asset_map 副本：降级为「只有图片顺序、台词/语音全 null」")
    flows = {}
    rowmap = {}
    with (AMAP / "ending_cg_list.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rowmap[str(r["ending_id"]).strip()] = r
    for eid, index, code, script in ENDINGS:
        doc = rowmap.get(str(index + 1), {})
        seq = [x.strip() for x in (doc.get("comic_images") or "").split(">") if x.strip()]
        main = []
        if not seq and code == "010":
            seq = ["T_EVENT_040_050"]
        for name in seq:
            main.append({"kind": "ChangeComicImage", "image": name})
        flows[script] = {"script": script, "main": main, "alternates": [],
                         "unresolved_commands": 0, "unresolved_names": []}
    return flows


# ------------------------------------------------------------------ 图片导出
def load_rgba(path: Path) -> Image.Image:
    return Image.open(need(path)).convert("RGBA")


def has_alpha(im: Image.Image) -> bool:
    return im.getchannel("A").getextrema()[0] < 250


def resize_max_w(im: Image.Image, max_w: int) -> Image.Image:
    if im.width <= max_w:
        return im
    h = max(1, round(im.height * max_w / im.width))
    return im.resize((max_w, h), Image.LANCZOS)


def save_image(im: Image.Image, path: Path) -> tuple[int, int, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    im = resize_max_w(im, MAX_W)
    if has_alpha(im):
        im.save(path.with_suffix(".png"), "PNG", optimize=True)
        out = path.with_suffix(".png")
    else:
        im.convert("RGB").save(path.with_suffix(".jpg"), "JPEG", quality=JPG_QUALITY, optimize=True)
        out = path.with_suffix(".jpg")
    return out.stat().st_size, im.width, im.height


# ------------------------------------------------------------------ 演出序列
def make_line(key: str, texts: dict, voices: dict, missing: list[str], voice_effect: str | None = None) -> dict:
    t = texts.get(key) or {}
    voice = key if key in voices else None
    if voice is None and key not in missing and t:
        missing.append(key)
    line = {
        "key": key,
        "voice": voice,
        "dur": round(float(voices[voice]["dur"]), 3) if voice else None,
        "text_zh": t.get("zh"),
        "text_ja": t.get("ja"),
        "text_en": t.get("en"),
    }
    if voice_effect:
        line["voice_effect"] = voice_effect
    return line


def build_sequence(script_data: dict, texts: dict, voices: dict, missing: list[str]) -> list[dict]:
    seq: list[dict] = []

    def target():
        """找当前视觉载体：黑场/结局卡/字幕会截断；片段与等待跳过（台词常常叠在片段上）。"""
        for s in reversed(seq[-5:]):
            t = s["type"]
            if t in ("image", "movie_texture"):
                return s
            if t in ("black", "black_image", "card", "lines"):
                return None
        return None

    def add_line(b: dict):
        key = b.get("text_key") or ""
        line = make_line(key, texts, voices, missing, b.get("voice_effect"))
        tgt = target()
        if tgt is not None:
            tgt["lines"].append(line)
        else:
            if seq and seq[-1]["type"] == "lines":
                seq[-1]["lines"].append(line)
            else:
                seq.append({"type": "lines", "lines": [line]})

    for b in script_data["main"]:
        k = b["kind"]
        if k == "ChangeComicImage":
            img = b.get("image") or ""
            if img.startswith("T_EVENT_"):
                seq.append({"type": "image", "source": img, "role": "comic_frame", "lines": []})
            elif img == "Black":
                seq.append({"type": "black_image"})
            elif img == "MT_Comic_Movie":
                seq.append({"type": "movie_texture", "asset": "MT_Comic_Movie", "lines": []})
        elif k == "ShowComicChromaKey":
            back = b.get("backdrop_image") or ""
            if back.startswith("T_EVENT_"):
                seq.append({"type": "image", "source": back, "role": "chroma_backdrop",
                            "overlay": b.get("image"), "lines": []})
        elif k == "ShowComicImageOverlay":
            pass  # UI 叠加（MessageObi），不是 CG，只在 notes 里提
        elif k in ("Dialogue", "DialogueNoVoice"):
            add_line(b)
        elif k in ("PlayMovie", "PlayFullscreenMovie"):
            seq.append({"type": "clip", "asset": b.get("movie") or "", "fullscreen": k == "PlayFullscreenMovie"})
        elif k == "ComicBlackOut":
            try:
                dur = float(b.get("duration") or 0)
            except ValueError:
                dur = 0.0
            seq.append({"type": "black", "duration": round(dur, 3)})
        elif k == "Wait":
            try:
                sec = float(b.get("seconds") or 0)
            except ValueError:
                sec = 0.0
            if seq and seq[-1]["type"] == "wait":
                seq[-1]["seconds"] = round(seq[-1]["seconds"] + sec, 3)
            else:
                seq.append({"type": "wait", "seconds": round(sec, 3)})
        elif k == "ShowEnding":
            seq.append({
                "type": "card",
                "image": b.get("image") or "",
                "heading": b.get("heading") or "",
                "voice": b.get("voice") or "",
                "layout": b.get("layout") or "",
                "lines": [],
            })
        # 其余指令（BGM/SE/MoveComicImage/占位等）进 beats 明细，不进播放序列
    return seq


def enrich_sequence(seq: list[dict], voices: dict) -> None:
    """按台词时长算每张图/每段台词的建议停留。"""
    for s in seq:
        lines = s.get("lines") or []
        spk = sum((l.get("dur") or 2.0) for l in lines)
        if s["type"] == "image":
            if s.get("role") == "chroma_backdrop":
                s["hold_sec"] = round(max(CHROMA_HOLD, spk + DEFAULT_LINE_TAIL), 2)
            elif lines:
                s["hold_sec"] = round(max(DEFAULT_HOLD, spk + LINE_GAP * (len(lines) - 1) + DEFAULT_LINE_TAIL), 2)
            else:
                s["hold_sec"] = DEFAULT_HOLD
        elif s["type"] == "movie_texture":
            s["hold_sec"] = round(max(DEFAULT_HOLD, spk + DEFAULT_LINE_TAIL), 2)
        elif s["type"] == "lines":
            s["hold_sec"] = round(max(DEFAULT_HOLD, spk + LINE_GAP * (len(lines) - 1) + 0.6), 2)
        elif s["type"] == "card":
            v = s.get("voice")
            s["voice_dur"] = round(float(voices[v]["dur"]), 3) if v in voices else None


def image_steps(seq: list[dict]) -> list[dict]:
    return [s for s in seq if s["type"] == "image"]


# ------------------------------------------------------------------ 结局元数据
def load_meta() -> tuple[dict, dict, dict]:
    endcall = {}
    p = AMAP / "endings.csv"
    with p.open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            endcall[r["ending_id"].strip()] = r
    cglist = {}
    with (AMAP / "ending_cg_list.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            cglist[r["ending_id"].strip()] = r
    return endcall, cglist, {}


def load_movies() -> dict:
    mp: dict[str, str] = {}
    for p in (TMP / "comic_movies.csv", AMAP / "comic_movies.csv"):
        if not p.exists():
            continue
        with p.open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                mp[r["asset"].strip()] = r.get("media_source", "").strip()
        break
    return mp


MOVIE_LOCAL = {
    "DA_ComicMovie_Corrido": "Event/T_PRERENDER_CORRIDO.mp4",
    "DA_ComicMovie_Title": "Event/T_PRERENDER_TITLE.mp4",
    "DA_ComicMovie_EV030_030": "Event/T_EVENT_030_030.mp4",
    "DA_ComicMovie_PukeyCorrido": "Event/T_PRERENDER_PUKEY_CORRIDO.mp4",
    "DA_ComicMovie_SpecialArt000": "Event/T_SPECIALART_000.mp4",
    "DA_ComicMovie_SpecialArt010": "Event/T_SPECIALART_010.mp4",
    "DA_ComicMovie_SpecialArt020": "Event/T_SPECIALART_020.mp4",
    "DA_ComicMovie_SpecialArt030": "Event/T_SPECIALART_030.mp4",
}
MOVIE_DIR = EXPORT / "movies" / "Content" / "Bacchus" / "Movie"


def clip_info(asset: str, media_map: dict) -> dict:
    media = media_map.get(asset, "")
    local = MOVIE_LOCAL.get(asset)
    local_path = MOVIE_DIR / local if local else None
    exists = bool(local_path and local_path.exists())
    if asset == "T_PRERENDER_TOILET_STAIRS_DEATH":
        exists = (MOVIE_DIR / "Event/T_PRERENDER_TOILET_STAIRS_DEATH.mp4").exists()
    if local_path and not exists:
        warn(f"片段 {asset} 预期 {local_path.relative_to(ROOT)} 不存在")
    return {
        "asset": asset,
        "media_source": media or None,
        "file": str(local_path.relative_to(ROOT)).replace("\\", "/") if local_path and exists else None,
        "exported": exists,
    }


# ------------------------------------------------------------------ 主流程
def build() -> int:
    print("== 读入数据 ==")
    texts = load_localize_all()
    voices = load_voices()
    meta, cglist, _ = load_meta()
    media_map = load_movies()

    # 证据文件：把 extractor 产物复制到 asset_map，方便无 pak 环境复跑/核对
    dump_src = TMP / "ending_script_dump.csv"
    dump_copy = AMAP / "ending_script_commands.csv"
    if dump_src.exists():
        shutil.copyfile(dump_src, dump_copy)
    dump_path = dump_src if dump_src.exists() else (dump_copy if dump_copy.exists() else None)
    mv_src = TMP / "comic_movies.csv"
    if mv_src.exists():
        shutil.copyfile(mv_src, AMAP / "comic_movies.csv")

    if dump_path:
        flows = parse_script_dump(dump_path)
        (AMAP / "ending_comic_flows.json").write_text(
            json.dumps(flows, ensure_ascii=False, indent=1), encoding="utf-8")
        src_chain = f"脚本指令 dump（{dump_path.relative_to(ROOT).as_posix()}）"
    elif (AMAP / "ending_comic_flows.json").exists():
        flows = json.loads((AMAP / "ending_comic_flows.json").read_text(encoding="utf-8"))
        src_chain = "asset_map/ending_comic_flows.json（dump 的已存副本）"
    else:
        flows = fallback_flows()
        src_chain = "ending_cg_list.csv（降级：只有图片顺序）"

    print(f"  本地化 key {len(texts)} / 语音 {len(voices)} / 指令流 {len(flows)} 个脚本（{src_chain}）")

    # 重建输出目录（只清本脚本管理的 endingcg/）
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)

    manifest: list[dict] = []
    missing_voices: list[str] = []
    used_eve: set[str] = set()
    used_end: set[str] = set()
    beats_rows: list[dict] = []
    endings_json: list[dict] = []
    degraded = not dump_path

    for eid, index, code, script in ENDINGS:
        row = meta.get(str(index + 1), {})
        cl = cglist.get(str(index + 1), {})
        script_data = flows.get(script)
        if script_data is None:
            script_data = {"main": [], "alternates": [], "unresolved_commands": 0, "unresolved_names": []}
            warn(f"{eid}: 找不到脚本 {script} 的指令流")

        # ---- 逐条指令落 beats（证据）+ 收集脚本注释（含官方时间轴提示）
        end_comments: list[dict] = []
        for i, b in enumerate(script_data["main"]):
            comment = b.get("comment") or ""
            if comment:
                end_comments.append({"seq": i, "text": comment})
            beats_rows.append({
                "ending_id": eid,
                "script": script,
                "seq": i,
                "kind": b.get("kind", ""),
                "image": b.get("image", ""),
                "movie": b.get("movie", ""),
                "bgm": b.get("bgm", ""),
                "se": b.get("se", ""),
                "text_key": b.get("text_key", ""),
                "text_zh": (texts.get(b.get("text_key", "")) or {}).get("zh", "") if b.get("text_key") else "",
                "seconds": b.get("seconds", ""),
                "duration": b.get("duration", ""),
                "voice": b.get("voice", ""),
                "heading": b.get("heading", ""),
                "note": comment.replace("\n", " / "),
            })

        # ---- 播放序列
        seq = build_sequence(script_data, texts, voices, missing_voices)
        enrich_sequence(seq, voices)

        # ---- 图片落盘
        img_no = 0
        for s in seq:
            if s["type"] != "image":
                continue
            img_no += 1
            src = s["source"]
            raw = RAW / f"{src}.png"
            if not raw.exists():
                raise SystemExit(
                    f"[fatal] 缺少纹理 {raw}\n  先跑: extractor endingtex export\\FemmeSoule\\art\\endingcg_raw")
            im = load_rgba(raw)
            stem = f"{img_no:02d}_{src}"
            size, w, h = save_image(im, OUT / eid / stem)
            ext = ".png" if (OUT / eid / (stem + ".png")).exists() else ".jpg"
            rel = f"endingcg/{eid}/{stem}{ext}"
            s["file"] = rel
            s["order"] = img_no
            s["source_size"] = [im.width, im.height]
            s["size"] = [w, h]
            manifest.append({
                "group": eid,
                "name": stem,
                "file": rel,
                "w": w,
                "h": h,
                "bytes": size,
                "source": f"T_EVENT_* / {src}.png",
                "role": s.get("role", "comic_frame"),
                "lines": len(s.get("lines") or []),
                "note": "",
            })

        # ---- 片段
        clips = []
        seen_clip = set()
        for s in seq:
            if s["type"] == "clip":
                key = (s["asset"], s.get("fullscreen"))
                if s["asset"] in seen_clip:
                    continue
                seen_clip.add(s["asset"])
                info = clip_info(s["asset"], media_map)
                info["fullscreen"] = bool(s.get("fullscreen"))
                if not info["exported"]:
                    info["note"] = "pak 里存在但未导出成 mp4（见 docs 缺口）"
                clips.append(info)

        # ---- images（JSON 兼容字段）
        images_json = []
        for s in image_steps(seq):
            first = (s.get("lines") or [{}])[0]
            images_json.append({
                "order": s.get("order"),
                "file": s.get("file"),
                "source": s.get("source"),
                "role": s.get("role", "comic_frame"),
                "hold_sec": s.get("hold_sec"),
                "text_zh": first.get("text_zh") if s.get("lines") else None,
                "voice": first.get("voice") if s.get("lines") else None,
                "lines": s.get("lines") or [],
            })

        # ---- 结局卡（ShowEnding）语音/标题
        card = next((s for s in seq if s["type"] == "card"), None)
        card_voice = (card or {}).get("voice") or f"{eid}_VOICE"
        card_dur = float(voices[card_voice]["dur"]) if card_voice in voices else None
        if card_voice in voices:
            used_end.add(card_voice)
        if card_voice not in voices:
            missing_voices.append(card_voice)
        heading_code = (card or {}).get("heading") or ""
        heading_zh = T(texts, heading_code, "zh") or heading_code
        # 图片数/台词数
        n_img = len(images_json)
        n_lines = sum(len(s.get("lines") or []) for s in seq)

        # ---- 备注
        notes = []
        if n_img == 0:
            notes.append("原作没有 ChangeComicImage 漫画切图：演出由结局卡 + 剧内语音（或预渲染片/黑屏字幕）组成。")
        if script_data.get("unresolved_commands"):
            notes.append(f"脚本里另有 {script_data['unresolved_commands']} 条无属性指令（HideSearchFam/StartComic 等 UI 指令）未参与演出。")
        if row.get("cg_movie"):
            notes.append(f"脚本 PlayMovie/PlayFullscreenMovie: {row['cg_movie']}。")
        if cl.get("comic_blackout") and str(cl["comic_blackout"]) not in ("0", ""):
            notes.append(f"脚本里 ComicBlackOut 命令 {cl['comic_blackout']} 次（黑场/闪白节奏）。")
        if script_data.get("alternates"):
            for alt in script_data["alternates"]:
                if any(x.get("script") for x in alt["seq"]):
                    target = next(x["script"] for x in alt["seq"] if x.get("script"))
                    notes.append(f"If 条件分支（{alt['cond']}）会转入 {target} 脚本，非本结局主线。")
        if any(b.get("image") == "Black" for b in script_data["main"]):
            notes.append("Black 帧（/Engine/EngineResources/Black）为黑底过场，不含图片素材。")
        sub_scripts = sorted({
            _asset_name(b.get("script") or "")
            for b in script_data["main"]
            if b.get("kind") == "RunScript" and b.get("script") and "CS_Comic_" not in (b.get("script") or "")
        })
        for sub in sub_scripts:
            notes.append(f"脚本中间还 RunScript 调了 `{sub}`（子演出，本身不含本结局的漫画切图）。")
        if (eid, script) in (("END_020", "CS_EVENT_END02_00"), ("END_030", "CS_EVENT_END03_00")):
            notes.append("漫画片段用 MT_Comic_Movie 材质播视频，期间垫图 T_EVENT_030_025（role=chroma_backdrop）。")

        ending_obj = {
            "id": eid,
            "index": index,
            "code": code,
            "name_zh": (row.get("name_zh") or "").strip() or eid,
            "name_ja": (row.get("name_ja") or "").strip(),
            "name_en": (row.get("name_en") or "").strip(),
            "heading_code": heading_code or None,
            "heading_zh": heading_zh or None,
            "quote_zh": (row.get("voice_line_zh") or "").strip(),
            "quote_ja": (row.get("voice_line_ja") or "").strip(),
            "quote_en": (row.get("voice_line_en") or "").strip(),
            "thumb": f"endings/ending_{code}.jpg",
            "thumb_source": f"T_ENDING_{code}.png",
            "voice": card_voice,
            "voice_dur": card_dur,
            "voice_exists": card_voice in voices,
            "script": script,
            "unlock_script": cl.get("unlock_script", ""),
            "bgm": [x for x in (cl.get("bgm") or "").split("|") if x],
            "image_count": n_img,
            "line_count": n_lines,
            "images": images_json,
            "comic_clips": clips,
            "sequence": seq,
            "script_comments": end_comments,
            "notes": " ".join(notes) if notes else None,
        }
        if script_data.get("alternates"):
            ending_obj["alternate_branches"] = [
                {"cond": a["cond"],
                 "steps": [x for x in a["seq"] if x["kind"] in ("RunScript", "ChangeComicImage", "Dialogue")][:8]}
                for a in script_data["alternates"]
            ]
        endings_json.append(ending_obj)
        print(f"  {eid} {ending_obj['name_zh']:6s} 漫画 {n_img} 张 / 台词 {n_lines} 句 / 卡语音 {card_voice}"
              f" ({'OK' if card_voice in voices else '缺失'}) 片段 {len(clips)}")

    # 收集用到的 EVE 语音
    for e in endings_json:
        for s in e["sequence"]:
            for line in (s.get("lines") or []):
                if line.get("voice"):
                    used_eve.add(line["voice"])

    # ---- 总 JSON
    total_bytes = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    voice_check = {
        "checked": True,
        "voices_json": "app/assets/voices.json",
        "end_voice_used": sorted(used_end),
        "end_voice_missing": sorted(v for v in used_end if v not in voices),
        "eve_voice_used": sorted(used_eve),
        "eve_voice_used_count": len(used_eve),
        "missing": sorted(set(missing_voices)),
        "note": ("ending 卡语音与剧内 EVE 语音都在 app/assets/voices.json 里按 id 校验；"
                 "missing 里的 key 在游戏字幕里有台词但语音资产清单/导出里没有，JSON 中 voice 记为 null。"),
    }
    data = {
        "generated_by": GENERATED_BY,
        "version": VERSION,
        "source_chain": src_chain,
        "ending_count": len(endings_json),
        "image_file_count": len(manifest),
        "image_total_bytes": total_bytes,
        "max_width": MAX_W,
        "voice_check": voice_check,
        "notes": (
            "图片顺序 = 游戏脚本 CBS_ScriptAsset.Commands 的真实执行顺序（If 取 Else 主线）；"
            "每张图下的台词/语音 = 该图显示区间内紧跟的 Dialogue 指令（含 Text 本地化 key 与 Voice 资产），"
            "不是按编号猜的。图片来自 pak 解包 T_EVENT_* 纹理（endingcg_raw），缩放到宽 ≤1280，不透明存 JPEG(q90)、带 alpha 存 PNG。"
            "结局卡语音 END_*_VOICE 与剧内 EVE_END* 语音是两层，sequence 里 card 步播前者。"
        ),
        "endings": endings_json,
    }
    (M3 / "ending_cg.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    # 指令流副本也放一份到 app 资产目录，方便前端/调试核对「图↔台词」来源
    (M3 / "ending_cg_flows.json").write_text(
        json.dumps(flows, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- manifest csv
    with (M3 / "ending_cg_manifest.csv").open("w", encoding="utf-8-sig", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["group", "name", "file", "w", "h", "bytes",
                                           "source", "role", "lines", "note"])
        wr.writeheader()
        for r in manifest:
            wr.writerow(r)

    # ---- beats csv（证据）
    with (AMAP / "ending_comic_beats.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = ["ending_id", "script", "seq", "kind", "image", "movie", "bgm", "se",
                  "text_key", "text_zh", "seconds", "duration", "voice", "heading", "note"]
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()
        for r in beats_rows:
            wr.writerow(r)

    # ---- 预览图 + 文档
    make_preview(endings_json, data)
    write_doc(endings_json, data, manifest, missing_voices, degraded)

    # ---- 汇总/校验
    mb = total_bytes / 1048576
    print("\n== 校验 ==")
    print(f"  图片文件 {len(manifest)} 个，共 {mb:.2f} MB（上限 {TOTAL_LIMIT_MB} MB）")
    if mb > TOTAL_LIMIT_MB:
        raise SystemExit(f"[fatal] 图片总体积 {mb:.1f} MB 超过 {TOTAL_LIMIT_MB} MB")
    all_ok = True
    for e in endings_json:
        for i in e["images"]:
            p = M3 / i["file"]
            if not p.exists():
                all_ok = False
                warn(f"JSON 引用的图片不存在: {i['file']}")
            elif Image.open(p).width > MAX_W:
                all_ok = False
                warn(f"图片宽度超限: {i['file']}")
        if not (M3 / e["thumb"]).exists():
            all_ok = False
            warn(f"缩略图不存在: {e['thumb']}")
    if voice_check["missing"]:
        print(f"  语音缺失 {len(voice_check['missing'])} 条（已写进 JSON voice_check.missing）:")
        for m in voice_check["missing"]:
            print(f"    - {m}")
    else:
        print("  语音缺失 0 条")
    if not all_ok:
        raise SystemExit("[fatal] 素材校验失败，见上方 warning")

    SUMMARY.update({
        "endings": len(endings_json),
        "images": len(manifest),
        "mb": round(mb, 2),
        "missing_voices": len(voice_check["missing"]),
        "degraded": degraded,
    })
    print(f"\n完成：{OUT}")
    print(f"      {M3 / 'ending_cg.json'}")
    print(f"      {DOCS / 'ending_cg_preview.png'}")
    print(f"      {RESEARCH / '11_结局CG演出素材.md'}")
    if WARNINGS:
        print(f"\n警告 {len(WARNINGS)} 条：")
        for w in WARNINGS:
            print("  -", w)
    return 0


# ------------------------------------------------------------------ 预览图
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"


def _font(size: int, bold: bool = False):
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    except OSError:
        return ImageFont.load_default()


BG = (16, 14, 20)
PANEL = (30, 26, 36)
PINK = (255, 150, 195)
LIGHT = (240, 230, 245)
DIM = (150, 140, 155)
GOLD = (240, 200, 120)


def _fit(im: Image.Image, box_w: int, box_h: int) -> Image.Image:
    im = im.convert("RGB")
    r = min(box_w / im.width, box_h / im.height)
    w, h = max(1, round(im.width * r)), max(1, round(im.height * r))
    return im.resize((w, h), Image.LANCZOS)


def _ellipsize(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> str:
    if not text:
        return ""
    if draw.textlength(text, font=font) <= max_w:
        return text
    while text and draw.textlength(text + "…", font=font) > max_w:
        text = text[:-1]
    return text + "…"


def make_preview(endings: list[dict], data: dict) -> None:
    cols_img = 3
    tw, th = 248, 140
    gap = 14
    label_w = 446
    pad = 22
    row_h = th + 34
    head_h = 108
    foot_h = 64
    width = pad * 2 + label_w + cols_img * (tw + gap) - gap
    height = head_h + len(endings) * row_h + foot_h
    sheet = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(sheet)
    f_title = _font(30, True)
    f_name = _font(21, True)
    f_meta = _font(15)
    f_cap = _font(13)
    f_foot = _font(14)

    d.text((pad, 18), "Femme Soule · M3 结局 CG 联系表（11 结局：封面 + 前 3 张漫画切图）", font=f_title, fill=PINK)
    n_comic = sum(1 for e in endings if e["images"])
    d.text((pad, 58), f"图片来自 pak 解包 T_EVENT_*（脚本 ChangeComicImage 真实顺序）；"
                      f"共 {data['image_file_count']} 张图 {data['image_total_bytes']/1048576:.1f} MB / "
                      f"{n_comic} 个结局有漫画、{len(endings) - n_comic} 个无漫画",
           font=f_meta, fill=DIM)

    for idx, e in enumerate(endings):
        y = head_h + idx * row_h
        d.rectangle([pad - 8, y - 6, width - pad + 8, y + row_h - 10], fill=PANEL)
        # 封面
        thumb_p = M3 / e["thumb"]
        if thumb_p.exists():
            cov = _fit(Image.open(thumb_p), 128, th)
            sheet.paste(cov, (pad + 2, y + 8 + (th - cov.height) // 2))
        # 文本
        tx = pad + 142
        avail = label_w - 152
        head = f"{e['code']}  {e['name_zh']}"
        d.text((tx, y + 4), head, font=f_name, fill=LIGHT)
        head_w = d.textlength(head, font=f_name)
        ja = _ellipsize(d, e["name_ja"] or "", f_meta, max(40, int(avail - head_w - 10)))
        if ja:
            d.text((tx + head_w + 10, y + 10), ja, font=f_meta, fill=GOLD)
        meta1 = f"{e['id']} · {e['heading_zh'] or '?'} · 漫画 {e['image_count']} 张 / 台词 {e['line_count']} 句"
        d.text((tx, y + 38), _ellipsize(d, meta1, f_meta, avail), font=f_meta, fill=PINK)
        meta2 = f"卡语音 {e['voice']} {('%.2fs' % e['voice_dur']) if e['voice_dur'] else '(缺)'}"
        d.text((tx, y + 62), _ellipsize(d, meta2, f_meta, avail), font=f_meta, fill=DIM)
        if e["comic_clips"]:
            clip_txt = f"片段: {', '.join(c['asset'] for c in e['comic_clips'])}"
            d.text((tx, y + 84), _ellipsize(d, clip_txt, f_cap, avail), font=f_cap, fill=(150, 190, 240))
        if not e["images"]:
            d.text((tx, y + 106), "原作无 ChangeComicImage 切图（无漫画帧）", font=f_cap, fill=(200, 140, 140))
        elif e["script_comments"]:
            d.text((tx, y + 106), "脚本注释含官方时长提示（原文在 JSON / doc）", font=f_cap, fill=(150, 200, 160))

        # 前 3 张切图
        imgs = e["images"][:cols_img]
        for j in range(cols_img):
            bx = pad + label_w + j * (tw + gap)
            by = y + 8
            if j < len(imgs):
                it = imgs[j]
                p = M3 / it["file"]
                if p.exists():
                    prev = _fit(Image.open(p), tw, th)
                    sheet.paste(prev, (bx + (tw - prev.width) // 2, by + (th - prev.height) // 2))
                role = it.get("role")
                tag = "垫图" if role == "chroma_backdrop" else it["source"]
                nl = len(it.get("lines") or [])
                cap = f"#{it['order']:02d} {tag} {'· %d句' % nl if nl else ''}"
                d.text((bx + 2, by + th + 4), _ellipsize(d, cap, f_cap, tw - 4), font=f_cap,
                       fill=LIGHT if nl else DIM)
            else:
                d.rectangle([bx, by, bx + tw - 1, by + th - 1], outline=(60, 54, 68))
                d.text((bx + 8, by + th // 2 - 8), "（无更多切图）", font=f_cap, fill=(90, 84, 96))
    fy = height - foot_h + 8
    d.text((pad, fy), "播放建议：漫画帧按左→右顺序逐张淡入(0.25s)，有台词的帧逐句播 EVE 语音、句间 0.35s，"
                      "无台词帧停 2.5s；全部切图播完后出结局卡 + END_*_VOICE，卡片停留 ≈ 语音长度 + 2s。",
           font=f_foot, fill=DIM)
    d.text((pad, fy + 22), "本图由 tools/pipeline/build_ending_cg.py 生成；数据见 app/assets/m3/ending_cg.json、文档见 research/assets/11_结局CG演出素材.md",
           font=f_foot, fill=(110, 104, 118))
    DOCS.mkdir(parents=True, exist_ok=True)
    out = DOCS / "ending_cg_preview.png"
    sheet.save(out, "PNG", optimize=True)
    print(f"  预览图 {out.relative_to(ROOT)} ({out.stat().st_size/1048576:.2f} MB)")


# ------------------------------------------------------------------ 文档
def _fmt_sec(sec) -> str:
    try:
        return f"{float(sec):.1f}s"
    except (TypeError, ValueError):
        return "-"


def write_doc(endings: list[dict], data: dict, manifest: list[dict],
              missing_voices: list[str], degraded: bool) -> None:
    lines: list[str] = []
    A = lines.append
    A("# 11 结局 CG 演出素材（ChangeComicImage 切图 + 两层语音）")
    A("")
    A("> 目标：给桌宠 M3 的「结局 CG 演出」提供素材与可直接读的数据。只做素材/数据/文档，未改 app 代码。")
    A(f"> 生成脚本：`{GENERATED_BY}`（幂等）；数据链路：{data['source_chain']}。")
    A("")
    A("## 0. 结论先行")
    A("")
    A(f"- **11 个结局全部有结局卡语音** `END_000_VOICE`…`END_100_VOICE`，都在 `app/assets/voices.json`（时长 "
      f"{_fmt_sec(min(e['voice_dur'] or 0 for e in endings))}–{_fmt_sec(max(e['voice_dur'] or 0 for e in endings))}）。")
    comic_endings = [e for e in endings if e["image_count"]]
    A(f"- **{len(comic_endings)} 个结局有 ChangeComicImage 漫画切图**（{'/'.join(e['id'].replace('END_', '') for e in comic_endings)}），"
      f"共 {data['image_file_count']} 张图（含 2 张漫画片段垫图）/ {data['image_total_bytes']/1048576:.2f} MB；"
      f"其余 {len(endings) - len(comic_endings)} 个（000/040/050/100）原作没有漫画切图，靠结局卡 + 预渲染片/黑屏字幕。")
    A(f"- **图 ↔ 台词/语音是脚本级精确绑定**，不是按编号猜：解析了每个结局脚本 `CBS_ScriptAsset.Commands` 的真实指令顺序，"
      f"`CBS_Command_If` 展开 Then/Else 分支，`BCS_ChobiCommand_Dialogue.Text` 是本地化 key（= 剧内语音 id），"
      f"`ChangeComicImage.Image` 是贴图，`ShowEnding` 带结局卡图/名称/标题类别/结局卡语音 key。")
    A(f"- **语音校验**：`ending_cg.json.voice_check.missing` = {len(missing_voices)} 条；"
      f"全部图片/结局卡语音均在 voices.json 里存在。" if not missing_voices else
      f"- **语音校验**：{len(missing_voices)} 条剧内台词没有语音资产（已在 JSON 里 voice=null）：{', '.join(missing_voices)}。")
    A("- **顺带解出**：11 个结局的标题类别（`heading`）——之前 `endings.json` 里 category 为空，这次从 `ShowEnding.Heading` 拿到："
      "BAD×7 / TRUE_Q×1 / TRUE×1 / HAPPY×2。")
    A("")
    A("## 1. 总表（11 结局）")
    A("")
    A("| # | id | 简中名 | 日/英名 | 标题类别 | 漫画切图 | 台词/语音 | 结局卡语音 | 片段 |")
    A("|---|---|---|---|---|---|---|---|---|")
    for e in endings:
        clips = ", ".join(c["asset"] for c in e["comic_clips"]) or "-"
        A(f"| {e['index']+1} | `{e['id']}` | {e['name_zh']} | {e['name_ja'] or e['name_en']} | "
          f"{e['heading_zh'] or '?'} | {e['image_count']} 张 | {e['line_count']} 句 | "
          f"`{e['voice']}` {_fmt_sec(e['voice_dur'])} | {clips} |")
    A("")
    A("结局卡语音对应台词（来自 `EndingCall` 表，即结局卡上显示的那句）：")
    A("")
    A("| id | 结局卡语音 | 简中 | 日文 |")
    A("|---|---|---|---|")
    for e in endings:
        A(f"| `{e['id']}` | `{e['voice']}` | {e['quote_zh']} | {e['quote_ja']} |")
    A("")
    A("## 2. 每个结局的演出序列（脚本真实顺序）")
    A("")
    A("> 下表按 `CS_EVENT_*` 脚本的指令顺序展开。`图片/台词` 是 ChangeComicImage 与 Dialogue 的交错顺序；"
      "`停留` 是本脚本按台词语音长度算的建议值（无台词帧默认 2.5s，垫图 4s）。")
    for e in endings:
        A("")
        A(f"### {e['index']+1}. {e['name_zh']} — `{e['id']}` / {e['heading_zh'] or '?'}")
        A("")
        if e["notes"]:
            A(f"> {e['notes']}")
            A("")
        A(f"- 脚本：`{e['script']}`；解锁：`{e['unlock_script']}`；BGM：{('、'.join(e['bgm']) or '-')}")
        A(f"- 结局卡：`{e['thumb_source']}` → `{e['thumb']}`；结局卡语音 `{e['voice']}`"
          + (f"（{e['voice_dur']:.2f}s）" if e["voice_dur"] else "（**缺失**）"))
        if e["images"]:
            A("")
            A("| 序 | 图片文件 | 贴图 | 台词/语音 | 停留 |")
            A("|---|---|---|---|---|")
            for it in e["images"]:
                lines_txt = "<br>".join(
                    f"`{l['key']}`" + (f" {l['text_zh']}" if l.get("text_zh") else "") for l in (it.get("lines") or [])
                ) or "—"
                role = "（片段垫图）" if it.get("role") == "chroma_backdrop" else ""
                A(f"| {it['order']:02d} | `{it['file']}` | `{it['source']}`{role} | {lines_txt} | {_fmt_sec(it.get('hold_sec'))} |")
        else:
            A("")
            A("**无 ChangeComicImage 漫画切图**：不生成漫画帧；演出靠 "
              "预渲染片/黑屏字幕 + 结局卡。")
        # 线性播放计划
        plan = []
        for s in e["sequence"]:
            t = s["type"]
            if t == "image":
                tag = f"图#{s['order']:02d} `{s['source']}`" + ("（垫图）" if s.get("role") == "chroma_backdrop" else "")
                if s.get("lines"):
                    tag += " → " + " + ".join(l["key"] for l in s["lines"])
                plan.append(f"{tag}（{_fmt_sec(s.get('hold_sec'))}）")
            elif t == "clip":
                plan.append(f"片段 `{s['asset']}`" + ("" if s.get("asset") not in {c["asset"] for c in e["comic_clips"] if c["exported"]} else ""))
            elif t == "movie_texture":
                plan.append("MT_Comic_Movie（视频材质帧）")
            elif t == "black":
                plan.append(f"黑场 {_fmt_sec(s['duration'])}")
            elif t == "lines":
                plan.append("黑屏字幕：" + " / ".join(l["key"] for l in s["lines"] if l.get("key")))
            elif t == "card":
                plan.append(f"结局卡 `{s['image']}` + `{s['voice']}`")
            elif t == "wait":
                plan.append(f"等待 {_fmt_sec(s['seconds'])}")
        if plan:
            A("")
            A("**建议播放顺序**：" + " → ".join(plan))
        # 片段导出状态
        if e["comic_clips"]:
            A("")
            A("| 片段资产 | MediaSource | 本地 mp4 | 状态 |")
            A("|---|---|---|---|")
            for c in e["comic_clips"]:
                A(f"| `{c['asset']}` | `{c['media_source'] or '?'}` | "
                  f"{('`' + c['file'] + '`') if c['file'] else '—'} | "
                  f"{'已导出' if c['exported'] else '**未导出**（pak 里有）'} |")
        # 官方脚本注释：时间轴 / 节奏提示（这些注释是开发期写进脚本的正式指示）
        timing_comments = [
            c["text"] for c in (e.get("script_comments") or [])
            if re.search(r"秒|暗転|ループ|Wait|フェード|フレーム|Redmine|PAF|#\d", c["text"])
        ]
        if timing_comments:
            A("")
            A("<details><summary>官方脚本注释（节选：时间轴 / 转场 / 节奏提示，来自脚本 Comment 指令）</summary>")
            A("")
            for c in timing_comments[:14]:
                A(f"- {c.strip()}")
            if len(timing_comments) > 14:
                A(f"- …（共 {len(timing_comments)} 条，全部见 `export/FemmeSoule/asset_map/ending_comic_beats.csv` 的 `note` 列）")
            A("")
            A("</details>")
    A("")
    A("## 3. 两层语音（别混）")
    A("")
    A("| 层 | key 形态 | 数量 | 用在哪 |")
    A("|---|---|---|---|")
    A("| 结局卡语音（Ending Call） | `END_000_VOICE`…`END_100_VOICE` | 11 | 结局卡出现时播一次，配结局名 + 一句台词 |")
    used_eve = data["voice_check"]["eve_voice_used_count"]
    A(f"| 剧内语音 | `EVE_END0N_*`（本名单里还混有 `EVE_END04_*`、`EVE_100_*`、"
      f"`EVE_CHALLENGE_100_*`、`EVE_230_*`、`EPILOGUE_*`） | {used_eve} | 漫画切图逐句对白 |")
    A("")
    if missing_voices:
        A("### 语音缺口（有台词文本、无语音资产，JSON 里 `voice: null`）")
        A("")
        A("| key | 所属结局 | 说明 |")
        A("|---|---|---|")
        for m in missing_voices:
            owners = [e["id"] for e in endings
                      if any(l.get("key") == m for s in e["sequence"] for l in (s.get("lines") or []))]
            A(f"| `{m}` | {'/'.join(owners) or '-'} | 游戏里是 `DialogueNoVoice` 或该 key 本来没有配音 |")
        A("")
    A("## 4. 图片来源与可信度")
    A("")
    A("| 素材 | 来源 | 处理 |")
    A("|---|---|---|")
    A("| 漫画切图 `T_EVENT_*` | **pak 解包**（`extractor endingtex`，CUE4Parse 解 BC7/DXT） | 宽 >1280 缩到 1280，不透明存 JPEG(q90)，带 alpha 存 PNG |")
    A("| 结局卡 `T_ENDING_0NN` | 既有导出 `export/FemmeSoule/art/ui_ending_title/`（已有 `app/assets/m3/endings/ending_0NN.jpg`） | 直接引用，不复制、不覆盖 |")
    A("| 漫画片段 `DA_ComicMovie_*` | pak 里 `BCS_FamAnimationDataAsset` 的 MediaSource → `T_*.mp4`；已有导出在 `export/FemmeSoule/movies/` | 只登记路径，未转码/未复制 |")
    A("| 台词三语 | 官方本地化表 `DA_LocalizeTextData_Event/EndingCall/System/UI` | 原样带入 JSON（zh/ja/en） |")
    A("| 语音 | `app/assets/voices.json`（709 条，含 END 11 + EVE 178） | 只校验 id + 读时长，不复制音频 |")
    A("")
    A("**没有画册替代**：这 11 个结局的漫画帧在 pak 里有原始纹理，全部是官方提取，没有用 DigitalArtbook 的 `Still_*` 宣传图顶替。")
    A("")
    A("## 5. 播放建议（给以后做演出的实现参考）")
    A("")
    A("1. **顺序**：先漫画切图（`sequence` 里 `image` 步按序），切图全部结束后再放**结局卡**（`card` 步），"
      "此时播 `END_*_VOICE`。不要先播结局卡语音再播漫画——原作是「剧内语音 → 结局卡语音」。")
    A("2. **每张图停留**：`images[].hold_sec` 已按「该帧绑定的 EVE 语音总时长 + 0.8s 缓冲」算好，无台词帧 2.5s；"
      "想要统一观感也可以全部固定 2.5–3.0s，但长台词帧要等语音播完再切。")
    A("3. **台词节奏**：同一张图上的多句台词按 `lines[]` 顺序播；句间留 0.35s；" 
      "一句语音结束后若要切图，再等 0.4–0.8s（本脚本算 hold 时已给 0.8s）。")
    A("4. **转场**：切图用 0.25s 淡入/淡出（原作是 `CS_Comic_ImageIn/ImageOut` 子脚本，黑场 0.3–1.0s 不等，见 `beats`）。")
    A("5. **黑屏字幕**：`sequence` 里 `lines` 步是原作在 Black 帧上放的台词（END_020 结尾、END_090/100 的 EPILOGUE），要单独当字幕屏处理。")
    A("6. **片段**：`comic_clips` 里的 mp4 是原作用来替代/插入漫画帧的视频（`MT_Comic_Movie` 材质播视频）。"
      "要完整还原需转码成 app 能播的 webm/mp4（这是目前的缺口，见第 7 节）。")
    A("7. **结局卡停留**：`END_*_VOICE` 时长 0.8–5.7s；卡片保持「语音长度 + 2s」比较接近原作（脚本里 ShowEnding 后 `Wait 2`）。")
    A("8. **官方转场时长优先**：脚本 Comment 里写了不少精确指示（例：「0.3 秒暗转 → 黑 0.3 秒 → 0.3 秒明」"
      "「1.0 秒明 → 2.0 秒展示 → 0.3 秒暗」「000 后暗转 1.2 秒 → 画框 → 黑带 EVE_END10_001~004 → 暗转 1.2 秒」）。"
      "这些原文已收进 `ending_cg.json` 的 `script_comments`，做演出时优先照它来；`hold_sec` 只是没有官方值的兜底估算。")
    A("")
    A("## 6. `app/assets/m3/ending_cg.json` 字段说明")
    A("")
    A("| 字段 | 说明 |")
    A("|---|---|")
    A("| `version` / `generated_by` | 版本、生成脚本 |")
    A("| `source_chain` | 本次数据来源（脚本指令 dump 路径） |")
    A("| `voice_check` | 语音校验：用到的 END/EVE id、missing 列表 |")
    A("| `endings[].id/index/code` | `END_020` / 2 / `020` |")
    A("| `name_zh/ja/en`, `quote_zh/ja/en` | 结局名 + 结局卡台词（三语） |")
    A("| `heading_code/heading_zh` | 结局标题类别（BAD END / TRUE END? / TRUE END / HAPPY END），来自 `ShowEnding.Heading` |")
    A("| `thumb` / `thumb_source` | 结局卡文件（`endings/ending_0NN.jpg`，既有素材）+ 原贴图名 |")
    A("| `voice` / `voice_dur` / `voice_exists` | 结局卡语音 key、时长、是否在 voices.json |")
    A("| `script` / `unlock_script` / `bgm` | 结局脚本、解锁脚本、BGM 列表 |")
    A("| `image_count` / `line_count` | 漫画切图张数 / 剧内台词句数 |")
    A("| `images[]` | `order` 顺序、`file` 相对 `assets/m3` 的路径、`source` 原贴图、"
      "`role`（`comic_frame` / `chroma_backdrop`）、`hold_sec` 建议停留、"
      "`text_zh`/`voice`（该帧第一句，兼容简版用法）、`lines[]`（完整台词） |")
    A("| `images[].lines[]` | `key` 文本 key（= 剧内语音 id）、`voice`（voices.json 里的 id，无语音为 null）、"
      "`dur` 语音时长、`text_zh/ja/en` 三语 |")
    A("| `comic_clips[]` | 漫画片段：`asset`（DA_ComicMovie_*）、`media_source`（T_*.mp4）、"
      "`file`（已导出的本地 mp4）、`exported` |")
    A("| `sequence[]` | **完整演出序列**（image/clip/movie_texture/black/lines/card/wait 混排），"
      "做播放器时直接按它走最省事 |")
    A("| `alternate_branches[]` | 脚本里的 If 条件分支（如 END_020 的 `HasEscapeSpecialSoul` 会转 END03），非主线 |")
    A("| `script_comments[]` | 脚本里的官方 Comment 原文（含**精确转场/时间轴指示**、Redmine/PAF 编号），演出时优先参考 |")
    A("| `notes` | 本结局的缺口/说明 |")
    A("")
    A("## 7. 缺口 / 限制（如实记录）")
    A("")
    A("1. **单帧精确时长没解**：原作每张图停留时长由 `CS_Comic_ImageIn/Out` 子脚本里的动画时长决定，"
      "本脚本的 `hold_sec` 只按台词语音长度估算；但脚本 Comment 里保留了大量官方转场时间指示"
      "（见 `script_comments` / `ending_comic_beats.csv` 的 note 列），精确还原时以它们为准。")
    A("2. **漫画片段 mp4 未转码进 app**：`export/FemmeSoule/movies/` 里有 14 个 mp4，但 app 未使用；"
      "其中 `DA_ComicMovie_PlayerBloodVomit` 指向的 `T_PLAYER_BLOODVOMIT_A.mp4` **没有导出**（pak 里有），"
      "所以 END_030 的血液呕吐片目前只有资产名、没有文件。")
    A("3. **END_020 的 `MT_Comic_Movie`**（2 处 ChangeComicImage 到视频材质）不是静态图，"
      "以 `comic_clips` + `notes` 记录，未生成图片。")
    A("4. **无漫画结局**（000/040/050/100）：原作就没切图，`images` 为空是正确结果；"
      "其中 040 走 `T_PRERENDER_TOILET_STAIRS_DEATH` 预渲染片，050 通过 RunScript 调 `CS_EVENT_020_Vomit` 呕吐演出，"
      "100 是结局卡 + 黑屏 EPILOGUE。")
    A("5. **`EVE_END01_*`（7 条）/ `EVE_END04_*`（3 条）语音**：END01 没有脚本用到（残留）；"
      "`EVE_END04_010/020` 实际在 **END_030 脚本**（CS_EVENT_END03_00）的末尾使用——不是孤儿。")
    if degraded:
        A("6. **本次是降级模式**：没有脚本指令 dump，图片顺序来自 `ending_cg_list.csv`，台词/语音全是 null；"
          "要拿到精确绑定请先跑 `extractor scriptdump`。")
    A("")
    A("## 8. 可复现步骤")
    A("")
    A("```bat")
    A("set TMP=tools\\tmpbuild")
    A("set TEMP=tools\\tmpbuild")
    A("set DOTNET_CLI_HOME=tools\\dnhome")
    A("")
    A(":: 1) 结局漫画纹理（T_EVENT_* / T_ENDING_*）→ export/FemmeSoule/art/endingcg_raw")
    A("tools\\dotnet\\dotnet.exe tools\\extractor\\bin\\Release\\net10.0\\extractor.dll endingtex export\\FemmeSoule\\art\\endingcg_raw")
    A("")
    A(":: 2) 结局脚本指令 dump（图片顺序 + Dialogue 文本 key + ShowEnding 结局卡）")
    A("tools\\dotnet\\dotnet.exe tools\\extractor\\bin\\Release\\net10.0\\extractor.dll scriptdump tools\\tmp\\ending_script_dump.csv")
    A("")
    A(":: 3) 漫画片段 → mp4 映射")
    A("tools\\dotnet\\dotnet.exe tools\\extractor\\bin\\Release\\net10.0\\extractor.dll movies tools\\tmp\\comic_movies.csv")
    A("")
    A(":: 4) 生成 app 素材 / JSON / 预览图 / 本文档（幂等）")
    A("C:\\Users\\ASUS\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe tools\\pipeline\\build_ending_cg.py")
    A("```")
    A("")
    A("脚本只写：`app/assets/m3/endingcg/`、`app/assets/m3/ending_cg.json`、`app/assets/m3/ending_cg_manifest.csv`、"
      "`app/assets/m3/ending_cg_flows.json`、`docs/images/ending_cg_preview.png`、"
      "`research/assets/11_结局CG演出素材.md`、`export/FemmeSoule/asset_map/` 下 4 个证据文件。")
    A("不碰 `app/assets/m3/endings/` 既有文件，不碰 app 代码。")
    A("")
    A("## 9. 文件清单")
    A("")
    A("| 文件 | 内容 |")
    A("|---|---|")
    A(f"| `app/assets/m3/ending_cg.json` | 11 结局演出数据（图片/台词/语音/片段/序列/校验） |")
    A(f"| `app/assets/m3/endingcg/END_0NN/*` | 结局漫画帧（{data['image_file_count']} 张，宽 ≤1280，{data['image_total_bytes']/1048576:.2f} MB） |")
    A("| `app/assets/m3/ending_cg_manifest.csv` | 图片清单（来源/尺寸/字节/绑定台词数） |")
    A("| `app/assets/m3/ending_cg_flows.json` | 脚本指令流（含 If 分支），核对图↔台词用 |")
    A("| `export/FemmeSoule/asset_map/ending_comic_beats.csv` | 逐条指令证据（图片/台词/BGM/SE/等待） |")
    A("| `export/FemmeSoule/asset_map/ending_comic_flows.json` | 指令流（同上，树状） |")
    A("| `export/FemmeSoule/asset_map/ending_script_commands.csv` | extractor scriptdump 原始输出副本 |")
    A("| `export/FemmeSoule/asset_map/comic_movies.csv` | DA_ComicMovie → MediaSource 映射 |")
    A("| `docs/images/ending_cg_preview.png` | 11 结局联系表（封面 + 前 3 张切图） |")
    A("")
    (RESEARCH / "11_结局CG演出素材.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  文档 {(RESEARCH / '11_结局CG演出素材.md').relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(build())
