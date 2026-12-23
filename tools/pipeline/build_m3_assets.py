# -*- coding: utf-8 -*-
"""
M3「酒桌对决」素材/数据盘点与导出
==================================

从已有的导出资源 + 数字画册 + 游戏数据资产 dump，生成桌宠 M3 可直接读取的素材与 JSON：

  app/assets/m3/
    cards/         12 种酒诡卡卡面（4 等级玫瑰色变体）+ 卡背 + 空卡框 + 钥匙卡
    coin/          硬币正反面 / UI 硬币 / 手持硬币图标 / 抛硬币动画帧
    achievements/  35 个成就图标 A01..A35.png
    endings/       11 个结局标题图 ending_000..100.jpg
    cg/            24 张 CG 画廊图（≤1280 宽）
    ui/            对决 UI 件（按钮/标题框/手牌底/数字/酒杯/酒瓶/钥匙/特效/胜负）
    fam_rules/     19 条梵诡（FamRule）图标
    cards.json  coin.json  achievements.json  endings.json  cg.json  ui.json
    fam_rules.json  drink_decks.json  m3_manifest.csv

输入（全部为本机既有导出，不联网、不写游戏目录）：
  export/FemmeSoule/art/**                官方纹理（含 _textures_manifest.csv）
  export/FemmeSoule/localize/*.json       官方本地化（Trick/Trophy/EndingCall/FamRule/Help）
  export/FemmeSoule/sprites/Texture/**    官方 Sprite 帧（胜负/梵诡特效）
  export/FemmeSoule/gamedata/DA_*.json    由 tools/extractor text 子命令 dump 的数据资产
  <游戏目录>/DigitalArtbook/Illust/**      数字画册（成就/道具/材料/其他）
  <游戏目录>/DigitalArtbook/GIF/**         数字画册 GIF（仅盘点，不复制）

幂等：每次运行会重建 app/assets/m3 下由本脚本管理的目录与 JSON。
注意：本脚本只写 app/assets/m3，不碰 app/assets/ui 与任何 app/*.js。
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

# ---------------------------------------------------------------- 路径/常量
ROOT = Path(__file__).resolve().parents[2]
EXPORT = ROOT / "export" / "FemmeSoule"
ART = EXPORT / "art"
LOC = EXPORT / "localize"
SPR = EXPORT / "sprites" / "Texture"
GAMEDATA = EXPORT / "gamedata"
OUT = ROOT / "app" / "assets" / "m3"

GAME_DIR = Path(os.environ.get("PUKEY_GAME_DIR", r"D:\cs\steamapps\common\PUKEY_GODDESS_SHOT_TRICK"))
ARTBOOK = GAME_DIR / "DigitalArtbook"
ILL = ARTBOOK / "Illust"

MAX_CARD_W = 320          # 卡面导出宽度
MAX_ENDING_W = 1280       # 结局标题图最大宽度
MAX_CG_W = 1280           # CG 最大宽度
JPG_Q_CARD = 92
JPG_Q_ENDING = 92
JPG_Q_CG = 90

VERSION = 1
GENERATED_BY = "tools/pipeline/build_m3_assets.py"

WARNINGS: list[str] = []
SUMMARY: dict[str, dict] = {}


def warn(msg: str) -> None:
    WARNINGS.append(msg)
    print("  [warn] " + msg)


def need(path: Path) -> Path:
    if not path.exists():
        raise SystemExit(f"[fatal] 缺少输入：{path}")
    return path


# ---------------------------------------------------------------- 图像工具
def load_rgba(path: Path) -> Image.Image:
    im = Image.open(need(path))
    return im.convert("RGBA")


def trim_alpha(im: Image.Image, thr: int = 8) -> Image.Image:
    """按 alpha 去掉透明边（带保护，避免误裁）。"""
    a = im.getchannel("A")
    bbox = a.point(lambda v: 255 if v > thr else 0).getbbox()
    if not bbox:
        return im
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if w < 8 or h < 8:
        return im
    return im.crop(bbox)


def resize_max_w(im: Image.Image, max_w: int) -> Image.Image:
    if im.width <= max_w:
        return im
    h = max(1, round(im.height * max_w / im.width))
    return im.resize((max_w, h), Image.LANCZOS)


def resize_max_h(im: Image.Image, max_h: int) -> Image.Image:
    if im.height <= max_h:
        return im
    w = max(1, round(im.width * max_h / im.height))
    return im.resize((w, max_h), Image.LANCZOS)


def resize_fit(im: Image.Image, max_w: int, max_h: int) -> Image.Image:
    im2 = resize_max_w(im, max_w)
    if im2.height > max_h:
        im2 = resize_max_h(im2, max_h)
    return im2


def save_png(im: Image.Image, path: Path) -> tuple[int, int, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = "RGBA" if im.mode in ("RGBA", "LA") else "RGB"
    im.convert(mode).save(path, "PNG", optimize=True)
    return im.width, im.height, path.stat().st_size


def save_jpg(im: Image.Image, path: Path, quality: int) -> tuple[int, int, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(path, "JPEG", quality=quality, optimize=True)
    return im.width, im.height, path.stat().st_size


def trim_dark_bars(im: Image.Image, thr: int = 18, edge_frac: float = 0.015):
    """
    裁掉画册截图式的纯黑边（左右/上下）——很多 Still_*.png 是 1920x1080 黑底居中放插画。
    只在「裁完仍然够大」时生效，返回 (图, 是否裁过)。
    """
    import numpy as np

    rgb = np.asarray(im.convert("RGB"), dtype=np.uint8)
    bright = rgb.max(axis=2) > thr
    h, w = bright.shape
    x0, x1, y0, y1 = 0, w, 0, h
    while x0 < w // 2 and bright[:, x0].mean() < edge_frac:
        x0 += 1
    while x1 > w // 2 and bright[:, x1 - 1].mean() < edge_frac:
        x1 -= 1
    while y0 < h // 2 and bright[y0, :].mean() < edge_frac:
        y0 += 1
    while y1 > h // 2 and bright[y1 - 1, :].mean() < edge_frac:
        y1 -= 1
    if x1 - x0 < 16 or y1 - y0 < 16:
        return im, False
    if (x1 - x0) < 120 or (y1 - y0) < 120:       # 太小的内容块不裁（会变成马赛克小块）
        return im, False
    if (x1 - x0) * (y1 - y0) < 0.06 * w * h:     # 裁过头就放弃
        return im, False
    if (x0, y0, x1, y1) == (0, 0, w, h):
        return im, False
    return im.crop((x0, y0, x1, y1)), True


# ---------------------------------------------------------------- 本地化
LANGS = ("zh-hans", "ja", "en", "zh-hant")


def load_localize(name: str) -> dict[str, dict[str, str]]:
    p = LOC / f"{name}.json"
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    props = data["exports"][0]["props"]
    langs = props["Languages"]
    idx = {l: i for i, l in enumerate(langs)}
    out: dict[str, dict[str, str]] = {}
    for item in props["LocalizeTexts"]:
        texts = item.get("Texts") or []
        out[item["Key"]] = {
            l: (texts[idx[l]] if idx[l] < len(texts) else "") for l in LANGS if l in idx
        }
    return out


def L(table: dict[str, dict[str, str]], key: str, lang: str) -> str:
    return (table.get(key) or {}).get(lang, "")


# ---------------------------------------------------------------- 数据资产
def load_asset(name: str) -> dict:
    p = GAMEDATA / f"{name}.json"
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    exp = data["exports"]
    props = exp[0].get("props", {}) if exp else {}
    effects = []
    for e in exp[1:]:
        ename = re.sub(r"_C_\d+$", "", e.get("name", ""))
        ename = re.sub(r"_C$", "", ename)
        effects.append({"class": ename, "params": e.get("props", {})})
    return {"props": props, "effects": effects}


def tex_stem(path_field: str) -> str:
    """从 /Game/.../T_CARD_x.T_CARD_x 里取短名。"""
    if not path_field:
        return ""
    return path_field.split("/")[-1].split(".")[0]


# ---------------------------------------------------------------- 卡牌定义
# (序号, slug, 本地化前缀, 纹理前缀, DA 资产名/列表, 类型)
CARD_DEFS = [
    (1, "check",        "SYS_00TRK_01",  "T_CARD_I_00_Check_010",          ["DA_SkillItemV2_0001"], "player"),
    (2, "twohand",      "SYS_00TRK_02",  "T_CARD_I_00_Twohand_020",        ["DA_SkillItemV2_0002"], "player"),
    (3, "cooldown",     "SYS_00TRK_03",  "T_CARD_I_01_Cooldown_030",       ["DA_SkillItemV2_0003"], "player"),
    (4, "demonblessing","SYS_00TRK_04",  "T_CARD_I_01_Demonblessing_090",  ["DA_SkillItemV2_0004"], "player"),
    (5, "madnessbell",  "SYS_00TRK_05",  "T_CARD_I_01_Madnessbell_060",    ["DA_SkillItemV2_0005"], "player"),
    (6, "breakthrough", "SYS_00TRK_06",  "T_CARD_I_01_Breakthrough_080",   ["DA_SkillItemV2_0006"], "player"),
    (7, "doping",       "SYS_00TRK_07",  "T_CARD_I_01_Doping_110",         ["DA_SkillItemV2_0007"], "player"),
    (8, "heavenhell",   "SYS_00TRK_08",  "T_CARD_I_01_Heavenhell_050",     ["DA_SkillItemV2_0008"], "player"),
    (9, "pukeykiss",    "SYS_00TRK_09",  "T_CARD_I_01_Pukeykiss_070",      ["DA_SkillItemV2_0009"], "player"),
    (10, "resetshot",   "SYS_00TRK_10",  "T_CARD_I_01_Resetshot_100",      ["DA_SkillItemV2_0010"], "player"),
    (11, "demonliver",  "SYS_00TRK_101", "T_CARD_I_02_Demonliver_500",
     ["DA_SkillItemV2_0101", "DA_SkillItemV2_0102", "DA_SkillItemV2_0103", "DA_SkillItemV2_0104"], "status"),
    (12, "baddrunk",    "SYS_00TRK_201", "T_CARD_I_02_Baddrunk_510",
     ["DA_SkillItemV2_0201", "DA_SkillItemV2_0202", "DA_SkillItemV2_0203", "DA_SkillItemV2_0204"], "status"),
]

# ---------------------------------------------------------------- 结局
ENDING_DEFS = [(f"{i * 10:03d}") for i in range(11)]

# ---------------------------------------------------------------- 成就
TROPHY_ICON_NOTE = (
    "TROPHY_01..35 与 Illust/Achievement/Achievement_01..35.png 按编号 1:1 对应；"
    "已用图标画面逐条核对（09 DARLING DIED、28「99」、29/30 钥匙、32 兔子、33 冰、35 硬币 等特征点全部吻合）。"
)

# ---------------------------------------------------------------- CG 定义
# (id, 源文件相对 Illust / art 的路径, 中文标题, 中文简述, 分类)
CG_DEFS = [
    ("Still_CounterFam", "Illust/Other/Still_CounterFam.png", "吧台后的梵·醺儿", "梵在吧台后登场，身后是酒架与霓虹灯牌。", "scene"),
    ("Still_CheersCloseup", "Illust/Other/Still_CheersCloseup.png", "干杯特写", "两只酒杯相碰，杯中酒发着粉光。", "scene"),
    ("Still_FinalToast", "Illust/Other/Still_FinalToast.png", "最后的干杯", "霓虹吧台前举杯的梵，气氛最盛的一帧。", "scene"),
    ("Still_ReachingHands", "Illust/Other/Still_ReachingHands.png", "向你伸手", "梵向镜头伸出手，瞳孔与掌心都在发光。", "scene"),
    ("Still_Chains", "Illust/Other/Still_Chains.png", "锁链", "被铁链缠绕的梵，背景是酒吧灯影。", "scene"),
    ("Still_Crucifixion_Blackout", "Illust/Other/Still_Crucifixion_Blackout.png", "十字架·黑", "十字架上的梵，几乎只剩剪影。", "scene"),
    ("Still_Crucifixion_Compare_B", "Illust/Other/Still_Crucifixion_Compare_B.png", "十字架·彩", "十字架构图全身像，用于与黑版对照。", "scene"),
    ("Still_Door_Scene01", "Illust/Other/Still_Door_Scene01.png", "门后 01", "从门缝里窥视的梵，只露出半张脸。", "scene"),
    ("Still_Door_Scene02", "Illust/Other/Still_Door_Scene02.png", "门后 02", "门后场景的另一个角度。", "scene"),
    ("Still_Encounter_Expression", "Illust/Other/Still_Encounter_Expression.png", "相遇·表情", "初遇时梵的表情特写。", "scene"),
    ("Still_Encounter_FamSide", "Illust/Other/Still_Encounter_FamSide.png", "相遇·梵侧", "窄幅构图，梵这一侧的视线。", "scene"),
    ("Still_Encounter_GlassSide", "Illust/Other/Still_Encounter_GlassSide.png", "相遇·酒杯侧", "窄幅构图，酒杯与梵隔着吧台。", "scene"),
    ("Still_FamProfile", "Illust/Other/Still_FamProfile.png", "侧脸", "梵的侧面轮廓。", "scene"),
    ("Still_GlassFam", "Illust/Other/Still_GlassFam.png", "持杯的梵", "梵捧着酒杯的胸像构图。", "scene"),
    ("Still_HandTouch", "Illust/Other/Still_HandTouch.png", "指尖相触", "两只手隔着画面相触。", "scene"),
    ("Still_HandsTogether", "Illust/Other/Still_HandsTogether.png", "双手交叠", "牵手特写。", "scene"),
    ("Still_PropScene", "Illust/Other/Still_PropScene.png", "道具静物", "吧台上的道具静物（宝箱/酒具）。", "scene"),
    ("Still_Soul", "Illust/Other/Still_Soul.png", "灵魂", "梵掌中捧着一团灵魂的蓝色火焰。", "scene"),
    ("FemmeSoule_Stand01", "Illust/Other/FemmeSoule_Stand01.png", "梵·醺儿 立绘 01", "透明背景全身立绘（1080x2097，可当角色 CG 用）。", "character"),
    ("FemmeSoule_Stand02", "Illust/Other/FemmeSoule_Stand02.png", "梵·醺儿 立绘 02", "透明背景全身立绘，姿态与 01 略有不同。", "character"),
    ("T_SPECIALART_000", "", "特写·绯红", "对局内全屏特写插画，绯红配色。", "special"),
    ("T_SPECIALART_010", "", "特写·青蓝", "对局内全屏特写插画，青蓝配色。", "special"),
    ("T_SPECIALART_020", "", "特写·？", "对局内全屏特写插画第三版。", "special"),
    ("FemmeSoule_Design_Full01", "Illust/Material/FemmeSoule_Design_Full01.png", "角色设定画集 01", "官方设定资料：表情差分与服装细节。", "design"),
]

# ---------------------------------------------------------------- UI 件定义
# (输出名, 源路径, 缩放方式, 尺寸参数)
UI_IMAGES = [
    # 按钮
    ("btn_primary_normal.png", ART / "ui_gui_atlas/Bacchus_GUI_05_AcceptBUTTON_Base_Button_Normal.png", "h", 72, "主按钮·常态"),
    ("btn_primary_hover.png", ART / "ui_gui_atlas/Bacchus_GUI_05_AcceptBUTTON_Base_Button_Hovered.png", "h", 72, "主按钮·悬停"),
    ("btn_primary_press.png", ART / "ui_gui_atlas/Bacchus_GUI_05_AcceptBUTTON_Base_Button_Pressed.png", "h", 72, "主按钮·按下"),
    ("btn_base_normal.png", ART / "ui_common/Base_Button_Normal_.png", "h", 64, "次按钮·常态"),
    ("btn_base_hover.png", ART / "ui_common/Base_Button_Hovered_.png", "h", 64, "次按钮·悬停"),
    ("btn_base_press.png", ART / "ui_common/Base_Button_Pressed_.png", "h", 64, "次按钮·按下"),
    ("btn_small_normal.png", ART / "ui_common/title03_Button_Normal_.png", "h", 56, "小按钮·常态"),
    ("btn_small_hover.png", ART / "ui_common/title03_Button_Hovered_.png", "h", 56, "小按钮·悬停"),
    ("btn_small_press.png", ART / "ui_common/title03_Button_Pressed_.png", "h", 56, "小按钮·按下"),
    # 框 / 标题
    ("heading_frame.png", ART / "ui_common/FRAME_HEADING_NORMAL.png", "w", 900, "标题框（衬线版见 serif）"),
    ("heading_frame_serif.png", ART / "ui_common/FRAME_HEADING_SERIF.png", "w", 900, "标题框（serif）"),
    ("skill_frame.png", ART / "ui_main/T_MainGame_RunSkillFrame.png", "w", 480, "技能/卡牌登场外框"),
    ("before_start_obi.png", ART / "ui_main/T_MainGame_BeforeStart_V2_Obi.png", "w", 600, "开局提示条底"),
    ("help_icon.png", ART / "ui_common/HELP_ICON.png", "h", 72, "帮助图标"),
    # 手牌底 / 卡槽
    ("hand_panel_1w.png", ART / "ui_gui_atlas/Bacchus_GUI_06_HandUI_OK-Cancel-01_normal_Hand_normal_obi_1W_Dup_0.png", "w", 640, "手牌区底·1 张宽"),
    ("hand_panel_2w.png", ART / "ui_gui_atlas/Bacchus_GUI_06_HandUI_OK-Cancel-01_normal_Hand_normal_obi_2W_Dup_0.png", "w", 640, "手牌区底·2 张宽"),
    ("hand_panel_3w.png", ART / "ui_gui_atlas/Bacchus_GUI_06_HandUI_OK-Cancel-01_normal_Hand_normal_obi_3W_Dup_0.png", "w", 640, "手牌区底·3 张宽"),
    ("hand_panel_focus_1w.png", ART / "ui_gui_atlas/Bacchus_GUI_06_HandUI_OK-Cancel-02_Focus_Hand_focus_obi_1W_Dup_0.png", "w", 640, "手牌区底·1 张宽·高亮"),
    ("hand_panel_focus_2w.png", ART / "ui_gui_atlas/Bacchus_GUI_06_HandUI_OK-Cancel-02_Focus_Hand_focus_obi_2W_Dup_0.png", "w", 640, "手牌区底·2 张宽·高亮"),
    ("coin_obi.png", ART / "ui_gui_atlas/Bacchus_GUI_08_Money_Money_obi.png", "w", 480, "硬币计数条底"),
    # 分隔 / 装饰
    ("divider_vertical.png", ART / "ui_gui_atlas/Bacchus_GUI_09_BOARDlayout_02_shikiri.png", "h", 300, "竖分隔线"),
    ("divider_wave.png", ART / "ui_gui_atlas/Bacchus_GUI_09_BOARDlayout_02_line_Dup_0.png", "w", 240, "波浪细线"),
    ("rule_icon_board.png", ART / "ui_gui_atlas/Bacchus_GUI_09_BOARDlayout_02_rule01.png", "w", 200, "规则板「禁止」图标"),
    ("item_string.png", ART / "ui_gui_atlas/Bacchus_GUI_11_Item_layout_ひも__1__psd.png", "h", 400, "吊牌挂绳装饰"),
    ("status_fill.png", ART / "ui_main/T_StatusCheckButton_Fill.png", "h", 24, "状态条填充"),
    ("trick_check.png", ART / "ui_main/T_CardCheck.png", "h", 64, "查验对勾（粉）"),
    # 酒杯（静态基准；逐帧见 ui/glasses）
    ("glass_base.png", ART / "bar_props_art/T_GLASS_A_TYPEA_LOOP_0001.png", "h", 200, "酒杯·静置"),
    ("glass_typeb.png", ART / "bar_props_art/T_GLASS_A_TYPEB_0010.png", "h", 200, "酒杯·TYPEB 变体"),
    # 钥匙 / 道具
    ("key_silver.png", ART / "bar_props_art/T_KEY_I_00_SilverKey.png", "h", 160, "白银之钥"),
    ("key_gold.png", ART / "bar_props_art/T_KEY_I_01_GoldKey.png", "h", 160, "黄金之钥"),
    ("key_goddess.png", ART / "bar_props_art/T_KEY_I_02_GoddessKey.png", "h", 160, "女神碎片之钥"),
    ("card_key_silver.png", ART / "bar_props_art/Skillcard_SilverKey_KARI.png", "w", 240, "白银之钥·卡面"),
    ("card_key_gold.png", ART / "bar_props_art/Skillcard_GoldKey_KARI.png", "w", 240, "黄金之钥·卡面"),
    ("item_stuffed_bunny.png", ART / "bar_props_art/GUI_Item_340pxSQ_StuffedAnimal.png", "h", 160, "兔子玩偶道具"),
    ("item_key_skull.png", ART / "bar_props_art/GUI_Item_KEY_FAMROOM_KARI.png", "h", 160, "梵房间骷髅钥匙道具"),
    ("bottle_aura.png", ART / "bar_props_art/T_BOTTLE_Aura.png", "h", 180, "酒瓶光环"),
    # 醉意后处理
    ("drunk_mask.png", ART / "drunk_ui/T_DrunkPostProcessMask.png", "w", 1280, "醉意屏幕后处理遮罩（灰度）"),
]

# 酒杯逐帧（保留 1200x1200 画布缩放，保证播放对齐）
GLASS_GROUPS = {
    "loop": ART / "bar_props_art",          # T_GLASS_A_TYPEA_LOOP_xxxx
    "select": ART / "bar_props_art",        # T_GLASS_A_TYPEA_SELECT_xxxx
    "start": ART / "bar_props_art",         # T_GLASS_A_TYPEA_START_xxxx
    "typeb": ART / "bar_props_art",         # T_GLASS_A_TYPEB_xxxx
}

# 12 瓶酒（从 T_BOTTLE_I_* 取，名字对齐 drinks.json 的英文名）
BOTTLE_MAP = [
    ("hellmouth", "T_BOTTLE_I_00_Hellmouth_010.png"),
    ("hellquila", "T_BOTTLE_I_00_Hellquila_020.png"),
    ("water", "T_BOTTLE_I_01_Water_030.png"),
    ("hellspiritus", "T_BOTTLE_I_01_Hellspiritus_040.png"),
    ("lucifabsinthe", "T_BOTTLE_I_01_Lucifabsinthe_050.png"),
    ("belphemead", "T_BOTTLE_I_01_Belphemead_060.png"),
    ("asmoretto", "T_BOTTLE_I_01_Asmoretto_070.png"),
    ("satavodka", "T_BOTTLE_I_01_Satavodka_080.png"),
    ("mamontreau", "T_BOTTLE_I_01_Mamontreau_090.png"),
    ("leviavit", "T_BOTTLE_I_01_Leviavit_100.png"),
    ("beelzebourbon", "T_BOTTLE_I_01_Beelzebourbon_110.png"),
    ("astaquila", "T_BOTTLE_I_01_Astarquila_120.png"),
]

# 硬币翻转帧
COIN_FLIP_FRAMES = [
    "T_COINFLIP_A_0001.png", "T_COINFLIP_A_0003.png", "T_COINFLIP_A_0004.png",
    "T_COINFLIP_A_0006.png", "T_COINFLIP_A_0007.png", "T_COINFLIP_A_0009.png",
    "T_COINFLIP_A_0010.png", "T_COINFLIP_A_0012.png", "T_COINFLIP_A_0013.png",
    "T_COINFLIP_A_0015.png", "T_COINFLIP_A_0016.png", "T_COINFLIP_A_0018.png",
]

# 胜负/梵诡特效用 Sprite（取末帧）
SPRITE_PICKS = [
    ("fam_win.png", SPR / "T_FAM_WIN_A_TYPEA_FRONT/T_FAM_WIN_A_TYPEA_FRONT_0020.png", "w", 600, "梵·胜利（chibi 脸部特写）"),
    ("fam_result_a.png", SPR / "T_FAM_RESULT_A_TYPEA_01/FRONT/T_FAM_RESULT_A_TYPEA_01_FRONT_0001.png", "w", 400, "梵·结果 A（跌坐）"),
    ("fam_result_b.png", SPR / "T_FAM_RESULT_A_TYPEB_01/FRONT/T_FAM_RESULT_A_TYPEB_01_FRONT_0001.png", "w", 400, "梵·结果 B"),
    ("fam_result_c.png", SPR / "T_FAM_RESULT_A_TYPEC_01/FRONT/T_FAM_RESULT_A_TYPEC_01_FRONT_0001.png", "w", 400, "梵·结果 C"),
]

RULE_ICON_FILES = {
    n: ART / f"bar_props_art/RuleIcon_{n:02d}.png" for n in (1, 2, 3, 5, 6, 8, 9, 10)
}

# ---------------------------------------------------------------- 构建各块
MANIFEST: list[dict] = []


def record(group, name, out_path: Path, src: str, w, h, note=""):
    MANIFEST.append({
        "group": group, "name": name,
        "file": str(out_path.relative_to(OUT)).replace("\\", "/"),
        "w": w, "h": h, "bytes": out_path.stat().st_size,
        "source": src, "note": note,
    })


def json_write(name: str, obj) -> Path:
    p = OUT / name
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return p


# ---------- 1. 卡牌 ----------
def build_cards(trick: dict) -> dict:
    d = OUT / "cards"
    d.mkdir(parents=True, exist_ok=True)
    cards = []
    level_keys_player = {r: f"SYS_00TRK_00_{r:02d}" for r in (1, 2, 3, 4)}

    for idx, slug, loc_prefix, tex_prefix, da_names, kind in CARD_DEFS:
        # 卡面：4 个等级（等级差异 = 边框玫瑰花色，Lv1 暗紫 → Lv4 亮红）
        ranks = []
        for r in (1, 2, 3, 4):
            src = need(ART / "bar_props_art" / f"{tex_prefix}_LEVEL{r}.png")
            im = load_rgba(src)
            im = resize_max_w(im, MAX_CARD_W)
            fname = f"card_{idx:02d}_front.jpg" if r == 1 else f"card_{idx:02d}_rank{r}.jpg"
            w, h, _ = save_jpg(im, d / fname, JPG_Q_CARD)
            record("cards", f"card_{idx:02d}_rank{r}", d / fname, f"art/bar_props_art/{src.name}",
                   w, h, f"{slug} 等级{r}")
            if kind == "player":
                name_key = f"{loc_prefix}_00"
                desc_key = f"{loc_prefix}_{r:02d}"
                label_key = level_keys_player[r]
            else:
                name_key = f"{loc_prefix}_00_{r:02d}"
                desc_key = f"{loc_prefix}_{r:02d}"
                label_key = f"{loc_prefix}_00_{r:02d}"
            ranks.append({
                "rank": r,
                "label_zh": L(trick, label_key, "zh-hans"),
                "label_ja": L(trick, label_key, "ja"),
                "label_en": L(trick, label_key, "en"),
                "image": f"cards/{fname}",
                "desc_zh": L(trick, desc_key, "zh-hans"),
                "desc_ja": L(trick, desc_key, "ja"),
                "desc_en": L(trick, desc_key, "en"),
            })

        # 游戏数据
        assets = [load_asset(n) for n in da_names]
        base = assets[0]["props"]
        effects = []
        for n, a in zip(da_names, assets):
            for ef in a["effects"]:
                effects.append({"data_asset": n, "effect": ef["class"]})
        effect_classes = sorted({e["effect"] for e in effects})
        icon_tex = tex_stem(base.get("Icon", ""))
        cost = base.get("RequiredAlcohol")
        rank_req = base.get("RankRequiredAlcohol")
        if rank_req is None and len(assets) > 1:
            rank_req = None
        card = {
            "id": f"{idx:03d}",
            "slug": slug,
            "skill_item_id": base.get("SkillItemID"),
            "kind": kind,
            "kind_zh": "玩家酒诡卡" if kind == "player" else "状态卡（不可主动使用，2 回合后消失）",
            "loc_key": loc_prefix,
            "data_assets": da_names,
            "name_zh": L(trick, f"{loc_prefix}_00", "zh-hans") if kind == "player"
                       else L(trick, f"{loc_prefix}_00_01", "zh-hans").split(" Lv.")[0],
            "name_ja": L(trick, f"{loc_prefix}_00", "ja") if kind == "player"
                       else L(trick, f"{loc_prefix}_00_01", "ja").split(" Lv.")[0],
            "name_en": L(trick, f"{loc_prefix}_00", "en") if kind == "player"
                       else L(trick, f"{loc_prefix}_00_01", "en").split(" Lv.")[0],
            "required_alcohol": cost,
            "rank_required_alcohol": rank_req,
            "rank_required_alcohol_mode": base.get("RankRequiredAlcoholMode"),
            "random_draw_rate": base.get("RandomDrawRate"),
            "hand_count_draw_decay": base.get("HandCountDrawDecay"),
            "is_special": bool(base.get("bIsSpecial", False)),
            "can_select": bool(base.get("bCanSelect", True)),
            "auto_remove_turns": base.get("AutoRemoveRemainTurn"),
            "icon_texture": icon_tex,
            "description_image_texture": tex_stem(base.get("DescriptionImage", "")),
            "effect_classes": effect_classes,
            "front": f"cards/card_{idx:02d}_front.jpg",
            "ranks": ranks,
        }
        # 状态卡的 required_alcohol / rank_required_alcohol 在 4 个 DA 上各一份，取首个
        if cost is None:
            card["required_alcohol"] = None
        cards.append(card)

    # 卡背 / 空卡框
    back_src = ART / "bar_props_art/Skillcard_Cardback.png"
    im = resize_max_w(load_rgba(back_src), MAX_CARD_W)
    w, h, _ = save_png(im, d / "card_back.png")
    record("cards", "card_back", d / "card_back.png", "art/bar_props_art/Skillcard_Cardback.png", w, h, "卡背")

    frame_src = ART / "bar_props_art/T_CARD_I_99_Background.png"
    im = resize_max_w(load_rgba(frame_src), MAX_CARD_W)
    w, h, _ = save_png(im, d / "card_frame.png")
    record("cards", "card_frame", d / "card_frame.png", "art/bar_props_art/T_CARD_I_99_Background.png",
           w, h, "空卡框/卡槽底（可叠本地化卡名）")

    # 等级对照图（说明 Lv1→Lv4 只有玫瑰色变化）
    sample = load_rgba(need(ART / "bar_props_art/T_CARD_I_00_Check_010_LEVEL1.png"))
    sample = resize_max_w(sample, 180)
    save_png(sample, d / "_rank_style_lv1.png")
    sample = resize_max_w(load_rgba(need(ART / "bar_props_art/T_CARD_I_00_Check_010_LEVEL4.png")), 180)
    save_png(sample, d / "_rank_style_lv4.png")

    data = {
        "generated_by": GENERATED_BY,
        "version": VERSION,
        "count": len(cards),
        "player_count": sum(1 for c in cards if c["kind"] == "player"),
        "status_count": sum(1 for c in cards if c["kind"] == "status"),
        "rank_note": "同一张卡有 4 个「等级/位阶」(rank) 卡面；卡面差异只在顶部边框的玫瑰颜色（Lv1 暗紫 → Lv.MAX 亮红），"
                     "等级由「牌面醉酒度要求」决定（见 rank_required_alcohol）。",
        "requirement_note": "required_alcohol / rank_required_alcohol 来自数据资产：必须达到对应醉酒度才能使用该卡"
                            "（游戏内帮助 HELP_020：必须满足牌面标明的醉酒度要求才能使用卡牌）。",
        "effect_note": "effect_classes 是官方 BP_SkillEffect 类名，方便程序按效果分类；"
                       "各等级的精确数值已包含在官方中文/日文/英文文案 desc 里。",
        "gap_note": "官方卡牌纹理编号里缺 040（010/020/…/110 中的 040 无纹理、无数据资产），判断为被删/未使用的旧卡位。",
        "background": {
            "card_back": "cards/card_back.png",
            "card_frame_empty": "cards/card_frame.png",
            "key_card_gold": "ui/card_key_gold.png",
            "key_card_silver": "ui/card_key_silver.png",
        },
        "cards": cards,
    }
    json_write("cards.json", data)
    SUMMARY["cards"] = {"count": len(cards)}
    return data


# ---------- 2. 硬币 ----------
def build_coin() -> dict:
    d = OUT / "coin"
    d.mkdir(parents=True, exist_ok=True)
    items = []

    def add(name, src: Path, out_name, trim=True, max_h=512, note=""):
        im = load_rgba(src)
        if trim:
            im = trim_alpha(im)
        im = resize_max_h(im, max_h)
        w, h, _ = save_png(im, d / out_name)
        record("coin", name, d / out_name, f"art/bar_props_art/{src.name}", w, h, note)
        items.append({"name": name, "file": f"coin/{out_name}", "w": w, "h": h,
                      "source": src.name, "note": note})
        return w, h

    add("coin_front", ART / "bar_props_art/T_COINFLIP_I_TYPEA.png", "coin_front.png", True, 512,
        "骷髅面（抛硬币动画里展示的一面，约定为表/front）")
    add("coin_back", ART / "bar_props_art/T_COINFLIP_I_TYPEB.png", "coin_back.png", True, 512,
        "红恶魔面（约定为里/back）")
    add("coin_ui", ART / "ui_gui_atlas/Bacchus_GUI_10_CoinFlip_coin_back.png", "coin_ui.png", True, 512,
        "UI 硬币（大图，红恶魔面+黑环）")
    add("coin_icon", ART / "ui_gui_atlas/Bacchus_GUI_06_HandUI_OK-Cancel-01_normal_Hand_money_coin.png",
        "coin_icon.png", False, 104, "手持/计数用小图标（原尺寸 104x104）")

    frames = []
    for i, fn in enumerate(COIN_FLIP_FRAMES, 1):
        src = ART / "bar_props_art" / fn
        im = load_rgba(src).resize((256, 256), Image.LANCZOS)
        out = d / "flip" / f"coin_flip_{i:02d}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        w, h, _ = save_png(im, out)
        record("coin", f"coin_flip_{i:02d}", out, f"art/bar_props_art/{fn}", w, h, "抛硬币动画帧（保留 1000 画布→256 对齐）")
        frames.append({"i": i, "file": f"coin/flip/coin_flip_{i:02d}.png", "source": fn})

    data = {
        "generated_by": GENERATED_BY,
        "version": VERSION,
        "currency_zh": "地狱硬币",
        "currency_note": "游戏内只有一种硬币（金币/银币是对「钥匙 KEY」的区分，不是硬币；"
                         "全资源里没有 coin_front/coin_back 之外的币种变体）。",
        "face_note": "官方没有标注表/里；按抛硬币动画 (T_COINFLIP_A_*) 展示的一面约定 front=TYPEA 骷髅面，"
                     "back=TYPEB 红恶魔面。",
        "files": {i["name"]: i["file"] for i in items},
        "items": items,
        "flip_frames": frames,
        "flip_frames_note": "12 帧是从 18 帧序列里按导出资源实际存在的那 12 帧抽样（0001,0003,0004,0006,0007,0009,"
                            "0010,0012,0013,0015,0016,0018），保留 1:1 方形画布，可直接当动画序列播放。"
                            "逐帧看：骷髅面与恶魔面在旋转中交替出现，说明硬币两面都在用；"
                            "「哪面=天堂、哪面=地狱」的判定逻辑没在导出资源里，需要游戏内实测。",
    }
    json_write("coin.json", data)
    SUMMARY["coin"] = {"count": len(items) + len(frames)}
    return data


# ---------- 3. 成就 ----------
def build_achievements(trophy: dict) -> dict:
    d = OUT / "achievements"
    d.mkdir(parents=True, exist_ok=True)
    items = []
    for i in range(1, 36):
        key = f"TROPHY_{i:02d}"
        src = need(ILL / "Achievement" / f"Achievement_{i:02d}.png")
        out = d / f"A{i:02d}.png"
        shutil.copyfile(src, out)  # 256x256 原生像素画，直接复制，不重编码
        w, h = Image.open(out).size
        record("achievements", f"A{i:02d}", out, f"DigitalArtbook/Illust/Achievement/Achievement_{i:02d}.png",
               w, h, L(trophy, f"{key}_NAME", "zh-hans"))
        items.append({
            "id": key,
            "index": i,
            "icon": f"achievements/A{i:02d}.png",
            "icon_source": f"Achievement_{i:02d}.png",
            "name_zh": L(trophy, f"{key}_NAME", "zh-hans"),
            "desc_zh": L(trophy, f"{key}_TEXT", "zh-hans"),
            "name_ja": L(trophy, f"{key}_NAME", "ja"),
            "desc_ja": L(trophy, f"{key}_TEXT", "ja"),
            "name_en": L(trophy, f"{key}_NAME", "en"),
            "desc_en": L(trophy, f"{key}_TEXT", "en"),
        })
    data = {
        "generated_by": GENERATED_BY,
        "version": VERSION,
        "count": len(items),
        "icon_mapping_note": TROPHY_ICON_NOTE,
        "achievements": items,
    }
    json_write("achievements.json", data)
    SUMMARY["achievements"] = {"count": len(items)}
    return data


# ---------- 4. 结局 ----------
def build_endings(ending: dict) -> dict:
    d = OUT / "endings"
    d.mkdir(parents=True, exist_ok=True)
    items = []
    for code in ENDING_DEFS:
        key = f"END_{code}"
        src = need(ART / "ui_ending_title" / f"T_ENDING_{code}.png")
        im = load_rgba(src)
        im = resize_max_w(im, MAX_ENDING_W)
        out = d / f"ending_{code}.jpg"
        w, h, _ = save_jpg(im, out, JPG_Q_ENDING)
        record("endings", f"ending_{code}", out, f"art/ui_ending_title/T_ENDING_{code}.png", w, h, "")
        items.append({
            "id": key,
            "index": int(code) // 10,
            "code": code,
            "name_zh": L(ending, key, "zh-hans"),
            "name_ja": L(ending, key, "ja"),
            "name_en": L(ending, key, "en"),
            "quote_zh": L(ending, f"{key}_VOICE", "zh-hans"),
            "quote_ja": L(ending, f"{key}_VOICE", "ja"),
            "quote_en": L(ending, f"{key}_VOICE", "en"),
            "image": f"endings/ending_{code}.jpg",
            "image_source": f"T_ENDING_{code}.png",
            "w": w,
            "h": h,
            "category": None,
        })
    data = {
        "generated_by": GENERATED_BY,
        "version": VERSION,
        "count": len(items),
        "headings": {
            "BAD": L(ending, "END_HEADING_BAD", "zh-hans"),
            "TRUE_Q": L(ending, "END_HEADING_TRUE_Q", "zh-hans"),
            "TRUE": L(ending, "END_HEADING_TRUE", "zh-hans"),
            "HAPPY": L(ending, "END_HEADING_HAPPY", "zh-hans"),
        },
        "headings_note": "END_HEADING_BAD/TRUE_Q/TRUE/HAPPY 是结局页会显示的 4 种标题类别；"
                         "但导出资源里没有「哪个 END_xxx 属于哪一类」的映射数据。",
        "image_note": "T_ENDING_* 是结局页用的插画/标题图；大部分是黑白/单色（结局演出风格），"
                      "060/090/100 带少量彩色。原图非 16:9（有 1708x960、780x560、448x800 等），已按 ≤1280 宽缩放。",
        "gap_note": "category 暂为 null：需要在游戏里跑出对应结局，或解包 DA_Ending/GA_MainGameState_Ending 蓝图才能确定分类。",
        "endings": items,
    }
    json_write("endings.json", data)
    SUMMARY["endings"] = {"count": len(items)}
    return data


# ---------- 5. CG ----------
def build_cg() -> dict:
    d = OUT / "cg"
    d.mkdir(parents=True, exist_ok=True)
    items = []
    total = 0
    for i, (key, rel, title, desc, cat) in enumerate(CG_DEFS, 1):
        if rel:
            src = need(ILL / rel.split("Illust/", 1)[1])
        else:
            src = need(ART / "bar_env" / f"{key}.png")
        im = load_rgba(src)
        orig = im.size
        if cat != "character":
            im, trimmed = trim_dark_bars(im)
        else:
            trimmed = False
            im = resize_max_h(im, 1400)
        im = resize_max_w(im, MAX_CG_W)
        if cat == "character":
            out = d / f"cg_{i:02d}.png"
            w, h, size = save_png(im, out)
        else:
            out = d / f"cg_{i:02d}.jpg"
            w, h, size = save_jpg(im, out, JPG_Q_CG)
        total += size
        record("cg", f"cg_{i:02d}", out, str(src.relative_to(GAME_DIR)) if src.is_relative_to(GAME_DIR) else str(src),
               w, h, title)
        items.append({
            "id": f"cg_{i:02d}",
            "file": f"cg/{out.name}",
            "title_zh": title,
            "desc_zh": desc,
            "category": cat,
            "source": (str(src.relative_to(GAME_DIR)) if src.is_relative_to(GAME_DIR)
                       else str(src.relative_to(ROOT))).replace("\\", "/"),
            "orig_size": [orig[0], orig[1]],
            "size": [w, h],
            "trimmed_black_bars": trimmed,
        })
    data = {
        "generated_by": GENERATED_BY,
        "version": VERSION,
        "count": len(items),
        "max_width": MAX_CG_W,
        "total_bytes": total,
        "format_note": "不透明 CG 用 JPEG(q90) 控制体积；透明立绘(character)保留 PNG。"
                       "原画册里不少 Still_* 是 1920x1080 黑底居中插画，导出时已自动裁掉纯黑边（trimmed_black_bars=true），"
                       "否则缩到 1280 宽后插画本身只剩两三百像素。",
        "gif_note": "DigitalArtbook/GIF 里 73 个 1280x720 动画 GIF（共 50.9MB）属于动作参考，已由 M1/M2 的 clips/voice 管线消化，"
                    "不做 CG 静帧导出；完整清单见报告。",
        "item_note": "Illust/Item 的 12 张 Item_Card_* 卡面原画与 cards/ 里的卡面重复，未重复计入 CG；"
                     "12 瓶酒原画也只作盘点，不复制。",
        "cg": items,
    }
    json_write("cg.json", data)
    SUMMARY["cg"] = {"count": len(items), "bytes": total}
    return data


# ---------- 6. 对决 UI ----------
def _ui_sections(names: list[str]) -> dict[str, list[str]]:
    """把 UI 件按用途归类（互斥，便于程序按 section 取图）。"""
    sections: dict[str, list[str]] = {
        "buttons": [], "frames": [], "hand_panels": [], "dividers": [],
        "keys": [], "items": [], "glass": [], "misc": [],
    }
    for n in names:
        if n.startswith("btn_"):
            sections["buttons"].append(n)
        elif n in ("heading_frame", "heading_frame_serif", "skill_frame"):
            sections["frames"].append(n)
        elif n.startswith("hand_panel"):
            sections["hand_panels"].append(n)
        elif n.startswith("divider"):
            sections["dividers"].append(n)
        elif n.startswith("key_") or n.startswith("card_key_"):
            sections["keys"].append(n)
        elif n.startswith("item_"):
            sections["items"].append(n)
        elif n in ("glass_base", "glass_typeb"):
            sections["glass"].append(n)
        else:
            sections["misc"].append(n)
    return {k: v for k, v in sections.items() if v}


def build_ui() -> dict:
    d = OUT / "ui"
    d.mkdir(parents=True, exist_ok=True)
    items = []

    def add(name, src: Path, how, val, note, trim=False):
        im = load_rgba(src)
        if trim:
            im = trim_alpha(im)
        if how == "w":
            im = resize_max_w(im, val)
        elif how == "h":
            im = resize_max_h(im, val)
        w, h, size = save_png(im, d / name)
        record("ui", name[:-4], d / name, f"art/bar_props_art/{src.name}" if src.parent.name == "bar_props_art"
               else f"art/{src.parent.name}/{src.name}", w, h, note)
        items.append({"name": name[:-4], "file": f"ui/{name}", "w": w, "h": h, "note": note,
                      "source": f"{src.parent.name}/{src.name}"})
        return im, w, h

    for name, src, how, val, note in UI_IMAGES:
        trim = ("T_GLASS" in src.name or "Key" in src.name or "GUI_Item" in src.name
                or "HELP_ICON" in src.name or "T_CardCheck" in src.name)
        add(name, src, how, val, note, trim=trim)

    # 酒杯逐帧（保留正方形画布以保证动画对齐）
    glass_frames = {"loop": [], "select": [], "start": [], "typeb": []}
    for group, pattern in (
        ("loop", "T_GLASS_A_TYPEA_LOOP_*.png"),
        ("select", "T_GLASS_A_TYPEA_SELECT_*.png"),
        ("start", "T_GLASS_A_TYPEA_START_*.png"),
        ("typeb", "T_GLASS_A_TYPEB_*.png"),
    ):
        files = sorted((ART / "bar_props_art").glob(pattern))
        for i, src in enumerate(files, 1):
            im = load_rgba(src).resize((240, 240), Image.LANCZOS)
            out = d / "glasses" / f"glass_{group}_{i:02d}.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            w, h, _ = save_png(im, out)
            record("ui", f"glass_{group}_{i:02d}", out, f"art/bar_props_art/{src.name}", w, h, f"酒杯帧 {group}")
            glass_frames[group].append({"i": i, "file": f"ui/glasses/{out.name}", "source": src.name})

    # 12 瓶酒
    bottles = []
    for slug, fn in BOTTLE_MAP:
        src = need(ART / "bar_props_art" / fn)
        im = resize_max_h(trim_alpha(load_rgba(src)), 180)
        out = d / "bottles" / f"bottle_{slug}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        w, h, _ = save_png(im, out)
        record("ui", f"bottle_{slug}", out, f"art/bar_props_art/{fn}", w, h, f"酒瓶 {slug}")
        bottles.append({"slug": slug, "file": f"ui/bottles/{out.name}", "source": fn, "w": w, "h": h})

    # 梵诡/技能特效
    effects = []
    picks = [
        ("effect_card.png", SPR / "T_FAM_TRICK/T_FAM_TRICK_TYPE-CARD", "w", 400, "梵诡·卡牌型特效"),
        ("effect_rule.png", SPR / "T_FAM_TRICK/T_FAM_TRICK_TYPE-RULE", "w", 640, "梵诡·规则型特效"),
        ("effect_bottle.png", SPR / "T_FAM_TRICK/T_FAM_TRICK_TYPE-BOTTLE", "w", 640, "梵诡·酒瓶型特效"),
        ("effect_double_rule.png", SPR / "T_FAM_TRICK/DOUBLE/T_FAM_TRICK_TYPE-RULE-RULE", "w", 640,
         "梵诡·双规则型特效"),
    ]
    for name, folder, how, val, note in picks:
        files = sorted(folder.glob("*.png"))
        if not files:
            warn(f"缺少特效帧：{folder}")
            continue
        # 取「信息量最大」的一帧（末帧往往已经淡出/几乎透明）
        src = max(files, key=lambda p: p.stat().st_size)
        im = load_rgba(src)
        im = resize_max_w(im, val) if how == "w" else resize_max_h(im, val)
        w, h, _ = save_png(im, d / name)
        record("ui", name[:-4], d / name, str(src.relative_to(EXPORT)).replace("\\", "/"), w, h, note)
        effects.append({"name": name[:-4], "file": f"ui/{name}", "w": w, "h": h, "note": note,
                        "frame_dir": str(folder.relative_to(EXPORT)).replace("\\", "/")})

    # 胜负 chibi
    for name, src, how, val, note in SPRITE_PICKS:
        need(src)
        im = trim_alpha(load_rgba(src))
        im = resize_max_w(im, val) if how == "w" else resize_max_h(im, val)
        w, h, _ = save_png(im, d / name)
        record("ui", name[:-4], d / name, str(src.relative_to(EXPORT)).replace("\\", "/"), w, h, note)
        effects.append({"name": name[:-4], "file": f"ui/{name}", "w": w, "h": h, "note": note,
                        "source": str(src.relative_to(EXPORT)).replace("\\", "/")})

    # 数字（focus 版大号发光数字）
    numbers = []
    for n in range(10):
        src = need(ART / "ui_common" / f"N3_{n}_Number_focus.png")
        im = resize_max_h(trim_alpha(load_rgba(src)), 110)
        out = d / "numbers" / f"num_focus_{n}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        w, h, _ = save_png(im, out)
        record("ui", f"num_focus_{n}", out, f"art/ui_common/N3_{n}_Number_focus.png", w, h, "大号发光数字")
        numbers.append({"digit": n, "file": f"ui/numbers/{out.name}", "w": w, "h": h})

    data = {
        "generated_by": GENERATED_BY,
        "version": VERSION,
        "count": (len(items) + len(bottles) + len(numbers)
                  + sum(len(v) for v in glass_frames.values()) + len(effects)),
        "sections": _ui_sections([i["name"] for i in items]),
        "items": items,
        "bottles": bottles,
        "numbers": numbers,
        "glasses": {
            "canvas": [240, 240],
            "note": "27 帧酒杯动画（原 1200x1200 画布等比缩到 240，保留位置对齐）。原图目录 export/FemmeSoule/art/bar_props_art/T_GLASS_A_*",
            "frames": glass_frames,
        },
        "effects_and_results": effects,
        "reuse_from_app_assets_ui": {
            "bubble": "app/assets/ui/bubble.png（对话框）",
            "obi": "app/assets/ui/obi.png（黑标题带）",
            "n2_numbers": "app/assets/ui/n2_0..9.png（黑边数字，0-9）",
            "glass_small": "app/assets/ui/glass.png（98x140 小酒杯）",
            "coin_existing": "app/assets/ui/coin.png（现有=骷髅面，和 m3/coin/coin_front.png 同源）",
            "divider": "app/assets/ui/divider.png / line_alcohol.png",
        },
        "gap_note": "「回合/Turn」「VS」「胜负文字横幅」「卡槽专用图」在导出资源里都没有独立文字贴图："
                     "胜负目前只能用 chibi（fam_win / fam_result_a~c）+ 自制文字；回合数用 num_focus_* 数字拼；"
                     "卡槽用 cards/card_frame.png 或 hand_panel_*。",
    }
    json_write("ui.json", data)
    SUMMARY["ui"] = {"count": data["count"]}
    return data


# ---------- 7. 梵诡规则（bonus） ----------
def build_fam_rules(famrule: dict) -> dict:
    d = OUT / "fam_rules"
    d.mkdir(parents=True, exist_ok=True)
    items = []
    icons = {}
    for n, src in RULE_ICON_FILES.items():
        need(src)
        im = resize_max_h(trim_alpha(load_rgba(src)), 160)
        out = d / f"rule_{n:02d}.png"
        w, h, _ = save_png(im, out)
        record("fam_rules", f"rule_{n:02d}", out, f"art/bar_props_art/{src.name}", w, h, "梵诡图标")
        icons[n] = f"fam_rules/rule_{n:02d}.png"
    # 备用占位图标：数据资产里 Icon 指向 T_Bowl01_C（3D 碗的材质贴图，不是 UI 图标），
    # 用官方 HELP_ICON（问号）占位，避免出现一张白方块。
    help_src = ART / "ui_common" / "HELP_ICON.png"
    bowl_file = None
    if help_src.exists():
        im = resize_max_h(trim_alpha(load_rgba(help_src)), 160)
        out = d / "icon_unknown.png"
        w, h, _ = save_png(im, out)
        record("fam_rules", "icon_unknown", out, "art/ui_common/HELP_ICON.png", w, h,
               "占位图标（数据资产里 Icon 指向 T_Bowl01_C 的规则用官方问号图标代替）")
        bowl_file = "fam_rules/icon_unknown.png"

    for i in range(1, 20):
        name = f"DA_FamSkillItem_{i:04d}"
        asset = load_asset(name)
        p = asset["props"]
        loc = f"SYS_01RUL_{i:02d}"
        category = (p.get("CutInCategory") or "").split("::")[-1] or None
        icon_tex = tex_stem(p.get("Icon", ""))
        if icon_tex.startswith("RuleIcon_"):
            try:
                icon_file = icons.get(int(icon_tex.split("_")[-1]))
            except ValueError:
                icon_file = None
        else:
            icon_file = None
        if icon_file is None:
            icon_file = bowl_file
        effects = []
        for ef in asset["effects"]:
            ability = ef["params"].get("FamAbilityClass", "")
            short = ability.split(".")[-1].replace("_C", "").split("/")[-1]
            eff = {"ability": short}
            if "EventMagnitude" in ef["params"]:
                eff["magnitude"] = ef["params"]["EventMagnitude"]
            effects.append(eff)
        unlock = {}
        if "RequiredUnlockedDrinks" in p:
            unlock["required_unlocked_drinks"] = [tex_stem(x) for x in p["RequiredUnlockedDrinks"]]
        for k in ("RequiredUnlockedSpecialDrinkCount", "RequiredFamAlcoholPercent"):
            if k in p:
                unlock[k] = p[k]
        item = {
            "id": i,
            "data_asset": name,
            "loc_key": loc,
            "category": category,
            "category_zh": {"Rule": "规则型", "Bottle": "酒瓶型", "Card": "卡牌型"}.get(category, "未分类"),
            "name_zh": L(famrule, f"{loc}_00", "zh-hans"),
            "desc_zh": L(famrule, f"{loc}_01", "zh-hans"),
            "name_ja": L(famrule, f"{loc}_00", "ja"),
            "desc_ja": L(famrule, f"{loc}_01", "ja"),
            "name_en": L(famrule, f"{loc}_00", "en"),
            "desc_en": L(famrule, f"{loc}_01", "en"),
            "enabled": bool(p.get("bIsEnabled", True)),
            "icon_texture": icon_tex,
            "icon": icon_file,
            "effects": effects,
            "unlock": unlock or None,
        }
        if not item["name_zh"]:
            warn(f"梵诡 {i} 缺本地化文本（loc={loc}），可能为游戏内禁用规则")
        items.append(item)
    data = {
        "generated_by": GENERATED_BY,
        "version": VERSION,
        "count": len(items),
        "trigger_zh": "梵每喝下 3 杯酒后发动一次梵诡；可以花硬币「更改」重新抽（HELP_040）。",
        "source": "export/FemmeSoule/gamedata/DA_FamSkillItem_0001..0019.json + "
                  "export/FemmeSoule/localize/DA_LocalizeTextData_FamRule.json（SYS_01RUL_NN 与 DA_FamSkillItem_00NN 按效果数值逐条核对一致）",
        "deck_note": "DA_FamSkillItem_Deck 有 20 个槽位，但软引用在 dump 里是空值，无法还原「第几回合出哪条规则」的顺序 → 缺口。",
        "rules": items,
    }
    json_write("fam_rules.json", data)
    SUMMARY["fam_rules"] = {"count": len(items)}
    return data


# ---------- 8. 酒桌模板（bonus） ----------
def build_drink_decks() -> dict:
    items = []
    for i in range(4):
        name = f"DA_DeckTemplate{i:02d}"
        p = load_asset(name)["props"]
        items.append({
            "id": name,
            "rate": p.get("Rate"),
            "strong_drink_count": p.get("StrongDrinkCount"),
            "weak_drink_count": p.get("WeakDrinkCount"),
            "total_glasses": (p.get("StrongDrinkCount") or 0) + (p.get("WeakDrinkCount") or 0),
        })
    data = {
        "generated_by": GENERATED_BY,
        "version": VERSION,
        "count": len(items),
        "source": "export/FemmeSoule/gamedata/DA_DeckTemplate00..03.json（BCS_DrinkDeckTemplateDataAsset）",
        "note": "酒桌（酒瓶牌堆）模板：决定一局里强酒/弱酒各几杯。00/01 带 Rate（出现权重），02/03 没有 → "
                "推测是难度递进：越往后强酒越多、弱酒越少。",
        "templates": items,
    }
    json_write("drink_decks.json", data)
    SUMMARY["drink_decks"] = {"count": len(items)}
    return data


# ---------------------------------------------------------------- 主流程
def main() -> int:
    print(f"[M3] ROOT   = {ROOT}")
    print(f"[M3] EXPORT = {EXPORT}")
    print(f"[M3] ARTBOOK= {ARTBOOK}")
    for p in (ART, LOC, SPR, GAMEDATA, ARTBOOK / "Illust"):
        need(p)

    # 幂等清理：只动 m3 下自己管理的目录/JSON
    managed_dirs = ["cards", "coin", "achievements", "endings", "cg", "ui", "fam_rules"]
    managed_json = ["cards.json", "coin.json", "achievements.json", "endings.json",
                    "cg.json", "ui.json", "fam_rules.json", "drink_decks.json", "m3_manifest.csv"]
    if OUT.exists():
        for sub in managed_dirs:
            p = OUT / sub
            if p.exists():
                shutil.rmtree(p)
        for j in managed_json:
            p = OUT / j
            if p.exists():
                p.unlink()
    OUT.mkdir(parents=True, exist_ok=True)

    trick = load_localize("DA_LocalizeTextData_Trick")
    trophy = load_localize("DA_LocalizeTextData_Trophy")
    ending = load_localize("DA_LocalizeTextData_EndingCall")
    famrule = load_localize("DA_LocalizeTextData_FamRule")

    print("\n[1/8] 卡牌 ...")
    build_cards(trick)
    print("[2/8] 硬币 ...")
    build_coin()
    print("[3/8] 成就 ...")
    build_achievements(trophy)
    print("[4/8] 结局 ...")
    build_endings(ending)
    print("[5/8] CG ...")
    build_cg()
    print("[6/8] 对决 UI ...")
    build_ui()
    print("[7/8] 梵诡规则 ...")
    build_fam_rules(famrule)
    print("[8/8] 酒桌模板 ...")
    build_drink_decks()

    # manifest
    import csv
    man = OUT / "m3_manifest.csv"
    with man.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["group", "name", "file", "w", "h", "bytes", "source", "note"])
        w.writeheader()
        for row in sorted(MANIFEST, key=lambda r: (r["group"], r["file"])):
            w.writerow(row)

    total_bytes = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print("\n================ M3 导出汇总 ================")
    for k, v in SUMMARY.items():
        print(f"  {k:14s} {v}")
    print(f"  文件总数       {len(MANIFEST)} (+9 JSON)")
    print(f"  总体积         {total_bytes / 1048576:.1f} MB")
    if WARNINGS:
        print(f"\n  警告 {len(WARNINGS)} 条：")
        for w_ in WARNINGS:
            print("   -", w_)
    print(f"\n  输出目录：{OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
