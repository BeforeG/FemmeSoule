# -*- coding: utf-8 -*-
"""构建 app/assets/m3/battle_balance.json —— M3「酒桌对决」桌宠版数值/技能/机制平衡表。

只读导出数据与已有 app 资产，不改 app 代码；产物为数据 JSON。
官方数据优先；官方没有的字段用「简化/近似」并在 notes / 条目内标注。

运行：
  python tools/pipeline/build_battle_balance.py
产物：
  app/assets/m3/battle_balance.json
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSET_MAP = os.path.join(ROOT, "export", "FemmeSoule", "asset_map")
APP = os.path.join(ROOT, "app", "assets")
M3 = os.path.join(APP, "m3")
OUT = os.path.join(M3, "battle_balance.json")


def load_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def clean(s):
    if s is None:
        return None
    s = str(s).replace("\r", "")
    s = s.replace("\\n", "\n")
    return s.strip()


def read_csv(path):
    import csv
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- 数据源
cards_doc = load_json(os.path.join(M3, "cards.json"))
drinks_doc = load_json(os.path.join(APP, "drinks.json"))
fam_doc = load_json(os.path.join(M3, "fam_rules.json"))
ach_doc = load_json(os.path.join(M3, "achievements.json"))
music = load_json(os.path.join(APP, "music.json"))
battle_flow = load_json(os.path.join(M3, "battle_flow.json"))
skills_csv = read_csv(os.path.join(ASSET_MAP, "skills.csv"))
drinks_csv = read_csv(os.path.join(ASSET_MAP, "drinks.csv"))
fam_csv = read_csv(os.path.join(ASSET_MAP, "fam_rules.csv"))
souls_csv = read_csv(os.path.join(ASSET_MAP, "souls.csv"))
levels_csv = read_csv(os.path.join(ASSET_MAP, "levels_bgm.csv"))
trick_scripts = read_csv(os.path.join(ASSET_MAP, "trick_scripts.csv"))

cards_by_item = {}
for c in cards_doc["cards"]:
    for item_id in [c["skill_item_id"]] + [int(a.split("_")[-1]) for a in c["data_assets"]]:
        cards_by_item[item_id] = c

music_by_title = {m["title"]: m for m in music}
drink_by_id = {d["id"]: d for d in drinks_doc}
drink_csv_by_id = {int(d["drink_id"]): d for d in drinks_csv}
fam_json_by_id = {r["id"]: r for r in fam_doc["rules"]}
fam_csv_by_id = {int(r["id"]): r for r in fam_csv if r["id"] and r["id"] != "NaN"}
souls_by_id = {r["soul_id"]: r for r in souls_csv}
ach_by_id = {a["id"]: a for a in ach_doc["achievements"]}
trick_se_by_script = {r["script"]: (r.get("se") or "") for r in trick_scripts}
flow_rule_by_id = {r["id"]: r for r in battle_flow["rules"]}

# 官方台词/语音池已在 battle_flow.json / fam_rules.json 中校验过，本表不内嵌引用。

# ---------------------------------------------------------------- 技能效果（桌宠枚举 + 逐级参数）
# 参数来源：export/.../skills_rank.csv（官方 4 档效果实例与参数）
SKILL_EFFECTS = {
    "0001": [
        ("check_glass", {"target": "one_unopened_glass", "reveal": "true_alcohol",
                         "extra_check_chance": 0, "extra_check_count": 1}),
        ("check_glass", {"target": "one_unopened_glass", "reveal": "true_alcohol",
                         "extra_check_chance": 30, "extra_check_count": 1}),
        ("check_glass", {"target": "one_unopened_glass", "reveal": "true_alcohol",
                         "extra_check_chance": 60, "extra_check_count": 1}),
        ("check_glass", {"target": "one_unopened_glass", "reveal": "true_alcohol",
                         "extra_check_chance": 90, "extra_check_count": 1}),
    ],
    "0002": [
        ("drink_two_glasses", {"glasses": 2, "reduce_gain_chance": 0, "reduce_gain_multiplier": 0.5}),
        ("drink_two_glasses", {"glasses": 2, "reduce_gain_chance": 10, "reduce_gain_multiplier": 0.5}),
        ("drink_two_glasses", {"glasses": 2, "reduce_gain_chance": 25, "reduce_gain_multiplier": 0.5}),
        ("drink_two_glasses", {"glasses": 2, "reduce_gain_chance": 50, "reduce_gain_multiplier": 0.5}),
    ],
    "0003": [
        ("reduce_own_drunk_and_max", {"drunk_delta": -8, "max_delta": -3, "self_destruct_uses": 3}),
        ("reduce_own_drunk_and_max", {"drunk_delta": -8, "max_delta": -2, "self_destruct_uses": 3}),
        ("reduce_own_drunk_and_max", {"drunk_delta": -8, "max_delta": -1, "self_destruct_uses": 3}),
        ("reduce_own_drunk_and_max", {"drunk_delta": -10, "max_delta": -1, "self_destruct_uses": 3}),
    ],
    "0004": [
        ("multiply_glass_degree", {"multiply": 2, "select": "one_unopened_glass", "stackable": True}),
        ("multiply_glass_degree", {"multiply": 3, "select": "one_unopened_glass", "stackable": True}),
        ("multiply_glass_degree", {"multiply": 4, "select": "one_unopened_glass", "stackable": True}),
        ("multiply_glass_degree", {"multiply": 5, "select": "one_unopened_glass", "stackable": True}),
    ],
    "0005": [
        ("her_drinks_two", {"her_drinks": 2, "success_percent": 50, "on_fail": "no_effect"}),
        ("her_drinks_two", {"her_drinks": 2, "success_percent": 70, "on_fail": "no_effect"}),
        ("her_drinks_two", {"her_drinks": 2, "success_percent": 90, "on_fail": "no_effect"}),
        ("her_drinks_two", {"her_drinks": 2, "success_percent": 100, "on_fail": "no_effect"}),
    ],
    "0006": [
        ("break_glass_and_skip", {"remove_glasses": 1, "skip_player_drink": True, "her_drinks": 1,
                                  "extra_draw_chance": 0, "extra_draw_count": 1}),
        ("break_glass_and_skip", {"remove_glasses": 1, "skip_player_drink": True, "her_drinks": 1,
                                  "extra_draw_chance": 50, "extra_draw_count": 1}),
        ("break_glass_and_skip", {"remove_glasses": 1, "skip_player_drink": True, "her_drinks": 1,
                                  "extra_draw_chance": 100, "extra_draw_count": 1}),
        ("break_glass_and_skip", {"remove_glasses": 1, "skip_player_drink": True, "her_drinks": 1,
                                  "extra_draw_chance": 100, "extra_draw_count": 1}),
    ],
    "0007": [
        ("draw_status_by_glass_count", {"status_card_pool": ["0101", "0102", "0103", "0104"],
                                        "count_by": "player_glasses_drunk_this_match",
                                        "duration_turns": 2, "hand_cap_respect": True}),
    ] * 4,
    "0008": [
        ("coinflip_glass_change", {"heads": "water", "tails": "hellspiritus",
                                   "rotate_speed_percent": 100}),
        ("coinflip_glass_change", {"heads": "water", "tails": "hellspiritus",
                                   "rotate_speed_percent": 50}),
        ("coinflip_glass_change", {"heads": "water", "tails": "hellspiritus",
                                   "rotate_speed_percent": 25}),
        ("coinflip_glass_change", {"heads": "water", "tails": "hellspiritus",
                                   "rotate_speed_percent": 10}),
    ],
    "0009": [
        ("transfer_delta_and_clear", {"transfer": "player_round_gain_to_her",
                                      "clear_hand_after_next_draw": True,
                                      "requirement_mode": "offset_from_player_max",
                                      "rank_offset": -4}),
        ("transfer_delta_and_clear", {"transfer": "player_round_gain_to_her",
                                      "clear_hand_after_next_draw": True,
                                      "requirement_mode": "offset_from_player_max",
                                      "rank_offset": -3}),
        ("transfer_delta_and_clear", {"transfer": "player_round_gain_to_her",
                                      "clear_hand_after_next_draw": True,
                                      "requirement_mode": "offset_from_player_max",
                                      "rank_offset": -2}),
        ("transfer_delta_and_clear", {"transfer": "player_round_gain_to_her",
                                      "clear_hand_after_next_draw": True,
                                      "requirement_mode": "offset_from_player_max",
                                      "rank_offset": -1}),
    ],
    "0010": [
        ("randomize_hand", {"scope": "player_skill_cards", "exclude_status": True,
                            "extra_draw_chance": 0}),
        ("randomize_hand", {"scope": "player_skill_cards", "exclude_status": True,
                            "extra_draw_chance": 25}),
        ("randomize_hand", {"scope": "player_skill_cards", "exclude_status": True,
                            "extra_draw_chance": 50}),
        ("randomize_hand", {"scope": "player_skill_cards", "exclude_status": True,
                            "extra_draw_chance": 100}),
    ],
}

# 状态卡：0101-0104 = 恶魔之肝 Lv1-4（-1..-4 度），0201-0204 = 烂醉 Lv1-4（+1..+4 度）
STATUS_EFFECTS = {}
for i, delta in enumerate((-1, -2, -3, -4)):
    STATUS_EFFECTS["010%d" % (i + 1)] = (
        "status_alcohol_offset",
        {"delta_degrees": delta, "pet_drunk_offset": delta * 5, "duration_turns": 2,
         "auto_remove": True, "can_select": False, "applies": "per_glass_gain",
         "generated_by": ["0007"]},
    )
for i, delta in enumerate((1, 2, 3, 4)):
    STATUS_EFFECTS["020%d" % (i + 1)] = (
        "status_alcohol_offset",
        {"delta_degrees": delta, "pet_drunk_offset": delta * 5, "duration_turns": 2,
         "auto_remove": True, "can_select": False, "applies": "per_glass_gain",
         "generated_by": ["fam_rule_15"]},
    )

SKILL_NOTES = {
    "0001": ["消耗品：只能对未开杯使用（官方 bRequiresUnopenedGlass=true）。",
             "Lv.1 无额外随机；Lv.2/3/4 的 30/60/90% 来自官方 RandomAdditionalChance。"],
    "0002": ["使用后立即进入选杯/饮用结算（官方：使用后立即进入选杯环节）。",
             "ReduceAlcoholResultRandom 简化：触发时本卡两杯合计醉意 ×0.5。"],
    "0003": ["醉意上限 -N 为「本场永久」；3 次自灭来自官方 SelfDestructUseCount=3，"
             "对应成就 TROPHY_10 自我亵渎（单场用满 3 次即自灭判负）。"],
    "0004": ["Lv.1 官方参数为空，按官方文案「度数变为2倍」取 2。",
             "可叠乘（官方成就 TROPHY_28「99」玩法）。"],
    "0005": ["成功时她喝 2 杯；失败无事发生。使用后立即进入选杯环节。",
             "官方 4 档只改成功率 50/70/90/100。"],
    "0006": ["RemoveGlass=砸碎 1 杯 + 跳过玩家本回合饮用（近似「免疫」本回合伤害）。",
             "AddDrawCard 的触发率 0/50/100/100 来自官方 RandomPercent；官方未写抽几张，"
             "桌宠按 1 张处理（攻略口径称 Lv.MAX 2 张，未在数据里证实，不采纳）。"],
    "0007": ["官方 4 档效果实例相同，等级只影响使用门槛；生成「恶魔之肝」状态卡。",
             "状态卡数值 -1/-2/-3/-4 度按 ×5 换算成桌宠醉意 -5/-10/-15/-20。"],
    "0008": ["官方 4 档只改硬币旋转速度（演出），结果不变。",
             "正反面映射官方未公开；沿用 coin.json 素材约定：骷髅面=水、恶魔面=地狱生命之水。"],
    "0009": ["需求模式为 OffsetFromAlcoholMax：阈值 = 玩家上限 + (-4/-3/-2/-1)。",
             "转移「本回合玩家上升的全部醉意」给梵，下次抽牌后清空手牌。"],
    "0010": ["ChangeOtherCardRandom=手牌全部随机（不含状态卡）；"
             "Lv.2/3/4 额外抽牌率 25/50/100% 来自官方 RandomPercent。"],
}
STATUS_NOTES = ("不可主动使用、不可随机抽到；由 0007 兴奋剂 / 梵诡「宿醉」生成，2 回合后消失。"
                "官方数值是度数偏移，桌宠按 1 度=5 醉意换算（pet_drunk_offset）。")

# 获取途径（官方 drinks.csv 的 skill_pool 反推）
obtain_map = {}
for d in drinks_csv:
    for tok in (d.get("skill_pool") or "").split():
        sid = tok.split("_")[-1]
        obtain_map.setdefault(sid, []).append(int(d["drink_id"]))
# 0007/0001/0002/0003 出现在所有酒池；特殊酒额外 1 张专属
EXCLUSIVE_DRAW = {"0004": [90], "0005": [60], "0006": [80], "0007": [110],
                  "0008": [50], "0009": [70], "0010": [100]}

skills = []
for c in cards_doc["cards"]:
    is_status = c["kind"] == "status"
    if not is_status:
        sid = "%04d" % int(c["skill_item_id"])
        ranks_src = c["ranks"]
        card_ranks = [{"lv": r["rank"], "image": r["image"], "desc_zh": clean(r["desc_zh"])}
                      for r in ranks_src]
        rank_alcohol = c["rank_required_alcohol"]
        mode = "absolute"
        if c["rank_required_alcohol_mode"]:
            mode = "offset_from_player_max"
        effects = SKILL_EFFECTS[sid]
        ranks = []
        for i, (etype, params) in enumerate(effects):
            ranks.append({
                "lv": i + 1,
                "effect_type": etype,
                "params": params,
                "desc_zh": card_ranks[i]["desc_zh"],
                "image": card_ranks[i]["image"],
            })
        skills.append({
            "id": sid,
            "skill_item_id": int(c["skill_item_id"]),
            "kind": "player",
            "slug": c["slug"],
            "name_zh": c["name_zh"],
            "name_ja": c["name_ja"],
            "name_en": c["name_en"],
            "official_random_draw_rate": c["random_draw_rate"],
            "draw_rate": c["random_draw_rate"],
            "required_alcohol": c["required_alcohol"],
            "rank_alcohol": rank_alcohol,
            "rank_alcohol_mode": mode,
            "requires_unopened_glass": (sid == "0001"),
            "hand_count_draw_decay": c["hand_count_draw_decay"],
            "is_special": c["is_special"],
            "obtainable_from_drinks": sorted(set(obtain_map.get(sid, []))),
            "exclusive_from_drinks": EXCLUSIVE_DRAW.get(sid, []),
            "effect_classes": c["effect_classes"],
            "card_front_default": c["front"],
            "ranks": ranks,
            "notes": SKILL_NOTES.get(sid, []),
        })
    else:
        # 状态卡：每个 rank 拆成一张独立状态卡（0101.. / 0201..）
        for r in c["ranks"]:
            item_id = int(c["data_assets"][r["rank"] - 1].split("_")[-1])
            sid = "%04d" % item_id
            etype, params = STATUS_EFFECTS[sid]
            rank = r["rank"]
            skills.append({
                "id": sid,
                "skill_item_id": item_id,
                "kind": "status",
                "slug": c["slug"],
                "name_zh": "%s Lv.%s" % (c["name_zh"], "MAX" if rank == 4 else rank),
                "name_ja": r["label_ja"],
                "name_en": r["label_en"],
                "official_random_draw_rate": None,
                "draw_rate": None,
                "required_alcohol": None,
                "rank_alcohol": None,
                "rank_alcohol_mode": "status_auto",
                "requires_unopened_glass": False,
                "hand_count_draw_decay": None,
                "is_special": True,
                "status_level": rank,
                "obtainable_from_drinks": [],
                "exclusive_from_drinks": [],
                "effect_classes": c["effect_classes"],
                "card_front_default": r["image"],
                "ranks": [{"lv": rank, "effect_type": etype, "params": params,
                           "desc_zh": clean(r["desc_zh"]), "image": r["image"]}],
                "notes": [],
            })

skills.sort(key=lambda s: s["id"])

# ---------------------------------------------------------------- 家规（20 条）
FAM_EFFECTS = {
    1: ("degree_x2", {"multiplier": 2,
                      "applies_to": ["drink_abv", "coin_income", "coin_cost", "fam_rule_tp"]}),
    2: ("degree_x3", {"multiplier": 3,
                      "applies_to": ["drink_abv", "coin_income", "coin_cost", "fam_rule_tp"],
                      "force_next_fam_rule_next_round": True}),
    3: ("add_water_bottle", {"bottle_id": 30, "abv": -3, "mix_count": 1}),
    4: ("add_hellspiritus_bottle", {"bottle_id": 40, "abv": 9, "mix_count": 1}),
    5: ("special_drink_rate_x2", {"multiplier": 2, "target": "special_drink"}),
    6: ("astaquila_bottle", {"bottle_id": 120, "her_drunk_multiplier": 0.5,
                             "bottle_abv_official": "her_halved_drunk", "pet_bottle_abv": 5,
                             "gate": {"her_drunk_ratio_min": 0.5}}),
    7: ("randomize_hand", {"scope": "player_skill_cards",
                           "exclude_card_ids": ["0101", "0102", "0103", "0104",
                                                "0201", "0202", "0203", "0204"]}),
    8: ("next_round_all_strong", {"min_abv": 5, "scope": "next_round_cups"}),
    9: ("card_requirement_plus", {"extra_requirement": 10, "official_extra_requirement": 20}),
    10: ("no_effect", {}),
    11: ("only_water_and_hellspiritus", {"bottle_ids": [30, 40], "mix_ratio": [0.6, 0.4]}),
    12: ("lock_card_type", {"usable_types": 1, "duration": "this_round"}),
    13: ("her_drink_reduces", {"her_gain_multiplier": -1}),
    14: ("overkill_only", {"overkill_extra": 10, "non_overkill_reset": "her_max - 6",
                           "reset_amount_official": 6}),
    15: ("random_card_to_dead_drunk", {"random_count": 1, "target_card": "baddrunk",
                                       "status_pool": ["0201", "0202", "0203", "0204"],
                                       "duration_turns": 2}),
    16: ("blind_shuffle_hand", {"face_down": True, "shuffle": True}),
    17: ("player_max_down", {"max_down": 10,
                             "condition": "player_glass_abv_lte_her_glass_abv"}),
    18: ("seal_random_cards", {"seal_random_count": 1, "duration": "this_round"}),
    19: ("trick_cost_coin", {"coin_per_card": 5,
                             "note": "官方只说「用卡需要消耗硬币」，未给数值；沿用现有 app.js 的 5"}),
}

FAM_DURATION = {
    1: "until_next_fam_rule", 2: "until_next_fam_rule", 3: "until_next_fam_rule",
    4: "until_next_fam_rule", 5: "until_next_fam_rule", 6: "until_next_fam_rule",
    7: "until_next_fam_rule", 8: "next_round", 9: "until_next_fam_rule",
    10: "until_next_fam_rule", 11: "until_next_fam_rule", 12: "this_round",
    13: "until_next_fam_rule", 14: "until_next_fam_rule", 15: "until_next_fam_rule",
    16: "until_next_fam_rule", 17: "until_next_fam_rule", 18: "this_round",
    19: "until_next_fam_rule",
}

# 出场池/权重（按 3 个桌宠难度档近似官方 L01→L04 的牌池扩张）
FAM_WEIGHTS = {
    "L1": {1: 20, 3: 35, 4: 25, 7: 20},
    "L2": {1: 15, 3: 15, 4: 10, 6: 10, 7: 10, 8: 8, 9: 8, 11: 5, 12: 8, 13: 9, 19: 8},
    "L3": {1: 12, 2: 8, 3: 10, 4: 10, 6: 8, 7: 8, 8: 8, 9: 10, 11: 5, 12: 8,
           13: 10, 14: 8, 15: 8, 17: 8, 19: 9},
}
# 官方「更改梵诡」费用（攻略+关卡数据口径，用于对照；桌宠按 levels.change_rule_cost）
FAM_OFFICIAL_CHANGE_COST = {
    1: 100, 2: 100, 3: 50, 4: 100, 6: 200, 7: 100, 8: 100, 9: 200, 11: 200,
    12: 200, 13: 200, 14: 300, 15: 200, 17: 300, 19: 200,
}
FAM_IN_GAME = {1: True, 2: True, 3: True, 4: True, 5: False, 6: True, 7: True, 8: True,
               9: True, 10: False, 11: True, 12: True, 13: True, 14: True, 15: True,
               16: False, 17: True, 18: False, 19: True}
FAM_EXCLUDE_REASON = {
    5: "官方 bIsEnabled=false（未启用）",
    10: "官方空壳：无名称/描述/效果（FamSkillID 10 = セリフ無し）",
    16: "官方 bIsEnabled=false（未启用；fam_rules.json 的 enabled 与关卡数据冲突，以 bIsEnabled=false 为准）",
    18: "数据完整但不出现在任何关卡牌池（无出场路径）",
}
FAM_APP_IMPLEMENTED = {1, 2, 3, 4, 6, 8, 9, 11, 12, 13, 14, 16, 17, 18, 19}

fam_rules = []
for rid in range(1, 20):
    r = fam_json_by_id.get(rid) or {}
    csv_row = fam_csv_by_id.get(rid) or {}
    etype, params = FAM_EFFECTS[rid]
    name_zh = clean(r.get("name_zh") or csv_row.get("name_zh") or "") or None
    name_ja = clean(r.get("name_ja") or csv_row.get("name_ja") or "") or None
    name_en = clean(r.get("name_en") or csv_row.get("name_en") or "") or None
    desc_zh = clean(r.get("desc_zh") or csv_row.get("desc_zh") or "") or None
    icon = r.get("icon") or (flow_rule_by_id.get(rid) or {}).get("icon") or "fam_rules/icon_unknown.png"
    weights = {lvl: FAM_WEIGHTS[lvl].get(rid, 0) for lvl in ("L1", "L2", "L3")}
    fam_rules.append({
        "id": rid,
        "data_asset": r.get("data_asset") or ("DA_FamSkillItem_%04d" % rid),
        "loc_key": r.get("loc_key") or ("SYS_01RUL_%02d" % rid),
        "name_zh": name_zh,
        "name_ja": name_ja,
        "name_en": name_en,
        "desc_zh": desc_zh,
        "category": csv_row.get("category") or r.get("category") or "",
        "official_effects": r.get("effects") or [],
        "effect_type": etype,
        "params": params,
        "duration": FAM_DURATION[rid],
        "duration_zh": {
            "until_next_fam_rule": "直到下次梵诡",
            "next_round": "下一回合",
            "this_round": "本回合",
        }[FAM_DURATION[rid]],
        "trigger": {
            "mechanism": "her_tp",
            "tp_threshold_field": "levels[].fam_rule_tp",
            "note": "官方=她每喝 3 杯；桌宠=她喝的酒累计 TP 达阈值（普通酒1/特殊酒2-3）",
            "weights_by_level": weights,
            "weight_note": "官方各关 Weight 未导出，按影响强度手工定权（相对权重，不必和为 100）",
        },
        "official_change_cost": FAM_OFFICIAL_CHANGE_COST.get(rid),
        "in_game": FAM_IN_GAME[rid],
        "exclude_reason": FAM_EXCLUDE_REASON.get(rid),
        "app_implemented_current": rid in FAM_APP_IMPLEMENTED,
        "icon": icon,
        "notes": [],
    })
    if rid == 9:
        fam_rules[-1]["notes"].append("官方 +20（度数刻度）；桌宠醉意上限只有 40/60/80，+20 会几乎废掉手牌，"
                                      "按 50% 近似缩为 +10。")
    if rid == 6:
        fam_rules[-1]["notes"].append("官方混入瓶「度数=她减半后的醉意」；评分刻度不同（醉意0-120 vs 度数1-9），"
                                      "桌宠近似为 5 度强酒，并在她醉意 ≥50% 上限时才进候选。")
    if rid == 14:
        fam_rules[-1]["notes"].append("官方 +10 / 恢复到上限-6 为度数刻度；桌宠沿用原始 +10（与现有 app.js 的 herThreshold=110 一致），"
                                      "恢复量 6 点按桌宠醉意直接使用。")
    if rid == 2:
        fam_rules[-1]["notes"].append("「下一回合触发梵诡」= 强制立刻重抽一条家规。")
    if rid == 1:
        fam_rules[-1]["notes"].append("TP 进度 ×2：本回合她喝酒的 TP 双倍累计（更快触发下一条家规）。")
    if rid == 15:
        fam_rules[-1]["notes"].append("生成 0201-0204 中的随机烂醉状态卡；官方未给具体等级，桌宠按玩家当前 rank 取。")

# fam_rules.csv 第 20 行 = 官方导出 NaN 占位（DA_FamSkillItem_Deck 的 SkillItemDeckDataAsset），
# 无名/无描述/无效果；收进表里保证「20 条全纳入」，但 in_game=false。
fam_rules.append({
    "id": 20,
    "data_asset": "DA_FamSkillItem_Deck",
    "loc_key": None,
    "name_zh": None,
    "name_ja": None,
    "name_en": None,
    "desc_zh": None,
    "category": "",
    "official_effects": [],
    "effect_type": "no_effect",
    "params": {},
    "duration": "until_next_fam_rule",
    "trigger": {"mechanism": "her_tp", "tp_threshold_field": "levels[].fam_rule_tp",
                "note": "占位行，不参与抽选", "weights_by_level": {"L1": 0, "L2": 0, "L3": 0}},
    "official_change_cost": None,
    "in_game": False,
    "exclude_reason": "官方导出 NaN 行 = 家规牌堆占位（SkillItemDeckDataAsset），无名称/描述/效果",
    "app_implemented_current": False,
    "icon": "fam_rules/icon_unknown.png",
    "notes": ["保留是为了说明「20 条」的计数口径：实际有内容的规则 19 条，其中 5/10/16/18 又因禁用/空壳/无出场路径不参与抽选。"],
})

# ---------------------------------------------------------------- 酒（12 支）
DRINK_SPECIAL_SKILL = {
    50: ["0008"], 60: ["0005"], 70: ["0009"], 80: ["0006"],
    90: ["0004"], 100: ["0010"], 110: ["0007"], 120: [],
}
DRINK_EXTRA_NOTES = {
    30: ["水：仅通过转化/家规/天堂地狱出现；ignore_per_glass=true → 不受度数倍率/状态卡修正，固定 -3 度。"],
    40: ["地狱生命之水：仅通过转化/家规/天堂地狱出现。"],
    120: ["阿斯塔龙舌兰：仅「阿斯塔龙舌兰」家规出现；follows_bartender=true（官方：醉意跟随她）。"
          "桌宠近似为 5 度强酒。"],
    80: ["官方导出 TP 字段为空；桌宠 tp_pet 按特殊酒 2 处理（简化，不改官方 tp 字段）。"],
}
drinks = []
for d in drinks_doc:
    cid = int(d["id"])
    raw = drink_csv_by_id[cid]
    alcohol = int(raw["alcohol"])
    tp = int(raw["tp"]) if raw["tp"] not in ("", None) else None
    special = str(raw["is_special"]).lower() == "true"
    pool = ["%04d" % int(tok.split("_")[-1]) for tok in (raw.get("skill_pool") or "").split()]
    gain = round(alcohol * 5)
    drinks.append({
        "id": cid,
        "data_asset": "DA_Drink_%04d" % (cid * 10 if cid < 100 else cid),
        "name_zh": d["zh"],
        "name_ja": d["ja"],
        "name_en": d["en"],
        "alcohol": alcohol,
        "tp": tp,
        "tp_pet": 2 if tp is None else tp,
        "is_special": special,
        "draw_only_by_transform": str(raw["draw_only_by_transform"]).lower() == "true",
        "ignore_per_glass": str(raw["ignore_per_glass"]).lower() == "true",
        "follows_bartender": str(raw["follows_bartender"]).lower() == "true",
        "skill_pool": pool,
        "pet_drawable_base_pool": cid in (10, 20, 50, 60, 70, 80, 90, 100, 110),
        "pet_drunk_at_gain_scale_1": gain,
        "icon_texture": raw.get("icon") or "",
        "image": "ui/drink_%d.png" % cid,
        "special_exclusive_skill": DRINK_SPECIAL_SKILL.get(cid, []),
        "notes": DRINK_EXTRA_NOTES.get(cid, []),
    })
drinks.sort(key=lambda x: x["id"])

# 官方酒转化规则（DrinkTransformRules；桌宠暂不实现，见 notes）
TRANSFORM_RULES = [
    {"source_drink": 10, "source_tier": "weak", "target_drink": 30, "chance_percent": 30,
     "requires_target_unlocked": True, "pet_implemented": False,
     "note": "官方转化；桌宠简化为「酒后水」家规直接混入水，不做逐杯转化"},
    {"source_drink": 10, "source_tier": "weak", "target_drink": 40, "chance_percent": 100,
     "requires_target_unlocked": True, "pet_implemented": False,
     "note": "官方转化（写的是 100%，但同源表另有一条 30% 规则，具体叠放顺序未导出）；桌宠不实现"},
]

# ---------------------------------------------------------------- 关卡（3 难度档）
BGM_TRACKS = {}


def bgm(title, threshold=0.0):
    m = music_by_title[title]
    BGM_TRACKS[title] = {"id": m["id"], "file": m["file"], "duration": m["duration"]}
    return {"title": title, "threshold_her_ratio": threshold}


levels = [
    {
        "id": "L1",
        "name_zh": "新手",
        "name_ja": "駆け出し",
        "name_en": "Rookie",
        "official_ref": {"levels": ["DA_GameLevel_01"],
                         "her_max_tiers": [6, 12, 18],
                         "reroll_base": 0,
                         "search_bgm": "bgm070",
                         "official_bgm_tiers": "0->bgm020-1; 7->bgm020-2; 14->bgm020-4"},
        "player_max": 40,
        "player_start_drunk": 0,
        "her_max": 46,
        "her_start_drunk": 0,
        "her_start_formula": "clamp(her_start_drunk + round(A.drunk * 0.15), 0, floor(her_max * 0.40))",
        "gain_scale": 0.6,
        "gain_note": "醉意增量 = round(度数 × 5 × 0.6) → 1度+3 / 5度+15 / 9度+27；水固定 -9",
        "reroll_cost": 2,
        "reroll_free_per_round": 1,
        "reroll_max_per_round": 3,
        "sober_cost": 8,
        "sober_amount": 16,
        "peek_cost": 2,
        "change_rule_cost": 4,
        "fam_rule_tp": 4,
        "fam_rule_pool": [1, 3, 4, 7],
        "rank_cap": 3,
        "her_greed": 0.6,
        "challenge_bonus": 0,
        "win_bonus": 5,
        "overkill_bonus": 5,
        "unlock": None,
        "unlock_hint": "初始开放",
        "target_rounds": [4, 8],
        "bgm": "PANDEMONIUM",
        "bgm_tiers": [bgm("WELCOME SHOT", 0.0), bgm("PANDEMONIUM", 0.50), bgm("DEMON'S SHOT", 0.85)],
        "bgm_win": bgm("GRACE"),
        "bgm_lose": bgm("BAD TRIP"),
        "bgm_draw": bgm("DELIRIUM"),
        "bgm_note": "官方 bgm020-1/2/4 未打包；按强度映射到现有 22 首 OST。阈值按她当前醉意 / her_max 分档。",
    },
    {
        "id": "L2",
        "name_zh": "常客",
        "name_ja": "常連",
        "name_en": "Regular",
        "official_ref": {"levels": ["DA_GameLevel_02", "DA_GameLevel_03"],
                         "her_max_tiers": [36, 42, 48, 66, 72, 78],
                         "reroll_base": 20,
                         "search_bgm": "bgm080/bgm090",
                         "official_bgm_tiers": "L02 0/14/27 -> bgm030-1/2/4; L03 0/21/41 -> bgm040-1/2/4"},
        "player_max": 60,
        "player_start_drunk": 0,
        "her_max": 80,
        "her_start_drunk": 5,
        "her_start_formula": "clamp(her_start_drunk + round(A.drunk * 0.15), 0, floor(her_max * 0.40))",
        "gain_scale": 0.8,
        "gain_note": "醉意增量 = round(度数 × 5 × 0.8) → 1度+4 / 5度+20 / 9度+36；水固定 -12",
        "reroll_cost": 3,
        "reroll_free_per_round": 1,
        "reroll_max_per_round": 3,
        "sober_cost": 10,
        "sober_amount": 16,
        "peek_cost": 2,
        "change_rule_cost": 5,
        "fam_rule_tp": 3,
        "fam_rule_pool": [1, 3, 4, 6, 7, 8, 9, 11, 12, 13, 19],
        "rank_cap": 4,
        "her_greed": 0.5,
        "challenge_bonus": 1,
        "win_bonus": 5,
        "overkill_bonus": 5,
        "unlock": {"requires_key": "KEY_SILVER"},
        "unlock_hint": "新手档累计 3 胜 → 白银之钥",
        "target_rounds": [4, 8],
        "bgm": "PANDEMONIUM",
        "bgm_tiers": [bgm("VICE", 0.0), bgm("BLACK MASS", 0.45), bgm("PANDEMONIUM", 0.80)],
        "bgm_win": bgm("RECKONING"),
        "bgm_lose": bgm("OMEN"),
        "bgm_draw": bgm("DELIRIUM"),
        "bgm_note": "官方 bgm030/040 未打包；按强度映射到现有 OST。",
    },
    {
        "id": "L3",
        "name_zh": "地狱",
        "name_ja": "地獄",
        "name_en": "Hell",
        "official_ref": {"levels": ["DA_GameLevel_04", "DA_GameLevel_05"],
                         "her_max_tiers": [108, 138, 168],
                         "reroll_base": 40,
                         "search_bgm": "bgm100/bgm140",
                         "official_bgm_tiers": "L04 0/27/54 -> bgm050-1/2/4"},
        "player_max": 80,
        "player_start_drunk": 0,
        "her_max": 125,
        "her_start_drunk": 10,
        "her_start_formula": "clamp(her_start_drunk + round(A.drunk * 0.15), 0, floor(her_max * 0.40))",
        "gain_scale": 1.0,
        "gain_note": "保留现有 app 的 度数×5 → 1度+5 / 5度+25 / 9度+45；水 -15",
        "reroll_cost": 4,
        "reroll_free_per_round": 1,
        "reroll_max_per_round": 3,
        "sober_cost": 12,
        "sober_amount": 20,
        "peek_cost": 2,
        "change_rule_cost": 6,
        "fam_rule_tp": 3,
        "fam_rule_pool": [1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14, 15, 17, 19],
        "rank_cap": 4,
        "her_greed": 0.5,
        "challenge_bonus": 2,
        "win_bonus": 5,
        "overkill_bonus": 5,
        "unlock": {"requires_key": "KEY_GOLD"},
        "unlock_hint": "常客档累计 3 胜 → 黄金之钥",
        "target_rounds": [4, 8],
        "bgm": "PANDEMONIUM",
        "bgm_tiers": [bgm("BACCHANAL", 0.0), bgm("DELIRIUM", 0.40), bgm("DEMON'S SHOT", 0.75)],
        "bgm_win": bgm("REVELATION"),
        "bgm_lose": bgm("DAMNATION"),
        "bgm_draw": bgm("DELIRIUM"),
        "bgm_note": "官方 bgm050/060 未打包；按强度映射到现有 OST。",
    },
]

# ---------------------------------------------------------------- 魂（12 个，从 54 个里挑）
SOUL_PET = {
    "SOULS_COMMON_BLESSED01": ("start_hand_and_requirement",
                               {"start_hand_delta": 1, "card_requirement_delta": -3}),
    "SOULS_COMMON_DRUNKARD01": ("player_max_delta", {"delta": 6}),
    "SOULS_COMMON_MISER01": ("coin_income_multiplier", {"multiplier": 2}),
    "SOULS_COMMON_REJECTION01": ("extra_free_reroll", {"free_rerolls_per_round_delta": 1}),
    "SOULS_COMMON_GLUTTONY05": ("drink_rate_boost", {"drink_id": 110, "rate_multiplier": 3}),
    "SOULS_UNIQUE_CHARITY01": ("player_max_delta", {"delta": 5}),
    "SOULS_UNIQUE_DAREKA02": ("card_rank_up", {"card_ids": ["0001", "0002", "0003"],
                                              "rank_delta": 1, "rank_cap_ignore": False}),
    "SOULS_UNIQUE_ENVY02": ("card_rank_up", {"card_ids": ["0010"], "rank_delta": 1}),
    "SOULS_UNIQUE_ICE01": ("player_max_and_free_reroll",
                           {"max_delta": 5, "free_rerolls_per_round_delta": 1}),
    "SOULS_UNIQUE_ICE02": ("player_max_and_free_reroll",
                           {"max_delta": 8, "free_rerolls_per_round_delta": 1}),
    "SOULS_SPECIAL_SILVER01": ("hand_limit_delta", {"delta": 1}),
    "SOULS_SPECIAL_GOLD01": ("hand_limit_delta", {"delta": 1}),
}
SOUL_UNLOCK = {
    "SOULS_UNIQUE_ICE01": {"requires": "losses_min", "value": 1},
    "SOULS_UNIQUE_ICE02": {"requires": "losses_min", "value": 2},
    "SOULS_SPECIAL_SILVER01": {"requires_key": "KEY_SILVER"},
    "SOULS_SPECIAL_GOLD01": {"requires_key": "KEY_GOLD"},
}
SOUL_NOTES = {
    "SOULS_COMMON_BLESSED01": "官方 -3 是度数刻度；桌宠卡牌需求直接比较醉意，按 -3 醉意使用。",
    "SOULS_UNIQUE_DAREKA02": "官方：查验/双杯/冷静按醉意解锁 Lv2；桌宠=下一场这 3 张卡 rank +1。",
    "SOULS_UNIQUE_ENVY02": "官方：重置一饮解锁 Lv2；桌宠=下一场 0010 rank +1。",
    "SOULS_UNIQUE_ICE02": "诅咒魂：便宜但需先输过 1 场才可购买（对应官方卫生间探索获得）。",
    "SOULS_SPECIAL_SILVER01": "官方无价格、引出一把钥匙；桌宠改为「拥有白银之钥后解锁」且手牌上限 +1。",
    "SOULS_SPECIAL_GOLD01": "官方无价格、引出一把钥匙；桌宠改为「拥有黄金之钥后解锁」且手牌上限 +1。",
}
souls = []
for sid, (etype, params) in SOUL_PET.items():
    raw = souls_by_id[sid]
    cost = int(raw["required_coin"]) if raw["required_coin"] not in ("", None) else 0
    souls.append({
        "id": sid,
        "name_zh": clean(raw["name_zh"]),
        "name_ja": clean(raw["name_ja"]),
        "name_en": clean(raw["name_en"]),
        "official_desc_zh": clean(raw["desc_zh"]),
        "cost": cost,
        "currency": "coin",
        "next_match_only": True,
        "effect_type": etype,
        "params": params,
        "unlock": SOUL_UNLOCK.get(sid),
        "notes": [SOUL_NOTES[sid]] if sid in SOUL_NOTES else [],
    })

# ---------------------------------------------------------------- 钥匙（3 件）
keys = [
    {
        "id": "KEY_SILVER",
        "data_asset": "DA_KeyItem_Silver",
        "official_key_item_id": "KEY_SILVER",
        "name_zh": "白银之钥",
        "name_ja": "白銀の鍵",
        "name_en": "Silver Key",
        "type": "key",
        "icon": "ui/key_silver.png",
        "official_source": "L01 胜利 3 场后墙镜吞银魂（DA_Soul_Special_Silver01）",
        "pet_unlock": {"condition": "level_L1_wins", "threshold": 3,
                       "hint": "新手档累计 3 胜（跨局累计），下一局开始时发放"},
        "grants": ["unlock_level:L2", "unlock_soul:SOULS_SPECIAL_SILVER01"],
        "achievement": "TROPHY_29",
        "consumed_on": "不消耗（收集品；进入 L3 时官方会没收，桌宠不没收）",
    },
    {
        "id": "KEY_GOLD",
        "data_asset": "DA_KeyItem_Gold",
        "official_key_item_id": "KEY_GOLD",
        "name_zh": "黄金之钥",
        "name_ja": "黄金の鍵",
        "name_en": "Golden Key",
        "type": "key",
        "icon": "ui/key_gold.png",
        "official_source": "L02 胜利 3 场后墙镜吞金魂（DA_Soul_Special_Gold01）",
        "pet_unlock": {"condition": "level_L2_wins", "threshold": 3,
                       "hint": "常客档累计 3 胜（跨局累计），下一局开始时发放"},
        "grants": ["unlock_level:L3", "unlock_soul:SOULS_SPECIAL_GOLD01"],
        "achievement": "TROPHY_30",
        "consumed_on": "不消耗（收集品）",
    },
    {
        "id": "KEY_GODDESS_FRAGMENT",
        "data_asset": "DA_KeyItem_GoddessFragment",
        "official_key_item_id": "KEY_GODDESS_FRAGMENT",
        "name_zh": "女神碎片",
        "name_ja": "女神の欠片",
        "name_en": "Goddess Fragment",
        "type": "key",
        "icon": "ui/key_goddess.png",
        "official_source": "喝过阿斯莫德杏仁酒→拿到呕吐之吻→该局用掉并赢（CS_Battle_Win 注释）",
        "pet_unlock": {"condition": "win_with_card_0009", "threshold": 1,
                       "hint": "单局使用呕吐之吻（0009）并获胜"},
        "grants": ["achievement:TROPHY_31", "true_ending_gate"],
        "achievement": "TROPHY_31",
        "consumed_on": "不消耗（收集品）",
    },
]

# ---------------------------------------------------------------- 硬币经济
coin = {
    "currency_zh": "地狱硬币",
    "start_default": 20,
    "start_source": "沿用现有 app：A.collection.coins（跨局保留）",
    "income_formula": (
        "per_round_income = round((base 1 + same_type 0/1 + special_drink 0/1 + challenge 0/1/2) "
        "× rule_coin_multiplier)；rule_coin_multiplier = 双倍2 / 三倍3 / 其它1。"
        "胜利 +5；超醉（她醉意 ≥ her_max+10）再 +5；平局照发 +5 后同一场重开。"
    ),
    "income_components": {
        "base": 1,
        "same_type_bonus": 1,
        "same_type_rule": "本回合 3 杯里最多的一档（度数<=1 / 度数>=5）≥2 张 → +1",
        "special_drink_bonus": 1,
        "special_drink_rule": "本回合 3 杯里出现任意特殊酒（is_special=true）→ +1（每回合最多 1 次）",
        "challenge_bonus_by_level": {"L1": 0, "L2": 1, "L3": 2},
        "win_bonus": 5,
        "overkill_bonus": 5,
        "draw_bonus": 5,
    },
    "costs": {
        "reroll": {"by_level": {"L1": 2, "L2": 3, "L3": 4},
                   "free_first_per_round": True,
                   "max_per_round": 3,
                   "rule_multiplier": {"double": 2, "triple": 3}},
        "sober": {"by_level": {"L1": 8, "L2": 10, "L3": 12},
                  "amount_by_level": {"L1": 16, "L2": 16, "L3": 20},
                  "rule_multiplier": {"double": 2, "triple": 3}},
        "peek": {"cost": 2, "hint": "看 1 杯真实度数；每回合最多 1 次"},
        "change_rule": {"by_level": {"L1": 4, "L2": 5, "L3": 6},
                        "official_range": "50-350（按关卡+规则）",
                        "scale_note": "官方 50-350 按 1/10 缩到 4-6；与桌宠硬币收入同刻度"},
        "discard_overflow_card": {"gain": 1, "hint": "手牌超上限弃最旧 +1（官方攻略口径，数据未证实数量）"},
    },
    "out_of_match_spend": {
        "soul_purchase": "按 souls[].cost（10/50；特殊魂免费但需要钥匙）",
        "note": "魂为下一场生效；官方魂价 50/10 原样保留",
    },
    "target_net_per_match": "+5 ~ +15",
    "bankruptcy_guard": "任何消费前先检查 coins >= cost；允许 0 硬币开局（穷光蛋成就 TROPHY_35 用）",
    "reserve_hint": {"L1": 8, "L2": 15, "L3": 25},
    "econ_note": "收入提升来自胜利/超醉；换酒/醒酒是主要消耗。5000 局/档模拟（见文档 §7）平均结算 33-35 枚、最低 0-3 枚，不出现负币；净收益 +13~+15，魂/钥匙是长期回收池。",
}

# ---------------------------------------------------------------- 成就提示（子集，24 条）
ACH_HINTS = {
    "TROPHY_01": ("完成第一次对决开局", "battles >= 1", "battles >= 1"),
    "TROPHY_02": ("赢下一场（让梵先吐）", "wins >= 1", "herPukes >= 1"),
    "TROPHY_03": ("对局中使用任意 1 张酒诡卡", "cardsUsed >= 1", "cardsUsed >= 1"),
    "TROPHY_04": ("对局中喝到「水」（drink 30）", "drinks[30] >= 1", "drinks[4]（现有映射疑误，应为 30）"),
    "TROPHY_05": ("蜡烛耗尽后再输一局（PERDITION）", "losses >= 3 且 playerPukes >= 1（无蜡烛系统的近似）", "wins >= 1（现有映射与官方不符）"),
    "TROPHY_06": ("L3 起以超醉赢并进她房间累计 3 次", "overkillWins >= 3", "playerDrunkMax >= 50（近似）"),
    "TROPHY_07": ("双钥匙 + 受诅咒之魂 <3 时选「想开门」", "keys 含 KEY_SILVER+KEY_GOLD 且 cursedSouls < 3", "losses >= 1（近似）"),
    "TROPHY_10": ("单场把「冷静」用满 3 次（SELF-POLLUTION）", "skills_used_this_match['0003'] >= 3", "playerPukes >= 1（近似）"),
    "TROPHY_13": ("三钥匙齐 + 地狱档 3 胜 + 封闭地狱", "keys 含 3 件 且 level_L3_wins >= 3", "endings >= 3"),
    "TROPHY_15": ("喝到路西法苦艾酒（drink 50）", "drinks[50] >= 1", "DRINK_ACH 名称匹配"),
    "TROPHY_16": ("喝到玛门君度（drink 90）", "drinks[90] >= 1", "DRINK_ACH 名称匹配"),
    "TROPHY_17": ("喝到阿斯莫德杏仁酒（drink 70）", "drinks[70] >= 1", "DRINK_ACH 名称匹配"),
    "TROPHY_18": ("喝到利维坦阿夸维特（drink 100）", "drinks[100] >= 1", "DRINK_ACH 名称匹配"),
    "TROPHY_19": ("喝到别西卜波本（drink 110）", "drinks[110] >= 1", "DRINK_ACH 名称匹配"),
    "TROPHY_20": ("喝到撒旦伏特加（drink 80）", "drinks[80] >= 1", "DRINK_ACH 名称匹配"),
    "TROPHY_21": ("喝到贝尔芬格蜂蜜酒（drink 60）", "drinks[60] >= 1", "DRINK_ACH 名称匹配"),
    "TROPHY_22": ("喝到地狱生命之水（drink 40）", "drinks[40] >= 1", "DRINK_ACH 名称匹配"),
    "TROPHY_23": ("喝到阿斯塔龙舌兰（drink 120）", "drinks[120] >= 1", "DRINK_ACH 名称匹配"),
    "TROPHY_25": ("梵诡「宿醉」出现", "fam_rules_seen[15] >= 1", "playerDrunkMax >= 100"),
    "TROPHY_26": ("拿到并使用「呕吐之吻」（0009）", "skills_used['0009'] >= 1", "playerPukes >= 2（近似）"),
    "TROPHY_27": ("L3 起以超醉方式赢一场", "overkillWins >= 1", "battles >= 5（近似）"),
    "TROPHY_28": ("单杯度数顶到 99 以上（恶魔的祝福叠乘）", "max_single_glass_degree >= 99", "rounds >= 20（近似）"),
    "TROPHY_29": ("白银之钥", "keys 含 KEY_SILVER", "wins >= 5（近似）"),
    "TROPHY_30": ("黄金之钥", "keys 含 KEY_GOLD", "wins >= 10（近似）"),
    "TROPHY_31": ("女神碎片", "keys 含 KEY_GODDESS_FRAGMENT", "wins >= 15（近似）"),
    "TROPHY_35": ("硬币余额花到 0", "coins == 0（任意时刻）", "spent >= 20（近似）"),
}
achievements_hints = {}
for tid, (official, pet_hint, existing) in ACH_HINTS.items():
    a = ach_by_id.get(tid, {})
    achievements_hints[tid] = {
        "name_zh": a.get("name_zh"),
        "name_en": a.get("name_en"),
        "official_condition_zh": official,
        "pet_hint": pet_hint,
        "existing_app_cond": existing,
        "status_fields": ["collection.battles", "collection.wins", "collection.losses",
                          "collection.rounds", "collection.cardsUsed", "collection.drinks",
                          "collection.playerPukes", "collection.herPukes",
                          "collection.playerDrunkMax", "collection.maxCoins",
                          "collection.spent", "collection.endings"],
    }

# ---------------------------------------------------------------- effect_types 枚举
effect_types = {
    "check_glass": "查验：查看 1 杯真实度数（可选额外随机查验）",
    "drink_two_glasses": "选两杯饮用（可附概率减半本次醉意）",
    "reduce_own_drunk_and_max": "自身醉意 -N、本场醉意上限 -N（可触发自灭）",
    "multiply_glass_degree": "指定 1 杯度数 ×N（可叠乘）",
    "her_drinks_two": "她喝两杯（附成功率）",
    "break_glass_and_skip": "砸碎 1 杯并跳过玩家本回合饮用（近似「免疫」本回合伤害）",
    "draw_status_by_glass_count": "按本场饮用杯数抽等量状态卡",
    "coinflip_glass_change": "抛硬币把 1 杯变水 / 地狱生命之水",
    "transfer_delta_and_clear": "把本回合醉意转给她并在下次抽牌后清空手牌",
    "randomize_hand": "手牌全部随机（可附带抽牌率）",
    "status_alcohol_offset": "状态卡：命中时每杯醉意偏移（恶魔之肝 -5~-20 / 烂醉 +5~+20），2 回合消失",
    "degree_x2": "家规：度数/硬币收支/梵诡 TP ×2",
    "degree_x3": "家规：度数/硬币收支/梵诡 TP ×3，并强制下回合梵诡",
    "add_water_bottle": "家规：候选混入水（-3 度）",
    "add_hellspiritus_bottle": "家规：候选混入地狱生命之水（9 度）",
    "special_drink_rate_x2": "家规：特殊酒出现率 ×2（官方未启用）",
    "astaquila_bottle": "家规：她醉意减半 + 混入阿斯塔龙舌兰",
    "randomize_hand_rule": "家规：手牌随机（同 randomize_hand，不含状态卡）",
    "next_round_all_strong": "家规：下回合候选只剩 5 度以上",
    "card_requirement_plus": "家规：酒诡卡需求醉意 +N",
    "only_water_and_hellspiritus": "家规：候选只剩水和地狱生命之水",
    "lock_card_type": "家规：本回合只能用 1 种随机卡",
    "her_drink_reduces": "家规：她喝酒反而降醉意",
    "overkill_only": "家规：她只能被超醉（上限+10）打倒",
    "random_card_to_dead_drunk": "家规：随机手牌变烂醉",
    "blind_shuffle_hand": "家规：手牌翻面随机（官方未启用）",
    "player_max_down": "家规：不喝比她烈的酒则玩家上限 -10",
    "seal_random_cards": "家规：随机封 1 张手牌（官方无出场路径）",
    "trick_cost_coin": "家规：用卡消耗硬币",
    "no_effect": "家规：空壳占位（官方无效果）",
}

# ---------------------------------------------------------------- notes
notes = {
    "scope": "只做数据/文档：本文件与 research/assets/12_对决数值与技能平衡.md 是产物；未改 app/renderer/app.js 与任何已有素材。",
    "official_priority": "官方数据优先；官方没写的字段不编具体官方值，全部标注「简化/近似」。",
    "level_mapping": "官方 5 关（L01-L05）压成 3 档：L1=新手（L01 牌池/低上限）、L2=常客（L02+L03）、L3=地狱（L04；99 场模式不进桌宠）。",
    "gain_scale": "为把一局压到 4–8 回合，按档位缩放「度数→醉意」：0.6/0.8/1.0（水固定 -9/-12/-15）。这是桌宠调参，不是官方数值。",
    "her_ai": "她只从玩家选剩的 2 杯里选；her_greed=玩家醉意≥70%上限时选高度酒的概率（病娇/嘴馋），其余按 her_drunk/her_max 比例自保。",
    "tp": "TP 是梵诡触发进度（官方推测，未命名）：她每喝一杯累计该杯 tp；普通酒 1、特殊酒 2-3；达 levels[].fam_rule_tp 触发一条家规。官方等价口径=每 3 杯。",
    "rule_pool": "官方每关规则牌池/Weight 未导出；15 条实际出场规则由关卡数据确认，桌宠按 L01→L04 扩张顺序近似分组，权重手工设定。",
    "rule_excluded": "家规 5（炼狱七宗罪）/16（障眼洗牌）官方 bIsEnabled=false；10 为空壳；18（禁止）不在任何关卡牌池 → 4 条 in_game=false，不参与抽选。",
    "skill_count": "18 = 10 张玩家酒诡卡（0001-0010，每张 4 档）+ 8 张状态卡（0101-0104 恶魔之肝、0201-0204 烂醉）。状态卡不可抽、不可主动使用。",
    "status_scale": "状态卡/规则里的「度数偏移」按官方 ×5 换算成桌宠醉意（-1 度 → -5 醉意）；醉意上限/超醉等相对常量不放大。",
    "overkill": "超醉 = 胜利时 her_drunk >= her_max + 10（沿用现有 app herThreshold=110 的思路）；非超醉撞线按官方先判胜利（桌宠不做上限-6回退，简化）。",
    "draw": "同回合双方都倒 = 平局：照发硬币（同胜利式），同一场从第 1 回合重开（官方 CS_Battle_Draw 口径）。",
    "round_cap": "桌宠新增 8 回合封顶：仍未分胜负时比较 drunk/上限，比例高者判负（先倒）；比例相同=平局。",
    "rank_rule": "rank = 当前玩家醉意达到的 rank_alcohol 最高档；0009 用 offset_from_player_max（阈值=玩家上限+rank_alcohol[i]）；levels[].rank_cap 是桌宠难度封顶（官方无此限制）。",
    "rank_cap": "新手 Lv3 封顶、常客/地狱 Lv4，避免低上限档位 Lv4 波动过大。",
    "hand": "手牌上限 3（沿用现有 app）；开局 1 张，每喝 1 杯抽 1 张（官方）；特殊酒保证给专属卡；超出弃最旧。",
    "skills_unimplementable": "18 张全部可在桌宠实现；唯一「只影响演出」的是 0008 的 4 档旋转速度（params.rotate_speed_percent）。",
    "assets_voice": "本表不内嵌任何 voice/action 引用，避免引用不存在资产；需要的语音/动作从 battle_flow.json + fam_rules.json 取（已由 09 报告校验 PASS）。",
    "assets_icons": "家规图标官方只导出 9 个（01/02/03/05/06/08/09/10 + icon_unknown）；其余规则 icon=fam_rules/icon_unknown.png。",
    "assets_cards": "18 张技能卡面全部存在：玩家卡 cards/card_01_front.jpg~card_10_rank4.jpg；状态卡 cards/card_11_*（恶魔之肝）/card_12_*（烂醉）。",
    "assets_drinks": "酒图在 app/assets/ui/drink_10.png ~ drink_120.png（12 张全存在）。",
    "assets_keys": "钥匙图 ui/key_silver.png / key_gold.png / key_goddess.png 均存在。",
    "assets_bgm": "官方 bgm020~bgm210 未打包；本表只映射到 app/assets/music.json 现有 22 首 OST 标题，代码用 title 查 id/file。",
    "achievements": "只给 24 条近似映射；官方 35 条中需要探索/剧情/多结局的（08/09/11/12/14/24/32/33/34 等）桌宠无法完整复刻，未列入。",
    "souls": "54 个魂里挑 12 个可实现的；官方价格 50/10 原样保留；黄金/白银之魂官方无价（由钥匙引出）→ 桌宠改为钥匙解锁 + 手牌上限 +1。",
    "economy": "硬币公式按官方 UI 组件（基础点数/同类/特殊酒/挑战加成/超醉/平局）简化；具体数值官方在蓝图里（导出不可见）→ 数值是桌宠自定。",
}

# ---------------------------------------------------------------- 校验
validation = {"asset_checks": {}, "missing_assets": [], "counts": {}}
_checked = {}


def check(rel_path, root, kind):
    full = os.path.join(root, rel_path)
    st = _checked.setdefault(kind, {"checked": 0, "unique": set(), "missing": []})
    if rel_path in st["unique"]:
        return True
    st["unique"].add(rel_path)
    st["checked"] += 1
    if not os.path.isfile(full):
        st["missing"].append(rel_path)
        validation["missing_assets"].append({"path": rel_path, "root": os.path.relpath(root, ROOT).replace("\\", "/"), "kind": kind})
        return False
    return True


for s in skills:
    for cr in s["ranks"]:
        check(cr["image"], M3, "card")
for r in fam_rules:
    check(r["icon"], M3, "fam_rule_icon")
for d in drinks:
    check(d["image"], APP, "drink")
for k in keys:
    check(k["icon"], M3, "key_icon")
for lv in levels:
    for t in lv["bgm_tiers"] + [lv["bgm_win"], lv["bgm_lose"], lv["bgm_draw"]]:
        if t["title"] not in music_by_title:
            validation["missing_assets"].append({"path": t["title"], "kind": "music"})
for title, meta in BGM_TRACKS.items():
    check(meta["file"], APP, "music")
for kind, st in _checked.items():
    validation["asset_checks"][kind] = {"checked": st["checked"], "missing": st["missing"]}
    del st["unique"]
validation["all_assets_exist"] = len(validation["missing_assets"]) == 0

validation["counts"] = {
    "skills_total": len(skills),
    "skills_player": sum(1 for s in skills if s["kind"] == "player"),
    "skills_status": sum(1 for s in skills if s["kind"] == "status"),
    "skill_ranks_total": sum(len(s["ranks"]) for s in skills),
    "fam_rules_total": len(fam_rules),
    "fam_rules_in_game": sum(1 for r in fam_rules if r["in_game"]),
    "fam_rules_excluded": sum(1 for r in fam_rules if not r["in_game"]),
    "drinks_total": len(drinks),
    "souls_total": len(souls),
    "keys_total": len(keys),
    "levels_total": len(levels),
    "achievements_hints": len(achievements_hints),
}

doc = {
    "version": 1,
    "kind": "m3_battle_balance",
    "generated_by": "tools/pipeline/build_battle_balance.py",
    "date": "2026-12-12",
    "name_zh": "M3 酒桌对决 · 桌宠版数值/技能/平衡表",
    "asset_roots": {
        "m3": "app/assets/m3",
        "app_assets": "app/assets",
        "card_back_fallback": "cards/card_back.png",
        "fam_rule_icon_fallback": "fam_rules/icon_unknown.png",
        "card_path_base": "app/assets/m3/",
        "drink_path_base": "app/assets/",
        "key_path_base": "app/assets/m3/",
        "music_path_base": "app/assets/",
    },
    "sources": {
        "official": "export/FemmeSoule/asset_map/（drinking_rules_full.md / skills*.csv / fam_rules.csv / drinks.csv / levels_bgm.csv / souls.csv / key_items.csv / trick_scripts.csv）",
        "app_assets": "app/assets/m3/cards.json / battle_flow.json / fam_rules.json / achievements.json；app/assets/drinks.json / music.json",
        "research": "research/assets/M3_玩法规则考据.md（攻略口径对照）",
        "verification": "tools/pipeline/check_battle_flow.py（语音/动作/BGM/规则引用）",
    },
    "global": {
        "drunk_scale": "0..player_max / 0..her_max（沿用现有 app 的 0-100 醉意手感）",
        "drunk_gain_formula": (
            "if drink.ignore_per_glass: gain = round(drink.alcohol * 5 * level.gain_scale);"
            "else: gain = round(drink.alcohol * 5 * level.gain_scale * degree_multiplier) + status_offset;"
            "degree_multiplier = 双倍2/三倍3/其它1；status_offset 来自恶魔之肝/烂醉状态卡（不乘 gain_scale）。"
        ),
        "player_bust": "player_drunk >= level.player_max",
        "her_bust": "her_drunk >= level.her_max",
        "overkill": "win 且 her_drunk >= level.her_max + 10",
        "draw_condition": "同一回合双方都倒",
        "round_cap": 8,
        "round_cap_rule": "第 8 回合结束仍未分：ratio = drunk / 上限，ratio 高者判负（先倒）；相等=平局",
        "hand": {"limit": 3, "start": 1, "draw_per_glass": 1,
                 "special_drink_guaranteed_exclusive": True, "overflow": "弃最旧 +1 硬币（攻略口径）"},
        "draw_pool": {
            "base_drink_ids": [10, 20, 30, 40],
            "base_skill_weights": {"0001": 70, "0002": 20, "0003": 10},
            "note": "普通酒按官方 AdditionalSkills 权重；特殊酒给专属卡；水和地狱生命之水只经家规/天堂地狱出现。",
        },
        "cup_pattern_weights": [
            {"strong": 1, "weak": 2, "weight": 45},
            {"strong": 2, "weak": 1, "weight": 45},
            {"strong": 0, "weak": 3, "weight": 5},
            {"strong": 3, "weak": 0, "weight": 5},
        ],
        "strong_definition": "alcohol >= 5（含 9 度地狱生命之水）；weak = alcohol <= 1；强/弱池里的酒见 drinks[].pet_drawable_base_pool",
        "transform_rules": TRANSFORM_RULES,
    },
    "levels": levels,
    "bgm_tracks": BGM_TRACKS,
    "drinks": drinks,
    "skills": skills,
    "fam_rules": fam_rules,
    "souls": souls,
    "keys": keys,
    "coin": coin,
    "achievements_hints": achievements_hints,
    "effect_types": effect_types,
    "notes": notes,
    "validation": validation,
}

# 写文件
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=0)
    f.write("\n")

size = os.path.getsize(OUT)
print("written:", os.path.relpath(OUT, ROOT), size, "bytes")
print("counts:", json.dumps(validation["counts"], ensure_ascii=False))
if validation["missing_assets"]:
    print("MISSING ASSETS:", json.dumps(validation["missing_assets"], ensure_ascii=False, indent=1))
    sys.exit(1)
if size >= 100 * 1024:
    print("ERROR: JSON >= 100KB")
    sys.exit(2)
print("OK: size < 100KB, assets all exist")
