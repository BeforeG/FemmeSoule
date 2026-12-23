'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { randomUUID } = require('node:crypto');
const { clamp } = require('./geometry');
const { day, clock, validBirthday, freshStats } = require('./time');

const providerIds = ['codex','deepseek','gemini'];
const provider = (model,dailyLimit) => ({mode:'api',model,baseUrl:'',dailyLimit,window5hLimit:45,cliPath:''});
const defaults = {
  form:'2d', chibiSize:168, physics:'normal', patrol:true, edgePeek:true, peek:'',
  lockedPose:'', lockScope:'session', lockUntil:0, sfx:true, clipboardAck:false, agentLink:true,
  hotkeys:{recall:'CommandOrControl+Alt+F', passthrough:'CommandOrControl+Alt+P',
    quickChat:'CommandOrControl+Alt+Space', mute:'CommandOrControl+Alt+M'},
  activeProvider:'local', fallbackProvider:'local', openCards:['models'],
  providers:{codex:provider('',50), deepseek:provider('deepseek-flash',20), gemini:provider('gemini-2.5-flash',20)},
  size: 272, dock: 'right', display: '', cx: null, base: null,
  volume: .48, musicVolume: .27, muted: false, showJa: false,
  alwaysOnTop: true, hideOnFullscreen: true, passthrough: false,
  quiet: false, sense: false, chatter: 1, reduced: false, simple: false,
  birthday: '', water: 0, stretch: 0, focusMin: 25, pin: false,
  track: 0, loop: 'list', cover: 13, lastTab: 'bar', archiveTab: 'all',
  aiEnabled: false, aiModel: 'deepseek-flash', aiDailyLimit: 20, remember: false
};
const choices = {
  form:['2d','chibi'], physics:['off','soft','normal','lively'], peek:['','left','right'],
  lockScope:['forever','session','30m'], activeProvider:[...providerIds,'local'], fallbackProvider:['local',...providerIds],
  dock: ['left','center','right','free','windowTop','follow'],
  loop: ['list','one','shuffle'], lastTab: ['bar','chat','archive','settings'],
  archiveTab: ['all','stars','poses','art'],
  water: [0,30,45,60,90,120], stretch: [0,30,45,50,60,90,120],
  cover: [1,4,10,13,18,21,22,23]
};
const ranges = { size:[160,520], chibiSize:[120,260], lockUntil:[0,Number.MAX_SAFE_INTEGER], volume:[0,1], musicVolume:[0,1], chatter:[0,3],
  focusMin:[1,180], aiDailyLimit:[1,200], track:[0,21], cx:[-99999,99999], base:[-99999,99999] };

function providerSettings(value, base) {
  const out = {...base};
  if (value?.mode==='api' || value?.mode==='cli') out.mode=value.mode;
  if (typeof value?.model==='string' && /^(?:[a-z0-9][\w.:/-]{0,95})?$/i.test(value.model)) out.model=value.model;
  for (const k of ['dailyLimit','window5hLimit']) if (Number.isFinite(value?.[k]))
    out[k]=clamp(Math.round(value[k]),1,100000);
  if (typeof value?.cliPath==='string' && value.cliPath.length<=512 && !/[\x00-\x1f"<>|]/.test(value.cliPath))
    out.cliPath=value.cliPath.trim();
  if (value?.baseUrl==='') out.baseUrl='';
  else if (typeof value?.baseUrl==='string' && value.baseUrl.length<=512) {
    try {
      const u = new URL(value.baseUrl);
      const loopback = ['127.0.0.1','localhost','[::1]'].includes(u.hostname);
      if ((u.protocol==='https:' || (loopback && u.protocol==='http:')) && !u.username && !u.password && !u.search && !u.hash)
        out.baseUrl=u.href.replace(/\/+$/,'');
    } catch { /* Keep the last valid endpoint. */ }
  }
  return out;
}
function settings(patch, base = defaults) {
  const out = { ...base, hotkeys:{...base.hotkeys}, providers:{}, openCards:[...base.openCards] };
  for (const id of providerIds) out.providers[id]=providerSettings(patch?.providers?.[id],base.providers[id]);
  for (const key of Object.keys(defaults.hotkeys)) {
    const keybind=patch?.hotkeys?.[key];
    if (typeof keybind==='string' && /^(?:(?:CommandOrControl|CmdOrCtrl|Ctrl|Control|Alt|Shift|Super|Command)\+){1,4}(?:[a-z0-9]|Space|F(?:[1-9]|1[0-9]|2[0-4]))$/i.test(keybind))
      out.hotkeys[key]=keybind;
  }
  if (Array.isArray(patch?.openCards)) out.openCards=uniqueStrings(patch.openCards).slice(0,32);
  if (typeof patch?.lockedPose==='string' && /^[\w-]{0,96}$/.test(patch.lockedPose)) out.lockedPose=patch.lockedPose;
  for (const [key, val] of Object.entries(patch || {})) {
    if (!Object.hasOwn(defaults, key)) continue;
    if (Object.hasOwn(choices, key)) {
      if (choices[key].includes(val)) out[key] = val;
    } else if (Object.hasOwn(ranges, key)) {
      if (!Number.isFinite(val)) continue;
      const v = clamp(val, ...ranges[key]);
      out[key] = key.toLowerCase().endsWith('volume') ? v : Math.round(v);
    } else if (typeof defaults[key] === 'boolean') {
      if (typeof val === 'boolean') out[key] = val;
    } else if (key === 'display' && /^-?\d{0,16}$/.test(String(val))) out.display = String(val);
    else if (key === 'birthday' && (val === '' || validBirthday(val))) out.birthday = val;
    else if (key === 'aiModel' && typeof val === 'string' && /^[a-zA-Z0-9_.-]{2,64}$/.test(val)) out.aiModel = val;
  }
  // Keep the v2 panel's DeepSeek fields in sync in both directions.
  const ds=out.providers.deepseek;
  if (patch?.aiModel!==undefined && patch?.providers?.deepseek?.model===undefined) ds.model=out.aiModel;
  if (patch?.aiDailyLimit!==undefined && patch?.providers?.deepseek?.dailyLimit===undefined) ds.dailyLimit=out.aiDailyLimit;
  out.aiModel=ds.model;
  out.aiDailyLimit=ds.dailyLimit;
  if (typeof patch?.aiEnabled==='boolean' && patch.activeProvider===undefined)
    out.activeProvider=patch.aiEnabled?'deepseek':'local';
  out.aiEnabled=out.activeProvider!=='local';
  return out;
}
function note(raw, now = Date.now()) {
  const text = String(raw?.text || '').replace(/[\u0000-\u001f\u007f]/g,' ').trim().slice(0,80);
  if (!text) return null;
  const time = clock(raw.time) ? raw.time : '';
  const repeat = !!(time && raw.repeat);
  const id = typeof raw.id === 'string' && /^[\w-]{1,50}$/.test(raw.id) ? raw.id : randomUUID();
  const date = d => typeof d === 'string' && /^\d{4}-\d\d-\d\d$/.test(d) ? d : '';
  let due = date(raw.due);
  if (time && !due) {
    const d = new Date(now), [h,m] = time.split(':').map(Number);
    d.setHours(h,m,59,999);
    if (+d < now) d.setDate(d.getDate() + 1);
    due = day(+d);
  }
  return { id, text, time, repeat, due: time ? due : '', done: !!raw.done,
    firedOn: date(raw.firedOn), doneOn: date(raw.doneOn) || (raw.done ? day(now) : '') };
}
function uniqueStrings(items) {
  return [...new Set(Array.isArray(items) ? items.filter(x => typeof x === 'string' && /^[\w-]{1,90}$/.test(x)) : [])].slice(0,800);
}
function migrate(old, notes, now) {
  // Keep the old files intact. Only restore online mode with a migrated key.
  const cfg = settings({size: old.S, volume: old.volume, musicVolume: old.musicVolume,
    showJa: old.showJa, alwaysOnTop: old.alwaysOnTop, hideOnFullscreen: old.hideOnFullscreen,
    dock: old.dock === 'windowFollow' ? 'follow' : old.dock, quiet: old.contextDnd,
    focusMin: old.contextFocusMin, birthday: old.birthday, aiModel: old.aiModel,
    aiEnabled: old.aiEnabled, aiDailyLimit: old.aiDailyLimit, water: old.remindWaterMin, stretch: old.remindStandMin });
  const focus = old.focusActive ? { ends: old.focusEndsAt, remaining: old.focusPaused ? old.focusRemainMs : 0,
    duration: old.focusEndsAt - old.focusStartedAt } : null;
  return { cfg, notes, first: old.firstRunAt || now, focus };
}
function normalise(obj, now) {
  const f = obj.focus;
  const focus = f && Number.isFinite(f.ends) && Number.isFinite(f.duration) && f.duration > 0 && f.duration <= 600 * 60000
    ? { ends: f.ends, duration: f.duration, remaining: clamp(Number(f.remaining) || 0, 0, f.duration),
        task: String(f.task || '').slice(0,48) } : null;
  const notes = (Array.isArray(obj.notes) ? obj.notes : []).slice(0,60).map(n => note(n,now)).filter(Boolean);
  const seen = new Set();
  for (const n of notes) {
    if (seen.has(n.id)) n.id = randomUUID();
    seen.add(n.id);
  }
  const stats = freshStats(now);
  if (obj.stats?.date === stats.date) for (const k of ['touch','focus','sessions','matches','talk']) {
    if (Number.isSafeInteger(obj.stats[k]) && obj.stats[k] > 0) stats[k] = obj.stats[k];
  }
  const cfg=settings(obj.cfg);
  if (!obj.cfg?.archiveTab && choices.archiveTab.includes(obj.cfg?.lastTab)) cfg.archiveTab=obj.cfg.lastTab;
  if (cfg.lockScope==='session' || (cfg.lockScope==='30m' && cfg.lockUntil<=now)) cfg.lockedPose='';
  if (!cfg.lockedPose || cfg.lockScope!=='30m') cfg.lockUntil=0;
  if (cfg.peek) cfg.dock='free';
  return { version: 2, cfg, notes, focus, stats,
    first: Number.isFinite(obj.first) && obj.first > 0 && obj.first <= now ? obj.first : now,
    stars: uniqueStrings(obj.stars), stamps: uniqueStrings(obj.stamps),
    birthdayShown: String(obj.birthdayShown || ''), welcomed: !!obj.welcomed,
    pending: (Array.isArray(obj.pending) ? obj.pending : []).filter(x => x && typeof x.text === 'string').slice(-60) };
}
function atomicWrite(file, bytes) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const temp = file + '.tmp';
  fs.writeFileSync(temp, bytes, { flush: true });
  fs.renameSync(temp, file);
}
function createStore(dir, now = Date.now()) {
  const file = path.join(dir,'nightshift.json');
  const read = name => {
    try { return JSON.parse(fs.readFileSync(path.join(dir,name),'utf8').replace(/^\uFEFF/,'')); }
    catch { return null; }
  };
  let raw = read('nightshift.json');
  if (raw?.version !== 2) {
    if (fs.existsSync(file)) fs.copyFileSync(file, file + '.broken-' + now);
    raw = read('nightshift.json.bak');
    if (raw?.version !== 2) raw = migrate(read('config.json') || {},read('notes.json'),now);
  } else {
    atomicWrite(file + '.bak', JSON.stringify(raw));
  }
  const data = normalise(raw,now);
  let timeout;
  function flush() {
    clearTimeout(timeout);
    atomicWrite(file, JSON.stringify(data,null,1));
  }
  function save() {
    clearTimeout(timeout);
    timeout = setTimeout(() => {
      try { flush(); } catch (err) { console.error('Cannot save preferences', err.code); }
    }, 180);
  }
  return { data, save, flush };
}
module.exports = { createStore, settings, note, defaults, choices, atomicWrite, normalise, providerIds };
