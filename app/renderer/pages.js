import {$,icon,esc} from './ui.js';
import {names,providers,poseForm} from './panel-model.mjs';

export const api=window.desk;
export const one=(selector,root=document)=>root.querySelector(selector);
export const all=(selector,root=document)=>[...root.querySelectorAll(selector)];
export const button=(id,glyph,label,size=17)=>`<button type="button" id="${id}" class="icon" aria-label="${label}" title="${label}">${icon(glyph,size)}</button>`;
export const toggle=(key,label,value)=>`<button class="switch" type="button" role="switch" aria-checked="${!!value}" aria-label="${label}" title="${label}" data-switch="${key}"></button>`;
export const segment=(key,options,value)=>`<div class="segment" data-segment="${key}">${options.map(([v,t])=>`<button type="button" class="chip" data-value="${v}" aria-pressed="${value===v}">${t}</button>`).join('')}</div>`;
export const pad=n=>String(n).padStart(2,'0');
export function slider(key,name,value,min=0,max=1,step=.01) {
  return `<input type="range" aria-label="${name}" data-slider="${key}" min="${min}" max="${max}" step="${step}" value="${value}" style="--v:${100*(value-min)/(max-min)}%">`;
}
export function paintRange(el,value=el.value) {
  el.value=value;el.style.setProperty('--v',100*(el.value-el.min)/(el.max-el.min)+'%');
}
export function quota(state,id,mode='full') {
  const local=id==='local', q=local?{level:'ok',cups:5,pct:100,text:'离线可用'}:state.providers[id].quota;
  const title=[names[id],q.text,q.resetText,q.estimated && q.pct!=null?'按本机用量估算':'',q.lastError].filter(Boolean).join(' · ');
  const text=local?'∞':q.pct==null?'':mode==='full' && q.mode==='api'?q.text:q.pct+'%';
  return `<span class="quota ${mode}" data-level="${q.level}" data-id="${id}" title="${esc(title)}" aria-label="${esc(title)}" style="--p:var(--fs-p-${id})">
    <i class="dot"></i>${mode==='full'?names[id]:''}<span class="cups" aria-hidden="true">${Array.from({length:5},(_,i)=>`<i class="${i<q.cups?'on':''}"></i>`).join('')}</span><span class="pct">${esc(text)}</span>
  </span>`;
}
export function chooseProvider(c,id) {
  closePopover();
  if (id!=='local' && c.state.providers[id].quota.pct==null) {
    c.go('settings#models',id);
    toast('先接入 '+names[id]+'，再请她来吧台');
    return;
  }
  if (id!==c.state.cfg.activeProvider) return api.config({activeProvider:id});
}
export function providerMenu(c,anchor) {
  const el=popover(anchor,providers.map(id=>`<button data-provider="${id}">${names[id]}${quota(c.state,id,'short')}</button>`).join('')+
    `<button id="modelSetup">${icon('gear',15)} 大模型与订阅接入 ${icon('right',14)}</button>`);
  el.onclick=e=>{
    const id=e.target.closest('[data-provider]')?.dataset.provider;
    if (id) chooseProvider(c,id);
    else if(e.target.closest('#modelSetup')) c.go('settings#models');
  };
}
let toastTimer;
export function toast(text) {
  const el=$('toast');el.textContent=text;el.hidden=false;
  el.getAnimations().forEach(a=>{a.cancel();a.play();});
  clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.hidden=true,2200);
}
export function confirmAction(title,detail,label='确认') {
  const d=$('confirm');
  d.innerHTML=`<form method="dialog"><h3>${esc(title)}</h3><p>${esc(detail)}</p>
    <div class="row"><button class="btn-secondary" value="cancel" autofocus>取消</button><button class="btn-primary" value="ok">${label}</button></div></form>`;
  d.returnValue='';d.showModal();
  return new Promise(resolve=>d.onclose=()=>resolve(d.returnValue==='ok'));
}
export function closePopover() {
  const p=$('popover');p.hidden=true;p.onclick=null;p.replaceChildren();
}
export function popover(anchor,html) {
  closePopover();
  const el=$('popover');el.innerHTML=html;el.hidden=false;
  const b=anchor.getBoundingClientRect();
  el.style.left=Math.min(innerWidth-el.offsetWidth-12,Math.max(12,b.left))+'px';
  el.style.top=Math.max(8,b.bottom+el.offsetHeight+8>innerHeight?b.top-el.offsetHeight-6:b.bottom+6)+'px';
  return el;
}
export function timePicker(anchor,value,apply,required=false) {
  const el=popover(anchor,`<form class="timePicker">
    <div class="row"><label for="dueTime">提醒时间</label><input id="dueTime" type="time" required value="${esc(value.time||'')}"></div>
    <label class="row"><input type="checkbox" ${value.repeat?'checked':''}>每天重复</label>
    <div class="row">${required?'':'<button type="button" class="chip">不提醒</button>'}<button class="btn-primary">确定</button></div></form>`);
  const save=data=>{closePopover();apply(data);};
  one('form',el).onsubmit=e=>{e.preventDefault();save({time:$('dueTime').value,repeat:one('[type=checkbox]',el).checked});};
  const clear=one('.chip',el);if (clear) clear.onclick=()=>save({time:'',repeat:false});
}
let sheetEnd,returnFocus;
export function closeSheet(immediate=false) {
  const s=$('sheet');
  if (s.hidden) return;
  clearTimeout(sheetEnd);
  const finish=()=>{
    s.hidden=true;s.classList.remove('leaving');s.replaceChildren();delete s.dataset.kind;
    for(const id of ['bar','tabs','view']) $(id).inert=false;
    if (returnFocus?.isConnected) returnFocus.focus({preventScroll:true});
  };
  if (immediate) finish();
  else {s.classList.add('leaving');sheetEnd=setTimeout(finish,document.body.classList.contains('reduced')?1:200);}
}
export function sheet(kind,title,html) {
  closePopover();closeSheet(true);returnFocus=document.activeElement;
  const s=$('sheet');s.dataset.kind=kind;s.hidden=false;
  for(const id of ['bar','tabs','view']) $(id).inert=true;
  s.innerHTML=`<section role="dialog" aria-modal="true" aria-label="${title}" class="drawer">
    <button id="handle" aria-label="收起抽屉"></button><header class="row"><h2>${title}</h2>${button('dismiss','close','关闭抽屉')}</header>
    <div id="sheetBody">${html}</div></section>`;
  $('dismiss').onclick=()=>closeSheet();$('dismiss').focus({preventScroll:true});
  s.onclick=e=>{if(e.target===s) closeSheet();};
  const handle=$('handle');
  handle.onclick=e=>{if (!e.detail) closeSheet();};
  handle.onpointerdown=e=>{
    handle.setPointerCapture(e.pointerId);
    handle.onpointerup=up=>{const dy=up.clientY-e.clientY;if (dy>80 || Math.abs(dy)<6) closeSheet();};
  };
  return $('sheetBody');
}
let preview=0;
export async function playPose(c,id,lock=false) {
  const request=++preview,form=poseForm(id),cfg=c.state.cfg;
  if (form==='chibi' && !c.chibi[id]) return toast('Q 版动作尚未就绪');
  const change=cfg.form!==form;
  if (change || lock) await api.config({form,...(lock?{lockedPose:id}:change?{lockedPose:''}:{})});
  if (change) await new Promise(resolve=>setTimeout(resolve,cfg.reduced?30:460));
  if (request===preview && c.state.cfg.form===form) await api.act('pose',id);
}
