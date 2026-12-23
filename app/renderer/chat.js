import {$,esc,cover,icon,soulCross,soulState} from './ui.js';
import {api,one,all,button,quota,chooseProvider,timePicker,playPose,toast} from './pages.js';
import {names,providers} from './panel-model.mjs';

export function chatSession() {
  return {
    draft:{text:'',attachment:''},pending:false,log:[],notify:null,
    push(row) {this.log.push(row);if (this.log.length>120) this.log.shift();},
    switched(id) {this.push({system:'换成 '+names[id]+' 招待你'});this.notify?.();},
    reply({text,line,error,online,cancelled}) {
      if (text) this.push({mine:true,text});
      if (line) this.push({...line,error,online});
      else if (cancelled || error) this.push({system:cancelled?'已取消':error});
    }
  };
}
function lockTarget(c,line) {
  if (c.state.cfg.form==='chibi') return 'CHIBI_HAPPY';
  if (c.clips[line.action]) return line.action;
  return 'STANDBY_A_TYPEA_'+String(line.pose || 1).padStart(2,'0');
}
const portrait=`<img class="avatar" alt="梵·醺儿" src="${cover(10)}">`;
function bubble(row,index) {
  if (row.system) return `<div class="system"><i class="seam"></i>${esc(row.system)}<i class="seam"></i></div>`;
  const text=`<p><span class="pageViewport"><span class="pageText">${esc(row.text)}</span></span></p>`;
  if (row.mine) return `<div class="msg mine"><div class="words">${text}</div></div>`;
  return `<div class="msg her">${portrait}<div class="words">${text}
    ${row.error?`<small class="warning">${esc(row.error)}${row.online?'':' · 已用本地原声回复'}</small>`:''}
    <div class="msgActions">${row.voice?`<button data-replay="${esc(row.voice)}">${icon('play',11)}重播原声</button>`:''}
    <button data-lock-index="${index}">${icon('lock',13)}锁定此姿势</button></div></div></div>`;
}
// Measure the rendered lines, including explicit breaks and mixed Chinese/Japanese text.
function pageMessages(scroller) {
  const long=all('.pageText',scroller).map(el=>[el,Math.ceil((el.offsetHeight-1)/(4*parseFloat(getComputedStyle(el).lineHeight)))]);
  for (const [el,count] of long) {
    if (count<=1) continue;
    const controls=document.createElement('div');
    controls.className='messagePages';
    controls.innerHTML=`<button class="icon" title="上一页" aria-label="上一页">${icon('back',14)}</button><small></small><button class="icon" title="下一页" aria-label="下一页">${icon('right',14)}</button>`;
    const [prev,next]=all('button',controls);
    let current=0;
    function show(index) {
      current=index;
      el.style.translate='0 '+(-4*index)+'lh';
      one('small',controls).textContent=(index+1)+' / '+count;
      prev.disabled=!index;next.disabled=index===count-1;
    }
    prev.onclick=()=>show(current-1);next.onclick=()=>show(current+1);
    el.closest('p').after(controls);show(0);
  }
}
export function mountChat(c,view) {
  const session=c.chat;
  if (!session.log.length) session.push({text:'欢迎光临。今天，想来点什么？',pose:1});
  view.innerHTML=`<div id="providers">${providers.map(id=>`<button data-provider="${id}"><span>${names[id]}</span><span class="badge"></span></button>`).join('')}</div>
    <div id="log" class="scroll" role="log" aria-live="polite"></div>
    <div class="composer"><div id="chatTools">
      ${[['attach','clipboard','读剪贴板'],['noteReply','quill','记入便签'],['remindReply','box','设为待办'],['copyReply','copy','复制']].map(([id,g,t])=>`<button class="chip" id="${id}">${icon(g,14)}${t}</button>`).join('')}
    </div><div id="attachment" hidden></div>
    <form class="row" id="chatForm"><textarea rows="1" id="message" maxlength="300" aria-label="消息" placeholder="说点什么……"></textarea>
      <button class="btn-primary" id="send" title="发送 · Enter" aria-label="发送">${icon('send',18)}</button></form></div>`;
  const input=$('message'),scroller=$('log');
  function update() {
    for (const el of all('#providers button')) {
      const id=el.dataset.provider;
      el.ariaPressed=String(c.state.cfg.activeProvider===id);
      el.classList.toggle('unconfigured',id!=='local' && c.state.providers[id].quota.pct==null);
      one('.badge',el).innerHTML=quota(c.state,id,'micro');
    }
  }
  $('providers').onclick=e=>{
    const id=e.target.closest('[data-provider]')?.dataset.provider;
    if (id) chooseProvider(c,id);
  };
  function pulse() {
    if ($('waitingSoul')) soulState($('waitingSoul'),['streaming','working','waiting'].includes(c.state.agent.state)?c.state.agent.state:'thinking');
  }
  function messages() {
    const log=session.log;
    scroller.innerHTML=log.map(bubble).join('')+(session.pending?`<div class="msg her pending"><span class="orbit">${portrait}${soulCross('waitingSoul')}</span>
      <p>正在调一杯<i class="caret"></i></p><button class="chip" id="cancelChat">取消</button></div>`:'');
    pageMessages(scroller);pulse();$('send').disabled=session.pending;
    scroller.scrollTop=scroller.scrollHeight;
  }
  scroller.onclick=e=>{
    const btn=e.target.closest('button');
    if (!btn) return;
    if (btn.id==='cancelChat') {btn.disabled=true;api.cancelChat();}
    if (btn.dataset.replay) api.act('voice',btn.dataset.replay);
    if (btn.dataset.lockIndex!=null) {
      const id=lockTarget(c,session.log[+btn.dataset.lockIndex]);
      if (c.clips[id] || c.chibi[id]) playPose(c,id,true).then(()=>toast('已锁定，可在典藏中解锁'));
    }
  };
  function resize() {
    input.style.height='auto';input.style.height=Math.min(104,input.scrollHeight+2)+'px';
  }
  function draft() {
    const {text,attachment}=session.draft;
    input.value=text;resize();
    $('attachment').hidden=!attachment;
    $('attachment').innerHTML=attachment?`${icon('clipboard',15)}剪贴板 · ${Array.from(attachment).length} 字${button('detach','close','移除剪贴板附件',14)}`:'';
    if (attachment) $('detach').onclick=()=>{session.draft.attachment='';draft();input.focus();};
  }
  input.oninput=()=>{session.draft.text=input.value;resize();};
  input.onkeydown=e=>{
    if (e.key==='Enter' && !e.shiftKey && !e.isComposing) {e.preventDefault();$('chatForm').requestSubmit();}
  };
  $('chatForm').onsubmit=async e=>{
    e.preventDefault();
    const text=input.value.trim(),attachment=session.draft.attachment;
    if (!text || session.pending) return;
    session.draft={text:'',attachment:''};session.pending=true;
    session.push({mine:true,text});draft();messages();input.focus();
    try {
      const result=await api.chat({text,attachment});
      session.reply(result || {error:'没有收到回复'});
      if (result?.busy && !session.draft.text && !session.draft.attachment) {
        session.draft={text,attachment};if(input.isConnected) draft();
      }
    } catch {session.push({system:'发送失败，请稍后重试'});}
    finally {session.pending=false;session.notify?.();}
  };
  $('attach').onclick=async()=>{
    const text=await api.clipboard();
    if (text===null) return;
    if (!text) return toast('剪贴板里没有文字');
    session.draft.attachment=text;
    if (input.isConnected) {draft();input.focus();}
  };
  let selected='';
  $('chatTools').onmousedown=e=>{
    const selection=getSelection();
    selected=scroller.contains(selection.anchorNode)?selection.toString().trim():'';
    e.preventDefault();
  };
  function lastText() {
    const t=selected || session.log.findLast(m=>!m.mine && m.text)?.text;
    selected='';if (!t) toast('还没有可以使用的回复');
    return t;
  }
  $('copyReply').onclick=async()=>{
    const text=lastText();if(text) {await api.copyText(text);toast('已复制');}
  };
  function noteHandler(reminder) {
    return e=>{
      const text=lastText();if (!text) return;
      const save=async time=>{
        const result=await api.note('add',{text,...time});
        toast(result?.error || (text.length>80?'已记下前 80 字':reminder?'已设提醒':'记下了'));
      };
      if (reminder) timePicker(e.currentTarget,{},save,true);else save({});
    };
  }
  $('noteReply').onclick=noteHandler(false);$('remindReply').onclick=noteHandler(true);
  session.notify=messages;update();draft();messages();
  return {scroller,messages,draft,update,event(type){if (type==='agent:state') pulse();},dispose(){session.notify=null;}};
}
