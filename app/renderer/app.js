import {$,icon,duration,remaining,providerName} from './ui.js';
import {stage} from './stage.js';
import {createMusic} from './sound.js';
import {chime,reduced} from './rig.js';

const api=window.desk,init=await api.init();
let state=init.state,holding,lastTap,recent=[],lastHit=false,lastPoint,hideHover,bunnyTimer,wheelTimer,zoomTimer;
const now=()=>state,cfg=()=>state.cfg;
const music=createMusic(init.music,now),pet=stage(init,now,music);
const body=document.body,figure=$('figure'),base=$('base'),ring=$('ring'),quick=$('quickChat');
const prompt=$('prompt'),label=ring.querySelector('output'),systemMotion=matchMedia('(prefers-reduced-motion:reduce)');
const clamp=(x,l,h)=>Math.min(h,Math.max(l,x));
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const isQ=()=>cfg().form==='chibi';
let ringOpen=false,ringTimer,exitTimer,ringPose='',ringX,ringY,ringVersion=0;
let attachment='',blurTimer,quickOpen=false,submitting=false,clipboardBusy=false;
let pressTimer,confirmTimer,confirmStop=false,consumed=null,zoom=0;

function title(btn,text) {btn.title=text;btn.setAttribute('aria-label',text);}
function button(btn,name,size,extra='') {
  if (btn.dataset.icon===name+extra) return;
  btn.dataset.icon=name+extra;
  btn.innerHTML=(name==='eq'?'<span class="eq"><i></i><i></i><i></i><i></i></span>':icon(name,size))+extra;
}
function badge() {
  const f=state.focus,playing=music.playing(),c=cfg();
  const pct=f?clamp(100-remaining(f)*100000/f.duration,0,100)+'%':'0%';
  body.classList.toggle('timing',!!f);
  $('name').textContent=zoom?zoom+'px':f?(f.remaining?'Ⅱ ':'')+duration(remaining(f)):
    body.classList.contains('working')?'调酒中…':isQ()?'✚ F·S':'Femme Soule';
  $('progress').style.width=pct;$('progress').hidden=!f;
  $('model').textContent='✚ '+providerName(c.activeProvider);
  quick.classList.toggle('long-name',['deepseek','gemini'].includes(c.activeProvider));
  const dock={
    music:[playing?'eq':'music',playing,'播放或暂停 · 长按下一首'],
    mute:[c.muted?'mute':'volume',c.muted,(c.muted?'取消静音':'静音')+' · '+c.hotkeys.mute.replace(/CommandOrControl|CmdOrCtrl/i,'Ctrl')],
    quiet:['moon',c.quiet,c.quiet?'取消勿扰':'勿扰'],
    peek:['edge-peek',!!c.peek,c.peek?'离开屏幕边缘':'贴边探头']
  };
  for (const btn of $('dock').querySelectorAll('button')) {
    const [name,on,text]=dock[btn.dataset.do];
    button(btn,name,16);btn.setAttribute('aria-pressed',on);title(btn,text);
  }
  const nodes={
    chat:['speech-cross','快聊 · 双击'],
    focus:['hourglass',f?(f.remaining?'继续专注':'暂停专注')+' · 长按结束':'专注 '+c.focusMin+' 分钟','<i class="prog"></i>'],
    sleep:[state.sleeping?'sun':'moon-z',state.sleeping?'叫醒她':'打个盹'],
    lock:['pin-lock',c.lockedPose?'解锁姿势':'锁定姿势'],
    form:['mask-swap',isQ()?'换成 2D':'换成 Q 版','<em>'+(isQ()?'Q':'2D')+'</em>']
  };
  for (const btn of ring.querySelectorAll('.node')) {
    const [name,text,extra]=nodes[btn.dataset.ring];
    button(btn,name,18,extra);
    title(btn,text);
    const on=btn.dataset.ring==='lock'?!!c.lockedPose:btn.dataset.ring==='sleep' && state.sleeping;
    btn.classList.toggle('on',on);
    if (['sleep','lock'].includes(btn.dataset.ring)) btn.setAttribute('aria-pressed',on);
  }
  ring.style.setProperty('--p',pct);
}
function prefs(value) {
  const old=state.cfg;
  state=value;
  body.classList.toggle('simple',cfg().simple);
  body.classList.toggle('reduced',cfg().reduced || systemMotion.matches);
  if (cfg().passthrough && !old.passthrough) {closeRing();closeQuick();cursor(null);}
  music.volume();pet.prefs(old);badge();
}
function zone(x,y) {
  const inside=el=>{const b=el.getBoundingClientRect();return x>=b.left && x<b.right && y>=b.top && y<b.bottom;};
  if (!$('bunny').hidden && inside($('bunny'))) return 'bunny';
  if (!body.dataset.peek && inside(base)) return 'base';
  const r=figure.getBoundingClientRect(),u=(x-r.x)/r.width,v=(y-r.y)/r.height;
  if (!pet.hit(u,v)) return '';
  const side=Math.abs(u-.5);
  if (v<.19 && side>.10) return 'horn';
  if (v<(isQ() ? .32 : .20)) return 'head';
  if (v<.5 && side>.18) return 'ear';
  if (v<(isQ() ? .59 : .44)) return 'face';
  return 'chat';
}
function cursor(p) {
  lastPoint=p;
  if (holding) return;
  if (ringOpen) {
    if (p && Math.abs(p.x-ringX)<=81 && p.y>=ringY-81 && p.y<=ringY+109) {
      clearTimeout(exitTimer);exitTimer=null;
    } else if (!exitTimer) exitTimer=setTimeout(()=>closeRing(),700);
    return;
  }
  const part=p && !cfg().passthrough && !pet.morphing && !quickOpen && zone(p.x,p.y);
  if (lastHit!==!!part || part) {lastHit=!!part;api.interactive(lastHit);}
  pet.rig.aim(part && part!=='base'?p.x:null);
  if (part) {
    clearTimeout(hideHover);hideHover=null;body.classList.add('hover');
  } else if (!hideHover) hideHover=setTimeout(()=>{body.classList.remove('hover');hideHover=null;},220);
}
function end(event) {
  const d=holding;
  if (!d) return;
  holding=null;clearTimeout(d.timer);
  pet.rig.stroke(false);
  if (d.drag) {
    api.drag(false);
  } else if (event?.type==='pointerup') {
    if (d.zone==='base') return api.open(state.focus?'focus':'home');
    if (d.zone==='bunny') {$('bunny').hidden=true;return api.act('bunny');}
    if (d.stroke) return;
    const t=performance.now();
    if (lastTap && t-lastTap.time<290 && Math.hypot(lastTap.x-d.x,lastTap.y-d.y)<14) {
      lastTap=null;openQuick();return;
    }
    lastTap={time:t,x:d.x,y:d.y};
    recent=recent.filter(x=>t-x<3600);recent.push(t);
    api.act(recent.length>3?'repeat':d.zone);
  }
  cursor(lastPoint);
}
window.addEventListener('pointerdown',e=>{
  if (e.button!==0 || holding || pet.morphing) return;
  const btn=e.target.closest('button');
  if (ringOpen && !btn?.dataset.ring) {closeRing();return;}
  if (quickOpen && !e.target.closest('#quickChat')) {closeQuick();return;}
  if (btn || quickOpen || cfg().passthrough) return;
  const x=e.clientX,y=e.clientY,part=zone(x,y);
  if (!part) return;
  holding={x,y,sx:e.screenX,sy:e.screenY,zone:part};
  if (part!=='base') pet.rig.touch(part,x,y);
  if (part==='head') holding.timer=setTimeout(()=>{
    if (!holding || holding.drag) return;
    holding.stroke=true;pet.rig.stroke(true);api.act('stroke');
  },520);
  document.documentElement.setPointerCapture(e.pointerId);
  api.interactive(true);
});
window.addEventListener('pointermove',e=>{
  if (!holding) return cursor({x:e.clientX,y:e.clientY});
  if (holding.stroke) return pet.rig.aim(e.clientX);
  if (holding.drag || Math.hypot(e.screenX-holding.sx,e.screenY-holding.sy)<6) return;
  holding.drag=true;clearTimeout(holding.timer);lastTap=null;
  pet.lift({vx:0,vy:0});api.drag({x:holding.x,y:holding.y});
});
for (const type of ['pointerup','pointercancel','lostpointercapture']) window.addEventListener(type,end);
window.addEventListener('contextmenu',e=>{
  e.preventDefault();
  if (ringOpen) return closeRing();
  if (!holding && !pet.morphing && !quickOpen && zone(e.clientX,e.clientY)) openRing(e.clientX,e.clientY);
});
window.addEventListener('wheel',e=>{
  if (holding || quickOpen || ringOpen || pet.morphing || !zone(e.clientX,e.clientY)) return;
  e.preventDefault();
  const q=isQ(),field=q?'chibiSize':'size';
  clearTimeout(wheelTimer);clearTimeout(zoomTimer);
  zoom=clamp((zoom || cfg()[field])+(e.deltaY>0?-1:1)*(q?8:16),q?120:160,q?260:520);
  body.classList.add('zoom');badge();
  wheelTimer=setTimeout(()=>api.config({[field]:zoom}),48);
  zoomTimer=setTimeout(()=>{zoom=0;body.classList.remove('zoom');badge();},900);
},{passive:false});

function closeRing(keepFocus=false) {
  if (!ringOpen) return;
  ringOpen=false;ringVersion++;confirmStop=false;
  clearTimeout(exitTimer);exitTimer=null;clearTimeout(pressTimer);clearTimeout(confirmTimer);
  ring.className='closing';ringTimer=setTimeout(()=>{ring.hidden=true;ring.className='';},reduced()?0:115);
  pet.menu(false);
  if (!keepFocus) api.petFocus(false);
  cursor(lastPoint);
}
async function openRing(x,y) {
  const version=++ringVersion;
  ringOpen=true;lastTap=null;ringPose=pet.pose;
  clearTimeout(ringTimer);clearTimeout(hideHover);
  body.classList.remove('hover');pet.rig.aim(null);
  const peek=body.dataset.peek;
  api.interactive(true);
  const fade=$('talk').classList.contains('show');
  pet.menu(true);
  await api.petFocus(true,'ring');
  if (!reduced() && (fade || peek)) await wait(peek?320:110);
  if (version!==ringVersion) return;
  ringX=clamp(x,85,innerWidth-85);
  ringY=clamp(y,85,Math.max(85,base.getBoundingClientRect().top-113));
  ring.style.setProperty('--cx',ringX+'px');ring.style.setProperty('--cy',ringY+'px');
  label.textContent='群魔殿';
  ring.hidden=false;ring.className='';void ring.offsetWidth;ring.className='open';
  chime(now());
}
function ringHover(e) {
  const btn=e.target.closest('button');
  if (btn && !confirmStop) label.textContent=btn.title;
}
ring.addEventListener('pointerover',ringHover);ring.addEventListener('focusin',ringHover);
function press(e) {
  clearTimeout(pressTimer);consumed=null;
  const btn=e.target.closest('button');
  if (e.button!==0 || !btn) return;
  const music=btn.dataset.do==='music',focus=btn.dataset.ring==='focus' && state.focus;
  if (!music && !focus) return;
  pressTimer=setTimeout(()=>{
    consumed=btn;
    if (music) api.music('next');
    else {
      confirmStop=true;label.textContent='再点一次结束专注';
      confirmTimer=setTimeout(()=>{confirmStop=false;label.textContent=btn.title;},3000);
    }
  },music?400:450);
}
for (const el of [ring,$('dock')]) {
  el.addEventListener('pointerdown',press);
  for (const type of ['pointerup','pointercancel','pointerleave']) el.addEventListener(type,()=>clearTimeout(pressTimer));
}
ring.onclick=e=>{
  const btn=e.target.closest('button'),cmd=btn?.dataset.ring;
  if (!cmd || consumed===btn || !ringOpen) return;
  const stop=confirmStop,pose=ringPose;
  closeRing(cmd==='chat');chime(now(),true);
  if (cmd==='panel') api.open('home');
  if (cmd==='chat') openQuick();
  if (cmd==='focus') api.focus(stop?'stop':state.focus?(state.focus.remaining?'resume':'pause'):'start');
  if (cmd==='sleep') api.act('sleep');
  if (cmd==='lock') api.config({lockedPose:cfg().lockedPose?'':pose});
  if (cmd==='form') api.config({form:isQ()?'2d':'chibi'});
};
$('dock').onclick=e=>{
  const btn=e.target.closest('button'),cmd=btn?.dataset.do;
  if (!cmd || consumed===btn) return;
  if (cmd==='music') api.music('toggle');
  if (cmd==='mute') api.config({muted:!cfg().muted});
  if (cmd==='quiet') api.config({quiet:!cfg().quiet});
  if (cmd==='peek') api.peek();
};

function resizeInput() {
  prompt.style.height='auto';
  prompt.style.height=clamp(prompt.scrollHeight,36,80)+'px';
  $('talk').style.setProperty('--chat-height',($('talk').offsetHeight+20)+'px');
}
function attachmentLabel() {
  const btn=$('attach'),chars=Array.from(attachment);
  const text=attachment?'已附 '+chars.length+' 字「'+chars.slice(0,12).join('')+(chars.length>12?'…':'')+'」 ×':'读剪贴板';
  btn.innerHTML=icon('clipboard',13)+'<span></span>';
  btn.lastElementChild.textContent=text;
  btn.classList.toggle('attached',!!attachment);
  title(btn,attachment?'移除附件 · '+text:'读剪贴板');
}
function closeQuick(preserve=false) {
  if (!quickOpen) return;
  quickOpen=false;clearTimeout(blurTimer);
  if (!preserve) {prompt.value='';attachment='';attachmentLabel();pet.bubble.hide();}
  api.petFocus(false);cursor(lastPoint);
}
async function openQuick() {
  if (submitting || pet.morphing) return;
  closeRing(true);lastTap=null;
  quickOpen=true;pet.quick();
  clearTimeout(hideHover);body.classList.remove('hover');pet.rig.aim(null);
  attachmentLabel();resizeInput();
  await api.petFocus(true);
  if (quickOpen) prompt.focus();
}
$('send').innerHTML=icon('send',18);
$('expand').innerHTML=icon('expand',13)+'<span>展开到对话</span>';
$('expand').onclick=()=>{
  const payload={text:prompt.value,attachment};
  closeQuick();api.expandChat(payload);
};
$('attach').onclick=async()=>{
  if (clipboardBusy) return;
  clipboardBusy=true;
  try {
    if (attachment) attachment='';
    else {
      const value=await api.clipboard();
      if (!quickOpen || value==null) return;
      attachment=value;
    }
    attachmentLabel();
    if (!attachment) prompt.focus();
  } finally {clipboardBusy=false;}
};
prompt.oninput=resizeInput;
quick.onsubmit=async e=>{
  e.preventDefault();
  const text=prompt.value.trim();
  if (!text || submitting) return;
  const payload={text,attachment};submitting=true;
  closeQuick(true);
  prompt.value='';attachment='';attachmentLabel();
  pet.bubble.display('…','',50000);
  try {
    const result=await api.chat(payload);
    if (result?.error && !result.line) pet.bubble.notice(result.error);
  } catch {pet.bubble.notice('刚才那句没听清……');}
  finally {submitting=false;}
};
window.addEventListener('keydown',e=>{
  if (e.isComposing) return;
  if (e.key==='Escape') {closeRing();closeQuick();}
  if (quickOpen && e.target===prompt && e.key==='Enter' && !e.shiftKey) {e.preventDefault();quick.requestSubmit();}
});
window.addEventListener('blur',()=>{
  if (ringOpen) closeRing();
  if (!quickOpen) return;
  $('talk').classList.add('dim');
  clearTimeout(blurTimer);
  blurTimer=setTimeout(()=>{if (!clipboardBusy && !prompt.value && !attachment) closeQuick();},5000);
});
window.addEventListener('focus',()=>{clearTimeout(blurTimer);$('talk').classList.remove('dim');});

api.on('state',prefs);
api.on('layout',pet.layout);
api.on('cursor',cursor);
api.on('dragMotion',pet.lift);
api.on('dragEnd',({flying,vy,peek})=>{
  if (holding) clearTimeout(holding.timer);
  holding=null;pet.lift(null);
  if (!flying) {
    pet.rig.land(vy);
    if (!peek && !state.focus && !cfg().quiet && Math.random()<.4) api.act('drag');
  }
});
api.on('walk',pet.walk);
api.on('land',pet.rig.land);
api.on('peek',side=>{if (side) body.dataset.peek=side;else delete body.dataset.peek;pet.rig.start();});
api.on('morph',()=>{closeQuick();closeRing();pet.morph();});
api.on('chibi',pet.chibi);
api.on('agent:state',v=>{pet.setAgent(v);badge();});
api.on('quickChat',openQuick);
api.on('notice',s=>pet.bubble.notice(s));
api.on('music',m=>{music.command(m);setTimeout(badge,120);});
api.on('visible',v=>{
  if (!v) {end();closeQuick();closeRing();$('bunny').hidden=true;}
  pet.setVisible(v);
});
api.on('sleep',pet.setSleep);
api.on('line',line=>{
  if (quickOpen || ringOpen) {api.status(true);return;}
  pet.perform(line);
});
api.on('bunny',()=>{
  clearTimeout(bunnyTimer);$('bunny').hidden=false;
  bunnyTimer=setTimeout(()=>$('bunny').hidden=true,34000);
});
api.on('guide',()=>{
  api.first();
  pet.perform({kind:'guide',pose:2,text:'群魔殿开门啦。右键点单，双击聊聊？'});
});
systemMotion.onchange=()=>{api.reduced(systemMotion.matches);prefs(state);pet.refreshMotion();};
api.reduced(systemMotion.matches);
pet.layout(init.layout);prefs(state);
setInterval(badge,1000);
await pet.init();
pet.setAgent(state.agent);
await api.ready();
