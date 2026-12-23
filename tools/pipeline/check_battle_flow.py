# -*- coding: utf-8 -*-
"""M3「酒桌对决」流程表校验器（可重复运行）。

校验 app/assets/m3/battle_flow.json 里的所有引用是否真实存在：
- voice id  ∈ app/assets/voices.json（并检查 app/assets/voice/*.ogg 文件）
- action    ∈ app/assets/clips.json（并检查 app/assets/video/**/*.webm 文件）
- bgm       ∈ app/assets/music.json 的 title（官方 bgm 编号只做格式/来源表核对）
- rules     ↔ app/assets/m3/fam_rules.json（19 条、id、名称/描述/官方 effect 一致性）
- ui_copy   ↔ 事件 ui_key、必需 key、占位符
- 事件      ↔ export/FemmeSoule/asset_map/battle_scenes.csv（20 个 CS_Battle_* 全覆盖，存在时核对）
- anim_official ↔ export/FemmeSoule/asset_map/anim_assets.csv（存在时核对）

用法（仓库根目录）：
    python tools/pipeline/check_battle_flow.py
    python tools/pipeline/check_battle_flow.py --flow app/assets/m3/battle_flow.json
退出码：0 = 全部通过；1 = 有缺失/不一致。
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'app' / 'assets'
DEFAULT_FLOW = ASSETS / 'm3' / 'battle_flow.json'
BATTLE_SCENES = ROOT / 'export' / 'FemmeSoule' / 'asset_map' / 'battle_scenes.csv'
ANIM_ASSETS = ROOT / 'export' / 'FemmeSoule' / 'asset_map' / 'anim_assets.csv'

EVENT_REQUIRED = ['index', 'event_type', 'event_script', 'confidence', 'bgm', 'me',
                  'se', 'movie', 'action', 'actions', 'action_mode', 'voice_candidates', 'ui_key']
VOICE_KEYS = ['voice_candidates', 'voice_pool_full', 'bar_greeting_voice_candidates',
              'combo_voice_candidates']
ACTION_KEYS = ['actions', 'actions_extra', 'actions_app_current']
UI_REQUIRED = ['start', 'select_bottle', 'drink_both', 'overkill', 'draw', 'win', 'lose',
               'fam_rule', 'reroll', 'sober']
CONFIDENCE = {'official', 'official_script', 'mixed', 'inferred'}
ACTION_MODE = {'once', 'loop', 'sequence'}


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser(description='校验 M3 对决流程表')
    ap.add_argument('--flow', default=str(DEFAULT_FLOW), help='battle_flow.json 路径')
    args = ap.parse_args()

    flow_path = Path(args.flow)
    if not flow_path.is_absolute():
        flow_path = ROOT / flow_path
    errors = []
    warns = []

    def err(section, msg):
        errors.append((section, msg))

    print('=' * 68)
    print('M3 对决流程表校验 · %s' % flow_path.as_posix())
    print('=' * 68)

    # ---------- 0. 读取 ----------
    if not flow_path.exists():
        print('[FAIL] 流程表不存在: %s' % flow_path)
        return 1
    try:
        F = load(flow_path)
    except Exception as e:  # noqa: BLE001
        print('[FAIL] JSON 解析失败: %s' % e)
        return 1
    voices = load(ASSETS / 'voices.json')
    voice_by = {v['id']: v for v in voices}
    voice_ids = set(voice_by)
    clips = load(ASSETS / 'clips.json')['clips']
    music = load(ASSETS / 'music.json')
    music_titles = {m['title'] for m in music}
    fam = {r['id']: r for r in load(ASSETS / 'm3' / 'fam_rules.json')['rules']}
    events = F.get('events') or {}
    rules = F.get('rules') or []
    ui_copy = F.get('ui_copy') or {}

    # ---------- 1. 结构 ----------
    sec = '[1] 结构'
    if F.get('version') != 1:
        err(sec, 'version 必须是 1，实际 %r' % F.get('version'))
    for key in ['flow', 'bgm', 'events', 'rules', 'ui_copy', 'notes']:
        if key not in F:
            err(sec, '缺少顶层字段 %s' % key)
    if not events:
        err(sec, 'events 为空')
    main_order = ((F.get('flow') or {}).get('main_order') or [])
    if set(main_order) != set(events):
        err(sec, 'flow.main_order 与 events 键不一致')
    if len(main_order) != len(set(main_order)):
        err(sec, 'flow.main_order 有重复')
    if main_order != list(events):
        err(sec, 'flow.main_order 顺序与 events 定义顺序不一致')
    print('%s version=%s events=%d rules=%d ui_copy=%d main_order=%d'
          % (sec, F.get('version'), len(events), len(rules), len(ui_copy), len(main_order)))

    # ---------- 2. 事件字段 ----------
    sec = '[2] 事件'
    for name, e in events.items():
        for key in EVENT_REQUIRED:
            if key not in e:
                err(sec, '%s 缺少字段 %s' % (name, key))
        if e.get('confidence') not in CONFIDENCE:
            err(sec, '%s confidence 非法: %r' % (name, e.get('confidence')))
        if e.get('action_mode') not in ACTION_MODE:
            err(sec, '%s action_mode 非法: %r' % (name, e.get('action_mode')))
        if e.get('ui_key') and e['ui_key'] not in ui_copy:
            err(sec, '%s ui_key 不在 ui_copy: %s' % (name, e['ui_key']))
        if e.get('action') and e.get('actions') and e['action'] not in e['actions']:
            err(sec, '%s action 不在 actions 里' % name)
        if e.get('bgm') and e['bgm'] not in music_titles:
            err(sec, '%s bgm 不在 music.json: %s' % (name, e['bgm']))
        if e.get('bgm_official') and not re.match(r'^bgm\d{2,3}([_\-]\d+)?$', e['bgm_official']):
            err(sec, '%s bgm_official 格式可疑: %s' % (name, e['bgm_official']))
        if e.get('me') and not re.match(r'^me\d{3}$', e['me']):
            err(sec, '%s me 格式可疑: %s' % (name, e['me']))
    print('%s 事件 %d 个（类型 %s），必填字段缺失 %d'
          % (sec, len(events),
             '/'.join(sorted({e.get('event_type') for e in events.values()})),
             sum(1 for s, _ in errors if s == sec and '缺少字段' in _)))

    # ---------- 3. 语音引用 ----------
    sec = '[3] 语音'
    voice_refs = 0
    used_voices = set()

    def check_voice(name, vid):
        nonlocal voice_refs
        voice_refs += 1
        if not isinstance(vid, str) or not vid:
            err(sec, '%s 出现空/非法语音引用: %r' % (name, vid))
            return
        if vid not in voice_ids:
            err(sec, '%s 语音 id 不存在于 voices.json: %s' % (name, vid))
            return
        used_voices.add(vid)
        vfile = ASSETS / voice_by[vid].get('file', '')
        if not vfile.exists():
            err(sec, '%s 语音文件缺失: %s' % (name, vfile.relative_to(ASSETS).as_posix()))

    for name, e in events.items():
        for key in VOICE_KEYS:
            for vid in e.get(key) or []:
                check_voice('%s.%s' % (name, key), vid)
        for rid, lines in (e.get('voice_by_rule') or {}).items():
            for vid in lines:
                check_voice('%s.voice_by_rule[%s]' % (name, rid), vid)
    for r in rules:
        for vid in r.get('voice_lines') or []:
            check_voice('rule#%s.voice_lines' % r.get('id'), vid)
    missing_voice = [m for s, m in errors if s == sec]
    print('%s 引用 %d 处 / 唯一 %d 个 / voices.json 缺失 %d / 音频文件缺失 %d'
          % (sec, voice_refs, len(used_voices), sum('voices.json' in m for m in missing_voice),
             sum('语音文件缺失' in m for m in missing_voice)))

    # ---------- 4. 动作引用 ----------
    sec = '[4] 动作'
    action_refs = 0
    used_actions = set()

    def check_action(name, clip):
        nonlocal action_refs
        action_refs += 1
        if not isinstance(clip, str) or not clip:
            err(sec, '%s 出现空/非法动作引用: %r' % (name, clip))
            return
        if clip not in clips:
            err(sec, '%s 动作不存在于 clips.json: %s' % (name, clip))
            return
        used_actions.add(clip)
        cfile = ASSETS / clips[clip].get('file', '')
        if not cfile.exists():
            err(sec, '%s 动作视频文件缺失: %s' % (name, cfile.relative_to(ASSETS).as_posix()))

    for name, e in events.items():
        if e.get('action'):
            check_action('%s.action' % name, e['action'])
        for key in ACTION_KEYS:
            for clip in e.get(key) or []:
                check_action('%s.%s' % (name, key), clip)
    missing_action = [m for s, m in errors if s == sec]
    print('%s 引用 %d 处 / 唯一 %d 个 / clips.json 缺失 %d / 视频文件缺失 %d'
          % (sec, action_refs, len(used_actions), sum('clips.json' in m for m in missing_action),
             sum('视频文件缺失' in m for m in missing_action)))

    # ---------- 5. BGM / 官方音频编号 ----------
    sec = '[5] BGM'
    bg = F.get('bgm') or {}
    if bg.get('app_track') and bg['app_track'] not in music_titles:
        err(sec, 'bgm.app_track 不在 music.json: %s' % bg['app_track'])
    tier_n = 0
    for lvl, tiers in (bg.get('official_tiers') or {}).items():
        for t in tiers:
            tier_n += 1
            if not re.match(r'^bgm\d{2,3}([_\-]\d+)?$', str(t.get('bgm'))):
                err(sec, '%s 分档 bgm 格式可疑: %r' % (lvl, t.get('bgm')))
    for key in ['official_win', 'official_lose']:
        if bg.get(key) and not re.match(r'^bgm\d{2,3}([_\-]\d+)?$', bg[key]):
            err(sec, '%s 格式可疑: %s' % (key, bg[key]))
    print('%s app_track=%s / 官方分档 %d 首 / win=%s / lose=%s / 错误 %d'
          % (sec, bg.get('app_track'), tier_n, bg.get('official_win'), bg.get('official_lose'),
             sum(1 for s, _ in errors if s == sec)))

    # ---------- 6. 规则 ----------
    sec = '[6] 规则'
    eff_types = set((F.get('effect_types') or {}).keys())
    if len(rules) != 19:
        err(sec, '规则条数应为 19，实际 %d' % len(rules))
    ids = [r.get('id') for r in rules]
    if ids != list(range(1, 20)):
        err(sec, '规则 id 应为 1..19，实际 %r' % ids)
    for r in rules:
        rid = r.get('id')
        for key in ['name_zh', 'desc_zh', 'effect_type', 'effect_param', 'voice_lines']:
            if key not in r:
                err(sec, 'rule#%s 缺少字段 %s' % (rid, key))
        if r.get('effect_type') not in eff_types:
            err(sec, 'rule#%s effect_type 不在 effect_types 枚举: %s' % (rid, r.get('effect_type')))
        if not isinstance(r.get('effect_param'), dict):
            err(sec, 'rule#%s effect_param 必须是对象' % rid)
        if rid != 10:
            if not r.get('name_zh'):
                err(sec, 'rule#%s 缺中文名' % rid)
            if not r.get('desc_zh'):
                err(sec, 'rule#%s 缺中文描述' % rid)
        src = fam.get(rid)
        if not src:
            err(sec, 'rule#%s 在 fam_rules.json 里不存在' % rid)
            continue
        if (r.get('name_zh') or '') != (src.get('name_zh') or ''):
            err(sec, 'rule#%s name_zh 与 fam_rules.json 不一致' % rid)
        if (r.get('desc_zh') or '') != (src.get('desc_zh') or ''):
            err(sec, 'rule#%s desc_zh 与 fam_rules.json 不一致' % rid)
        got = {(e.get('ability'), e.get('magnitude')) for e in r.get('official_effects') or []}
        want = {(e.get('ability'), e.get('magnitude')) for e in src.get('effects') or []}
        if got != want:
            err(sec, 'rule#%s 官方 effect 与 fam_rules.json 不一致' % rid)
    missing_rule = [m for s, m in errors if s == sec]
    print('%s %d 条 / id 1..19=%s / effect_type 枚举 %d / 名称·描述·效果不一致 %d'
          % (sec, len(rules), ids == list(range(1, 20)), len(eff_types),
             sum(('不一致' in m or '缺' in m) for m in missing_rule)))

    # ---------- 7. ui_copy ----------
    sec = '[7] ui_copy'
    for key in UI_REQUIRED:
        if key not in ui_copy:
            err(sec, '缺少必需提示 key: %s' % key)
    for key, item in ui_copy.items():
        if not isinstance(item, dict) or not isinstance(item.get('zh'), list) or not item['zh']:
            err(sec, 'ui_copy.%s 必须是含非空 zh 数组的对象' % key)
    used_ui = {e.get('ui_key') for e in events.values() if e.get('ui_key')}
    print('%s %d 个 key / 事件用到 %d 个 / 必需 %d 个 / 错误 %d'
          % (sec, len(ui_copy), len(used_ui), len(UI_REQUIRED),
             sum(1 for s, _ in errors if s == sec)))

    # ---------- 8. 官方来源表交叉核对（文件缺失时跳过，不判失败） ----------
    sec = '[8] 来源表'
    if BATTLE_SCENES.exists():
        with open(BATTLE_SCENES, encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        csv_scripts = {r['script'] for r in rows}
        json_scripts = {e.get('event_script') for e in events.values()}
        missing = csv_scripts - json_scripts
        extra = json_scripts - csv_scripts
        if missing:
            err(sec, 'battle_scenes.csv 有 %d 个场景未覆盖: %s' % (len(missing), ', '.join(sorted(missing))))
        if extra:
            err(sec, 'JSON 有 battle_scenes.csv 里不存在的场景: %s' % ', '.join(sorted(extra)))
        win_row = next((r for r in rows if r['script'] == 'CS_Battle_Win'), None)
        if win_row:
            table_voice = [x.strip() for x in (win_row.get('voice') or '').split(',') if x.strip()]
            win_voices = events.get('win', {}).get('voice_candidates') or []
            for vid in table_voice:
                if vid not in win_voices:
                    err(sec, 'Win 的表格 voice 未出现在 voice_candidates: %s' % vid)
        print('%s battle_scenes.csv %d 场景 / JSON 覆盖 %d / 未覆盖 %d / 多余 %d'
              % (sec, len(csv_scripts), len(json_scripts & csv_scripts), len(missing), len(extra)))
    else:
        warns.append('battle_scenes.csv 不在仓库（跳过来源表核对）：%s' % BATTLE_SCENES)
        print('%s battle_scenes.csv 不存在，跳过' % sec)

    if ANIM_ASSETS.exists():
        with open(ANIM_ASSETS, encoding='utf-8') as f:
            anim_ids = {r['asset'] for r in csv.DictReader(f)}
        used_anim = set()
        for e in events.values():
            used_anim.update(e.get('anim_official') or [])
        bad = sorted(a for a in used_anim if a not in anim_ids)
        if bad:
            err('[8] 来源表', 'anim_official 在 anim_assets.csv 里不存在: %s' % ', '.join(bad))
        print('[8] anim_official %d 个 / anim_assets.csv 缺失 %d' % (len(used_anim), len(bad)))

    # ---------- 9. 汇总 ----------
    print('-' * 68)
    for section, msg in errors:
        print('[FAIL] %s %s' % (section, msg))
    for w in warns:
        print('[WARN] %s' % w)
    if errors:
        print('结论: FAIL —— 共 %d 个问题（语音 %d / 动作 %d / 其他 %d）' % (
            len(errors),
            sum('语音' in m for s, m in errors if s == '[3] 语音'),
            sum('动作' in m for s, m in errors if s == '[4] 动作'),
            sum(1 for s, _ in errors if s not in ('[3] 语音', '[4] 动作'))))
        return 1
    print('结论: PASS —— 语音/动作/BGM/规则/ui_copy 引用 0 缺失，来源表核对通过')
    print('统计: 事件 %d / 规则 %d / 唯一语音 %d / 唯一动作 %d / ui_copy %d'
          % (len(events), len(rules), len(used_voices), len(used_actions), len(ui_copy)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
