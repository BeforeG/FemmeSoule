import {$,icon,esc,duration,remaining,cover,asset} from './ui.js';
import {api,one,all,button,quota,providerMenu,confirmAction,timePicker,popover,closePopover,toast,slider,paintRange,sheet} from './pages.js';
import {noteOrder,providers} from './panel-model.mjs';

const presets=[15,25,45,60];
const loops={list:'列表循环',one:'单曲循环',shuffle:'随机播放'};
const shortNames={codex:'GPT',deepseek:'DSH',gemini:'Gem'};
const digits=n=>`<b>${n}</b>`;
function presence({sleeping,focus,playback,agent,cfg,quietRoom}) {
  if (sleeping) return '趴在吧台打盹';
  if (focus) return focus.remaining?'稍歇一会儿':'陪你专心看店';
  if (cfg.quiet || quietRoom) return '在安静地擦杯子';
  if (['thinking','working','streaming'].includes(agent.state)) return '正在忙碌';
  return playback.playing?'听着小曲儿':'正在擦杯子';
}
function flipGame() {
  const body=sheet('game','翻翻乐',`<div class="row gameTools"><small id="moves"></small><button class="chip" id="restart">${icon('refresh',14)}重新洗牌</button></div><div id="board"></div>`);
  let round=0;
  function start() {
    const token=++round,ids=['07','10','17','29','32','35'],cards=[...ids,...ids];
    for(let i=cards.length-1;i>0;i--) {
      const j=Math.floor(Math.random()*(i+1));
      [cards[i],cards[j]]=[cards[j],cards[i]];
    }
    let first=null,waiting=false,pairs=0,moves=0;
    const counter=()=>$('moves').textContent=(pairs===6?'全部配对成功':'已配对 '+pairs+' / 6')+'  ·  '+moves+' 步';
    counter();api.match('start');
    const board=$('board');
    board.innerHTML=cards.map((id,i)=>`<button aria-label="翻开第 ${i+1} 张牌" data-pair="${id}" aria-pressed="false"><span><i></i><img alt="" src="${asset('m3/achievements/A'+id+'.png')}"></span></button>`).join('');
    board.onclick=e=>{
      const card=e.target.closest('button');
      if (!card || waiting || card.ariaPressed==='true') return;
      card.ariaPressed='true';
      if (!first) {first=card;return;}
      moves++;
      if (first.dataset.pair===card.dataset.pair) {
        pairs++;first.disabled=card.disabled=true;first=null;
        api.match(pairs===6?'won':'pair');
      } else {
        waiting=true;
        setTimeout(()=>{
          if (token!==round || !body.isConnected) return;
          first.ariaPressed=card.ariaPressed='false';first=null;waiting=false;
        },800);
      }
      counter();
    };
  }
  $('restart').onclick=start;start();
}
function player(c) {
  let seeking=false;
  const controls=()=>`<button class="icon" data-music="prev" title="上一首" aria-label="上一首">${icon('prev',16)}</button>
    <button class="icon" data-music="toggle" aria-label="播放"></button>
    <button class="icon" data-music="next" title="下一首" aria-label="下一首">${icon('next',16)}</button>`;
  $('miniPlayer').innerHTML=`<button class="disc" aria-label="打开点唱机"></button>
    <button id="songInfo" title="打开点唱机"><span class="ellipsis" id="trackName"></span><i><b id="trackProgress"></b></i></button>
    ${controls()}${button('jukebox','more','完整点唱机')}`;
  function update() {
    const {playback:p,cfg}=c.state,track=c.music[p.index],len=p.duration || track.duration;
    $('trackName').textContent=track.title;
    $('trackProgress').style.width=(100*p.time/len)+'%';
    const disc=one('.disc');disc.classList.toggle('playing',p.playing);
    disc.style.setProperty('--cover','url("'+cover(cfg.cover)+'")');
    for(const el of all('[data-music=toggle]')) {
      const label=p.playing?'暂停':'播放';
      if (el.title!==label) {el.title=el.ariaLabel=label;el.innerHTML=icon(p.playing?'pause':'play',18);}
    }
    if (!$('seek')) return;
    $('trackTime').textContent=duration(seeking?$('seek').value:p.time)+' / '+duration(len);
    if (!seeking) {$('seek').max=len;paintRange($('seek'),p.time);}
    $('loop').title=loops[cfg.loop];$('loop').innerHTML=icon(cfg.loop,16)+loops[cfg.loop];
    paintRange(one('[data-slider=musicVolume]'),cfg.musicVolume);
    for (const row of all('[data-track]')) row.ariaPressed=String(Number(row.dataset.track)===p.index);
  }
  function click(e) {
    const d=e.target.closest('button')?.dataset;
    if (d?.music) api.music(d.music);
    else if (d?.track!==undefined) {
      const n=Number(d.track);
      if (n===c.state.playback.index) api.music('toggle');else api.music('play',n);
    }
    else if (e.target.closest('#loop')) {
      const modes=Object.keys(loops);api.config({loop:modes[(modes.indexOf(c.state.cfg.loop)+1)%3]});
    } else if (e.target.closest('#miniPlayer button')) open();
  }
  function open() {
    seeking=false;
    const body=sheet('music','点唱机 · '+c.music.length+' 首',`<div class="row playerTools">${controls()}<button id="loop" class="chip"></button>
      ${icon('volume',16)}${slider('musicVolume','音乐音量',c.state.cfg.musicVolume)}</div>
      <div class="row seekLine">${slider('seek','播放进度',0,0,1,.1).replace('<input','<input id="seek"')}<small id="trackTime"></small></div>
      <div class="scroll tracks">${c.music.map((t,i)=>`<button data-track="${i}"><b>${String(i+1).padStart(2,'0')}</b><span class="ellipsis">${esc(t.title)}</span><small>${duration(t.duration)}</small></button>`).join('')}</div>`);
    body.onclick=click;
    $('seek').oninput=e=>{seeking=true;paintRange(e.target);update();};
    $('seek').onchange=e=>{seeking=false;api.music('seek',+e.target.value);};
    $('seek').onpointercancel=()=>{seeking=false;};
    one('[data-slider=musicVolume]',body).oninput=e=>{paintRange(e.target);api.config({musicVolume:+e.target.value});};
    update();one('[data-track][aria-pressed=true]').scrollIntoView({block:'nearest'});
  }
  $('miniPlayer').onclick=click;
  return {update,open};
}
export function mountBar(c,view) {
  view.innerHTML=`<div class="scroll counter">
    <header id="sign" class="notch"><div class="signName">梵 · 醺儿 <span id="presence"></span></div>
      <div class="modelStrip"><button id="choose" aria-label="快速切换模型"></button><span id="otherModels"></span></div></header>
    <section class="card riveted" id="focus">
      <h3>专注看店<span class="more" id="minutes"></span></h3>
      <div class="row focusTools"><div id="dial"><b id="clock"></b></div>
        <div class="focusFields"><div class="row" id="presets"></div>
          <div class="row"><input id="task" maxlength="48" aria-label="专注任务" placeholder="这次想做什么？"><button id="start" class="btn-primary"></button><button id="stop" hidden>${icon('stop',12)}结束</button></div>
        </div></div>
    </section>
    <section class="card" id="notes">
      <h3>小本子<button id="moreNotes" class="more"></button></h3>
      <form id="jot" class="row"><input id="newNote" aria-label="速记便签" maxlength="80" placeholder="记一笔……"><button type="button" class="icon" id="schedule" title="提醒时间" aria-label="提醒时间">${icon('clock',17)}</button>
        <button class="icon" id="addNote" aria-label="添加便签" title="添加便签">${icon('plus',18)}</button></form>
      <div id="noteList"></div>
    </section>
    <div class="row today"><span id="stats"></span><button id="game" class="chip">${icon('card',16)}翻翻乐</button></div>
  </div><section id="miniPlayer"></section>`;
  const scroller=one('.counter'),music=player(c);
  const draft=c.notebook??={text:'',time:'',repeat:false,expanded:false,task:''};
  let editing='',lastFocus='';
  function tick() {
    const {focus:f,cfg}=c.state,left=f?remaining(f):cfg.focusMin*60;
    $('clock').textContent=duration(left);
    $('dial').style.setProperty('--value',(f?Math.max(0,100-left*100000/f.duration):0)+'%');
  }
  function updateFocus() {
    const {focus:f,cfg,stats}=c.state;
    tick();$('minutes').textContent='今日 '+stats.focus+' 分';
    const key=JSON.stringify([f,cfg.focusMin]);
    if (lastFocus===key) return;
    lastFocus=key;
    $('focus').classList.toggle('running',!!f);
    $('presets').innerHTML=presets.map(n=>`<button class="chip" data-min="${n}" aria-pressed="${n===cfg.focusMin}" ${f?'disabled':''}>${n}</button>`).join('')+
      `<button id="custom" class="chip" aria-label="自定义时长" title="自定义时长" aria-pressed="${!presets.includes(cfg.focusMin)}" ${f?'disabled':''}>${presets.includes(cfg.focusMin)?'⋯':cfg.focusMin+' 分'}</button>`;
    $('task').disabled=!!f;$('task').value=f?f.task:draft.task;
    $('start').innerHTML=icon(f && !f.remaining?'pause':'play',13)+(f?(f.remaining?'继续':'暂停'):'开始');
    $('stop').hidden=!f;
  }
  $('task').oninput=e=>draft.task=e.target.value;
  $('task').onkeydown=e=>{if (e.key==='Enter' && !e.isComposing) $('start').click();};
  $('presets').onclick=e=>{
    if (e.target.dataset.min) api.config({focusMin:+e.target.dataset.min});
    if (e.target.id==='custom') {
      const p=popover(e.target,`<form class="row"><input id="customMin" aria-label="分钟" type="number" min="1" max="180" required value="${c.state.cfg.focusMin}">分钟<button class="chip">确定</button></form>`);
      $('customMin').select();
      one('form',p).onsubmit=ev=>{ev.preventDefault();api.config({focusMin:+$('customMin').value});closePopover();};
    }
  };
  $('start').onclick=()=>{const f=c.state.focus;api.focus(f?f.remaining?'resume':'pause':'start',$('task').value);};
  $('stop').onclick=async()=>{
    if (await confirmAction('结束这次专注？','本次未完成的时间不会计入今日专注。','结束')) api.focus('stop');
  };
  function noteTime() {
    const el=$('schedule');el.innerHTML=icon('clock',16)+(draft.time?(draft.repeat?'每天 ':'')+draft.time:'');
    el.classList.toggle('timed',!!draft.time);
  }
  function notes() {
    const list=noteOrder(c.state.notes);
    $('moreNotes').innerHTML=(draft.expanded?'收起':'全部 '+list.length+' 条')+icon('down',13);
    $('moreNotes').ariaExpanded=String(draft.expanded);
    $('noteList').classList.toggle('expanded',draft.expanded);
    const count=matchMedia('(max-height:559px)').matches?2:3;
    $('noteList').innerHTML=list.map((n,i)=>`<div class="row noteRow ${n.done?'done':''}" data-note="${n.id}" ${!draft.expanded && i>=count?'inert':''}>
      <button class="check" data-op="done" role="checkbox" title="${n.done?'恢复待办':'标记完成'}" aria-checked="${n.done}" aria-label="完成 ${esc(n.text)}">${icon(n.done?'check':'box',15)}</button>
      ${n.id===editing?`<input class="noteEdit" maxlength="80" aria-label="修改便签" value="${esc(n.text)}">
        <button class="icon" data-op="time" title="提醒时间" aria-label="提醒时间">${icon('clock',14)}</button>
        <button class="icon" data-op="save" title="保存" aria-label="保存修改">${icon('check',15)}</button>`:
        `<span class="noteText ellipsis" title="${esc(n.text)}">${n.time?`<time>${n.repeat?'每天 ':''}${n.time}</time>`:''}${esc(n.text)}</span>
        <button class="icon" data-op="edit" aria-label="编辑便签" title="编辑">${icon('edit',14)}</button>`}
      <button class="icon" data-op="delete" title="删除" aria-label="删除便签">${icon('bin',14)}</button></div>`).join('')||'<p class="emptyNote">还没有便签，按回车记下第一笔。</p>';
  }
  $('moreNotes').onclick=()=>{draft.expanded=!draft.expanded;$('noteList').scrollTop=0;notes();};
  $('newNote').value=draft.text;$('newNote').oninput=e=>draft.text=e.target.value;
  $('schedule').onclick=e=>timePicker(e.currentTarget,draft,value=>{Object.assign(draft,value);noteTime();$('newNote').focus();});
  $('jot').onsubmit=async e=>{
    e.preventDefault();
    const r=await api.note('add',{text:draft.text,time:draft.time,repeat:draft.repeat});
    if (r?.error) return toast(r.error);
    Object.assign(draft,{text:'',time:'',repeat:false});
    if (scroller.isConnected) {$('newNote').value='';noteTime();$('newNote').focus();}
  };
  $('noteList').onclick=async e=>{
    const op=e.target.closest('[data-op]')?.dataset.op;
    if (!op) return;
    const row=e.target.closest('[data-note]'),id=row.dataset.note,n=c.state.notes.find(v=>v.id===id);
    if (!n) return;
    if (op==='edit') {editing=id;notes();one('.noteEdit').select();return;}
    if (op==='save' || op==='time') {
      const text=one('input',row).value.trim();
      if (!text) return toast('便签内容不能为空');
      const save=value=>{editing='';api.note('edit',{...n,text,...value});};
      if (op==='time') timePicker(e.target.closest('button'),n,save);else save({});
      return;
    }
    if (op==='delete' && !await confirmAction('删除这条便签？',n.text,'删除')) return;
    editing='';api.note(op,id);
  };
  $('noteList').onkeydown=e=>{
    if (e.target.tagName!=='INPUT' || e.isComposing) return;
    if (e.key==='Enter') one('[data-op=save]',e.target.parentElement).click();
    if (e.key==='Escape') {e.preventDefault();editing='';notes();}
  };
  $('game').onclick=flipGame;
  $('choose').onclick=e=>providerMenu(c,e.currentTarget);
  function update(prev) {
    const {cfg,stats}=c.state,id=cfg.activeProvider;
    $('presence').textContent=presence(c.state);
    $('sign').style.setProperty('--cover','url("'+cover(cfg.cover)+'")');
    $('choose').innerHTML=quota(c.state,id)+icon('down',13);
    $('otherModels').innerHTML=providers.filter(p=>p!==id && p!=='local').map(p=>{
      const q=c.state.providers[p].quota;
      return `<span>${shortNames[p]} ${q.pct==null?'—':q.pct+'%'}</span>`;
    }).join('');
    $('stats').innerHTML=`今日　摸头 ${digits(stats.touch)} · 对话 ${digits(stats.talk)} · 专注 ${digits(stats.focus)} 分 · 翻牌 ${digits(stats.matches)}`;
    updateFocus();music.update();
    if (!prev || JSON.stringify(prev.notes)!==JSON.stringify(c.state.notes)) notes();
  }
  function open(anchor) {
    if (anchor==='game') return flipGame();
    if (anchor==='music') return music.open();
    if (['focus','notes'].includes(anchor)) {
      const el=$(anchor);el.scrollIntoView({block:'nearest'});el.classList.remove('flash');void el.offsetWidth;el.classList.add('flash');
      setTimeout(()=>el.classList.remove('flash'),600);
    }
  }
  const compact=matchMedia('(max-height:559px)');compact.addEventListener('change',notes);
  update();noteTime();
  const timer=setInterval(tick,500);
  return {scroller,update,open,event(type,value){
    if (type==='playback') {music.update();if(value.error) toast(value.error);}
    if (type==='playback'||type==='agent:state') $('presence').textContent=presence(c.state);
  },dispose(){clearInterval(timer);compact.removeEventListener('change',notes);}};
}
