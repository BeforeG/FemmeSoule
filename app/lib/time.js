'use strict';
const pad = n => String(n).padStart(2,'0');
function day(at) {
  const d = new Date(at);
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
}
const clock = s => typeof s === 'string' && /^([01]\d|2[0-3]):[0-5]\d$/.test(s);
const validBirthday = s => typeof s === 'string' && /^\d\d-\d\d$/.test(s) && day(new Date('2000-'+s+'T12:00:00')) === '2000-'+s;
const daysSince = (first, now) => Math.max(1, 1 + Math.round((Date.parse(day(now))-Date.parse(day(first))) / 86400000));
const freshStats = at => ({ date:day(at), touch:0, focus:0, sessions:0, matches:0, talk:0 });
const left = (focus, now) => focus ? focus.remaining || Math.max(0, focus.ends-now) : 0;

function tick(data, now) {
  const today = day(now), d = new Date(now);
  const hm = pad(d.getHours()) + ':' + pad(d.getMinutes());
  let changed = false;
  if (data.stats.date !== today) {
    data.stats = freshStats(now);
    changed = true;
  }
  const f = data.focus;
  if (f && left(f,now) === 0) {
    data.focus = null;
    const minutes = Math.max(1,Math.round(f.duration / 60000));
    if (day(f.ends) === today) {
      data.stats.sessions++;
      data.stats.focus += minutes;
    }
    if (!data.stamps.includes('focus')) data.stamps.push('focus');
    if (now - f.ends < 24 * 3600000) data.pending.push({kind:'finish',text:`叮——${minutes} 分钟到了！${f.task ? '「'+f.task+'」' : '这班'}，记你一枚漂亮的印章。`});
    changed = true;
  }
  for (const n of data.notes) {
    if (n.repeat && n.done && n.doneOn < today) {
      n.done = false;
      n.doneOn = '';
      changed = true;
    }
    if (n.done || !n.time || n.due > today || (n.repeat ? n.firedOn >= today : n.firedOn)) continue;
    if ((n.repeat || n.due === today) && n.time > hm) continue;
    n.firedOn = today;
    data.pending = data.pending.filter(x => x.id !== n.id);
    data.pending.push({kind:'note', id:n.id, text:`小本子上写着「${n.text}」`});
    changed = true;
  }
  if (data.cfg.birthday === today.slice(5) && data.birthdayShown !== today) {
    data.birthdayShown = today;
    data.pending.push({kind:'birthday', text:'今天的主角登场啦！生日快乐。许个愿吧，恶魔也会好好听的。'});
    changed = true;
  }
  return changed;
}
function changeFocus(data, action, now, task='') {
  tick(data,now);
  const f = data.focus;
  if (action === 'start' && !f) {
    const duration = data.cfg.focusMin * 60000;
    data.focus = {duration, ends:now+duration, remaining:0, task:String(task).trim().slice(0,48)};
  } else if (action === 'pause' && f && !f.remaining) f.remaining = left(f,now);
  else if (action === 'resume' && f?.remaining) {
    f.ends = now + f.remaining;
    f.remaining = 0;
  } else if (action === 'stop') data.focus = null;
  else return false;
  return true;
}

module.exports = { tick, changeFocus, day, daysSince, freshStats, clock, validBirthday, left };

