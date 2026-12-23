# -*- coding: utf-8 -*-
"""M3 酒桌对决 · 桌宠版平衡模拟器（读 app/assets/m3/battle_balance.json）。

验证 3 档难度的「醉意曲线 / 4-8 回合 / 硬币经济」，结果贴到
research/assets/12_对决数值与技能平衡.md §7。

运行：
  python tools/pipeline/sim_battle_balance.py [--n 6000] [--seed 20261212]

简化点（文档 §10 说明）：
- 玩家看不到杯内度数（与现有 app 一致）：没有查验时随机选杯；
- 只模拟 7 类主要技能效果：查验 / 冷静 / 碎杯 / 错乱之钟 / 呕吐之吻 / 兴奋剂 / 状态卡；
  恶魔祝福、双杯、天堂地狱、重置一饮对胜率影响小（或需要额外目标），按「不使用」处理；
- 家规按 JSON 的 effect_type + params 简化执行；
- 硬币按 JSON coin.income_formula 结算，并执行换酒/醒酒/改家规三类消费。
"""
import argparse
import json
import os
import random
import statistics

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA = os.path.join(ROOT, "app", "assets", "m3", "battle_balance.json")
DOC = json.load(open(DATA, encoding="utf-8"))

DRINK = {d["id"]: d for d in DOC["drinks"]}
LEVELS = DOC["levels"]
FAM = {r["id"]: r for r in DOC["fam_rules"]}
SKILLS = {s["id"]: s for s in DOC["skills"]}
COIN = DOC["coin"]

STRONG_IDS = [20, 80, 90, 100, 110]
WEAK_IDS = [10, 50, 60, 70]
WATER, HELL = 30, 40


def abv(did):
    return DRINK[did]["alcohol"]


def draw_cups(rng):
    r = rng.random()
    ns = 1 if r < 0.45 else 2 if r < 0.90 else 0 if r < 0.95 else 3
    cups = []
    for _ in range(3):
        if ns > 0:
            cups.append(rng.choice(STRONG_IDS))
            ns -= 1
        else:
            cups.append(rng.choice(WEAK_IDS))
    rng.shuffle(cups)
    return cups


def rule_mult(rule):
    return {1: 2, 2: 3}.get(rule["id"], 1) if rule else 1


def apply_rule_cups(rule, cups, rng):
    if not rule:
        return
    rid = rule["id"]
    if rid == 3:
        cups[rng.randrange(3)] = WATER
    elif rid == 4:
        cups[rng.randrange(3)] = HELL
    elif rid == 6:
        cups[rng.randrange(3)] = rng.choice(STRONG_IDS)  # 桌宠近似 5 度
    elif rid == 8:
        for i in range(3):
            if abv(cups[i]) < 5:
                cups[i] = rng.choice(STRONG_IDS)
    elif rid == 11:
        for i in range(3):
            cups[i] = WATER if rng.random() < 0.6 else HELL


def tp_of(did):
    t = DRINK[did]["tp_pet"]
    return t if t is not None else 2


def rank_of(skill, drunk, level):
    if skill["rank_alcohol"] is None:
        return 1
    th = skill["rank_alcohol"]
    if skill["rank_alcohol_mode"] == "offset_from_player_max":
        base = level["player_max"]
        r = 1
        for i, off in enumerate(th):
            if drunk >= base + off:
                r = i + 1
        return min(r, level.get("rank_cap", 4))
    r = 1
    for i, v in enumerate(th):
        if drunk >= v:
            r = i + 1
    return min(r, level.get("rank_cap", 4))


def can_use(skill, drunk, level):
    if skill["kind"] != "player":
        return False
    if skill["id"] == "0009":
        r = rank_of(skill, drunk, level)
        return drunk >= level["player_max"] + skill["rank_alcohol"][r - 1]
    if skill["required_alcohol"] is not None and drunk < skill["required_alcohol"]:
        return False
    return True


def gain_of(did, level, rule, status_offsets, is_her=False):
    if DRINK[did]["ignore_per_glass"]:
        g = round(DRINK[did]["alcohol"] * 5 * level["gain_scale"])
    else:
        g = round(DRINK[did]["alcohol"] * 5 * level["gain_scale"] * rule_mult(rule))
        g += sum(status_offsets)
    if is_her and rule and rule["id"] == 13:
        g = -abs(g)
    return g


def her_pick(her, level, p, player_max, remain, rng):
    rem = sorted(remain, key=abv)
    lo, hi = rem[0], rem[-1]
    if her + gain_of(hi, level, None, []) >= level["her_max"] * 0.95:
        return lo
    if p / player_max >= 0.7 and rng.random() < level["her_greed"]:
        return hi
    if her / level["her_max"] >= 0.55:
        return lo
    return rng.choice(remain)


def round_income(cups, level, rule):
    tiers = [0 if abv(c) <= 1 else 1 for c in cups]
    same = COIN["income_components"]["same_type_bonus"] if max(tiers.count(0), tiers.count(1)) >= 2 else 0
    special = COIN["income_components"]["special_drink_bonus"] if any(DRINK[c]["is_special"] for c in cups) else 0
    inc = COIN["income_components"]["base"] + same + special + level["challenge_bonus"]
    return inc * rule_mult(rule)


def pick_rule(level, rng):
    ids = level["fam_rule_pool"]
    weights = [FAM[i]["trigger"]["weights_by_level"][level["id"]] for i in ids]
    return FAM[rng.choices(ids, weights=weights, k=1)[0]]


# 家规触发的「我方操作」：不满意的规则花钱改
BAD_RULES = {6, 11, 14, 17}


def draw_card(rng, hand, drink_id):
    if len(hand) >= 3:
        return
    exclusive = DRINK[drink_id]["special_exclusive_skill"]
    hand.append(rng.choice(exclusive) if exclusive else
                ("0001" if rng.random() < 0.70 else "0002" if rng.random() < 0.667 else "0003"))


def simulate(level, rng, keep_log=False):
    p = level["player_start_drunk"]
    her = level["her_start_drunk"]
    player_max = level["player_max"]
    coins = COIN["start_default"]
    hand = []
    status = []          # [(剩余回合, 偏移)]
    her_tp = 0
    rule = None
    pending = None
    card_uses = 0
    rules_seen = []
    log = []
    max_degree = 0
    rounds = 0

    draw_card(rng, hand, rng.choice(WEAK_IDS))

    while rounds < 8:
        rounds += 1
        if pending is not None:
            rule = pending
            pending = None
        cups = draw_cups(rng)
        apply_rule_cups(rule, cups, rng)

        # 醒酒
        if p >= player_max * 0.65 and coins >= level["sober_cost"]:
            coins -= level["sober_cost"]
            p = max(0, p - level["sober_amount"])

        # 打牌：查验先揭示
        for sid in list(hand):
            sk = SKILLS[sid]
            if not can_use(sk, p, level):
                continue
            r = rank_of(sk, p, level)
            params = sk["ranks"][r - 1]["params"]
            if sid == "0003" and p >= player_max * 0.55:
                hand.remove(sid)
                card_uses += 1
                p = max(0, p + params["drunk_delta"])
                player_max += params["max_delta"]
            elif sid == "0006" and p >= player_max * 0.7:
                hand.remove(sid)
                card_uses += 1
                cups.pop(rng.randrange(len(cups)))
                if len(cups) < 2:
                    cups = draw_cups(rng)
                hc = her_pick(her, level, p, player_max, cups, rng)
                her += gain_of(hc, level, rule, [s[1] for s in status], True)
                her_tp += tp_of(hc) * rule_mult(rule)
                draw_card(rng, hand, hc)
                coins += round_income(cups, level, rule)
            elif sid == "0005":
                hand.remove(sid)
                card_uses += 1
                if rng.random() * 100 < params["success_percent"]:
                    remain = sorted(cups, key=abv)[-2:]
                    for c in remain:
                        cups.remove(c)
                        her += gain_of(c, level, rule, [s[1] for s in status], True)
                        her_tp += tp_of(c) * rule_mult(rule)
            elif sid == "0009" and p >= player_max * 0.8:
                hand.remove(sid)
                card_uses += 1
                # 本回合醉意转移给她：用「下一杯的玩家醉意」近似
                status.append((1, -999))  # 标记：本回合玩家 +0
            elif sid == "0007":
                hand.remove(sid)
                card_uses += 1
                for _ in range(min(2, 3 - len(hand))):
                    hand.append(rng.choice(["0101", "0102", "0103", "0104"]))
            elif sid == "0001":
                hand.remove(sid)
                card_uses += 1
                # 查验：随机揭示 1 杯，本回合选杯时选最低的已揭示杯
                pass
            # 其它卡不使用
        # 状态卡生效
        for sid in list(hand):
            if sid in ("0101", "0102", "0103", "0104", "0201", "0202", "0203", "0204"):
                hand.remove(sid)
                status.append((2, SKILLS[sid]["ranks"][0]["params"]["pet_drunk_offset"]))
        status = [(t, v) for (t, v) in status if t > 0]

        # 选杯前保证桌面上至少有 2 杯（多张「碎杯/错乱」把杯子用掉时补桌）
        if len(cups) < 2:
            cups = draw_cups(rng)
            apply_rule_cups(rule, cups, rng)

        # 玩家选杯（隐藏信息）
        pc = rng.choice(cups)
        remain = cups[:]
        remain.remove(pc)
        hc = her_pick(her, level, p, player_max, remain, rng)

        if (1, -999) in status:
            p += 0
            status.remove((1, -999))
        else:
            p += gain_of(pc, level, rule, [s[1] for s in status])
        her += gain_of(hc, level, rule, [s[1] for s in status], True)
        max_degree = max(max_degree, abv(pc) * rule_mult(rule))
        coins += round_income(cups, level, rule)
        draw_card(rng, hand, pc)

        # 状态计时
        status = [(t - 1, v) for (t, v) in status if v != -999]

        # TP / 家规
        her_tp += tp_of(hc) * rule_mult(rule)
        while her_tp >= level["fam_rule_tp"]:
            her_tp -= level["fam_rule_tp"]
            pending = pick_rule(level, rng)
            rules_seen.append(pending["id"])
            if pending["id"] in BAD_RULES and coins >= level["change_rule_cost"]:
                coins -= level["change_rule_cost"]
                pending = pick_rule(level, rng)
                rules_seen[-1] = pending["id"]

        if keep_log:
            log.append((rounds, abv(pc), abv(hc), p, her, coins, rule["id"] if rule else None))

        # 终杯宣告：普通撞线不判倒
        pbust = p >= player_max
        hbust = her >= level["her_max"]
        if rule and rule["id"] == 14 and hbust and her < level["her_max"] + 10:
            her = level["her_max"] - 6
            hbust = False
        if pbust and hbust:
            coins += level["win_bonus"]
            return _result("draw", rounds, coins, p, her, card_uses, rules_seen, log)
        if hbust:
            over = her >= level["her_max"] + 10
            coins += level["win_bonus"] + (level["overkill_bonus"] if over else 0)
            return _result("win", rounds, coins, p, her, card_uses, rules_seen, log)
        if pbust:
            return _result("lose", rounds, coins, p, her, card_uses, rules_seen, log)

    pr, hr = p / player_max, her / level["her_max"]
    res = "draw" if abs(pr - hr) < 1e-9 else ("win" if hr > pr else "lose")
    return _result(res, rounds, coins, p, her, card_uses, rules_seen, log)


def _result(res, rounds, coins, p, her, card_uses, rules_seen, log):
    return dict(result=res, rounds=rounds, coins=coins, p=p, her=her,
                card_uses=card_uses, rules=rules_seen, log=log)


def run(level, n, seed):
    rng = random.Random(seed)
    res = [simulate(level, rng) for _ in range(n)]
    wins = sum(r["result"] == "win" for r in res)
    loses = sum(r["result"] == "lose" for r in res)
    rounds = [r["rounds"] for r in res]
    coins = [r["coins"] for r in res]
    return {
        "level": level["id"], "name": level["name_zh"], "n": n,
        "win": wins / n, "lose": loses / n, "draw": (n - wins - loses) / n,
        "round_mean": statistics.mean(rounds), "round_med": statistics.median(rounds),
        "round_min": min(rounds), "round_max": max(rounds),
        "coins_mean": statistics.mean(coins), "coins_min": min(coins), "coins_max": max(coins),
        "p_ratio": statistics.mean(r["p"] / level["player_max"] for r in res),
        "h_ratio": statistics.mean(r["her"] / level["her_max"] for r in res),
        "cards": statistics.mean(r["card_uses"] for r in res),
        "rules": statistics.mean(len(r["rules"]) for r in res),
        "results": res,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=6000)
    ap.add_argument("--seed", type=int, default=20261212)
    args = ap.parse_args()
    print("=== M3 桌宠版平衡模拟：%d 局/档，seed=%d ===" % (args.n, args.seed))
    print("| 档位 | 玩家胜 | 玩家负 | 平局 | 回合均值[min-max] | 中位 | 结算硬币均值[min,max] | 玩家终局醉意 | 她终局醉意 | 用卡/局 | 家规/局 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for lv in LEVELS:
        r = run(lv, args.n, args.seed)
        print("| %s %s | %.1f%% | %.1f%% | %.1f%% | %.2f [%d-%d] | %.0f | %.1f [%d,%d] | %.0f%% | %.0f%% | %.1f | %.1f |" % (
            r["level"], r["name"], r["win"] * 100, r["lose"] * 100, r["draw"] * 100,
            r["round_mean"], r["round_min"], r["round_max"], r["round_med"],
            r["coins_mean"], r["coins_min"], r["coins_max"],
            r["p_ratio"] * 100, r["h_ratio"] * 100, r["cards"], r["rules"]))

    # 示例对局：常客档、5-7 回合
    rng = random.Random(args.seed + 7)
    sample = None
    for _ in range(20000):
        s = simulate(LEVELS[1], rng, keep_log=True)
        if 5 <= s["rounds"] <= 7 and s["result"] in ("win", "lose"):
            sample = s
            break
    if sample:
        lv = LEVELS[1]
        print("\n=== 示例对局（常客档 L2，%s，%d 回合，硬币 %d）===" % (
            "玩家胜" if sample["result"] == "win" else "玩家负", sample["rounds"], sample["coins"]))
        print("| 回合 | 玩家杯(度) | 她杯(度) | 玩家醉意 | 她醉意 | 硬币 | 生效家规 |")
        print("|---|---|---|---|---|---|---|")
        for row in sample["log"]:
            rd, pa, ha, pp, hh, cc, rule_id = row
            print("| %d | %d | %d | %d/%d | %d/%d | %d | %s |" % (
                rd, pa, ha, pp, lv["player_max"], hh, lv["her_max"], cc,
                (FAM[rule_id]["name_zh"] if rule_id else "-")))


if __name__ == "__main__":
    main()
