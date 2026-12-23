import {$,icon,soulCross,soulState} from './ui.js';
import {api,all,one,button,closeSheet,closePopover,toast} from './pages.js';
import {tabs,route} from './panel-model.mjs';
import {mountBar} from './bar.js';
import {mountChat,chatSession} from './chat.js';
import {mountArchive} from './archive.js';
import {mountSettings} from './settings.js';

const mounts={bar:mountBar,chat:mountChat,archive:mountArchive,settings:mountSettings};
const labels=['吧台','对话','典藏','设置'],icons=['cocktail','speech-cross','record','gear-cross'];
const main=one('main'),view=$('view'),positions=new Map();
const c={...await api.init(),go,chat:chatSession(),positions};
let current='',page,closed=false;
$('bar').insertAdjacentHTML('beforeend',soulCross('soulMini')+button('pin','pin','固定面板',16)+button('close','close','关闭面板',16));
$('tabs').innerHTML=tabs.map((id,i)=>`<button role="tab" id="tab-${id}" aria-label="${labels[i]}" aria-controls="view" data-tab="${id}" title="${labels[i]}  Ctrl+${i+1}">${icon(icons[i])}<span>${labels[i]}</span></button>`).join('')+'<i id="tabInk"></i>';
$('pin').onclick=()=>api.config({pin:!c.state.cfg.pin});
$('close').onclick=()=>api.close();
const tabButtons=all('[role=tab]');
for (const el of tabButtons) el.onclick=()=>go(el.dataset.tab,null,true);
function shell() {
  $('pin').setAttribute('aria-pressed',c.state.cfg.pin);
  document.body.classList.toggle('reduced',c.state.cfg.reduced || matchMedia('(prefers-reduced-motion: reduce)').matches);
  soulState($('soulMini'),c.state.agent.state);
}
function go(target,provider=null,fromTabs=false) {
  closePopover();closeSheet(true);
  const {tab,anchor}=fromTabs?{tab:target,anchor:''}:route(target,c.state.cfg.lastTab);
  const index=tabs.indexOf(tab);
  if (tab!==current) {
    if (page) {
      positions.set(current,page.scroller?.scrollTop||0);
      page.dispose?.();
    }
    view.style.setProperty('--dir',index>=tabs.indexOf(current)?1:-1);
    current=tab;
    tabButtons.forEach((btn,i)=>{
      btn.setAttribute('aria-selected',index===i);btn.tabIndex=index===i?0:-1;
    });
    $('tabInk').style.setProperty('--ti',index);
    view.dataset.tab=tab;
    view.setAttribute('aria-labelledby','tab-'+tab);
    view.classList.remove('enter');
    view.replaceChildren();
    page=mounts[tab](c,view);
    if (page.scroller && positions.has(tab)) page.scroller.scrollTop=positions.get(tab);
    void view.offsetWidth;view.classList.add('enter');
    if (c.state.cfg.lastTab!==tab) api.config({lastTab:tab});
  }
  if (anchor) page.open?.(anchor,provider);
  if (target==='home') page.scroller.scrollTop=0;
  if (tab==='chat' && !fromTabs) $('message').focus();
}
document.addEventListener('pointerdown',e=>{
  if (!$('popover').hidden && !e.target.closest('#popover')) closePopover();
},true);
document.addEventListener('keydown',e=>{
  if (e.isComposing || $('confirm').open || e.defaultPrevented) return;
  if (e.key==='Escape') {
    if (!$('popover').hidden) closePopover();
    else if (!$('sheet').hidden) closeSheet();
    else api.close();
    return;
  }
  let i=-1;
  if (e.ctrlKey && /^[1-4]$/.test(e.key)) i=Number(e.key)-1;
  else if (e.target.closest('[role=tablist]') && ['ArrowLeft','ArrowRight'].includes(e.key))
    i=(tabs.indexOf(current)+(e.key==='ArrowLeft'?3:1))%4;
  if(i>=0) {e.preventDefault();go(tabs[i],null,true);tabButtons[i].focus();}
});
api.on('open',target=>{
  const refresh=closed;
  closed=false;main.classList.remove('closing');go(target);
  if (refresh) page.update?.(c.state);
});
api.on('closing',()=>main.classList.add('closing'));
api.on('closed',()=>{
  closed=true;closeSheet(true);closePopover();$('confirm').close();
  for(const el of all('input[type=password]')) el.value='';
});
api.on('state',state=>{
  const prev=c.state;c.state=state;
  if (prev.cfg.activeProvider!==state.cfg.activeProvider) c.chat.switched(state.cfg.activeProvider);
  shell();page?.update?.(prev);
});
api.on('draft',draft=>{c.chat.draft=draft;go('chat');page.draft();});
api.on('quickReply',item=>{
  c.chat.reply(item);
  if (current==='chat') page.messages();else positions.delete('chat');
});
for (const type of ['playback','voiceProgress','stageClip','agent:state']) api.on(type,value=>{
  c.state[type==='agent:state'?'agent':type]=value;
  if (type==='agent:state') shell();
  if (!closed) page?.event?.(type,value);
});
api.on('stamp',key=>{if (current==='archive') page.stamp?.(key);});
window.addEventListener('unhandledrejection',e=>{console.error(e.reason);toast('操作未完成，请稍后重试');});
shell();go('resume');await api.ready();
