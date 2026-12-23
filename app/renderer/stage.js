import {createRig,reduced} from './rig.js';
import {createBubble} from './bubble.js';

// The old picture stays on screen until its successor has a decoded frame.
// Every outstanding wait belongs to one AbortSignal, including media errors.
const $ = id => document.getElementById(id);
const path = file => '../assets/'+file;
const nameOf = n => 'STANDBY_A_TYPEA_'+String(n).padStart(2,'0');
const pick = a => a[Math.floor(Math.random()*a.length)];
const root = document.body;
const channels = [...document.querySelectorAll('#figure video')];
const mouth = $('mouth');
const onEnd = (element,event,ms,signal) => new Promise(resolve=>{
  if (signal.aborted) return resolve(false);
  const finish = e => {
    clearTimeout(timer);
    signal.removeEventListener('abort',finish);
    element?.removeEventListener(event,finish);
    element?.removeEventListener('error',finish);
    resolve(!signal.aborted && e?.type!=='error');
  };
  const timer = setTimeout(finish,ms);
  signal.addEventListener('abort',finish,{once:true});
  element?.addEventListener(event,finish,{once:true});
  element?.addEventListener('error',finish,{once:true});
});
const wait = (ms,signal)=>onEnd(null,null,ms,signal);

const warm=[nameOf(1),nameOf(2),nameOf(4),'STANDBY_A_TYPEA_MABATAKI'];
export function stage({clips,allVoices,chibi,actions}, now, sound) {
  const voiceMap=new Map(allVoices.map(v=>[v.id,v]));
  const rig=createRig(now),bubble=createBubble(),figure=$('figure');
  const masks=new Map(),blobs=new Map(),retiring=new WeakMap();
  let active=channels[1],current='',meta,currentMask,swapToken,token,idleTimer,visible=false;
  let sleeping=now().sleeping,form=now().cfg.form,busy=false,menu=false,walk=0,lifted=false;
  let speech,mouthFrame,smoothed=0,prevPose=1,agent='idle',recent=[1],lastFade=0;
  const cfg=()=>now().cfg;
  const q=()=>form==='chibi';
  const metaFor=id=>clips[id] || chibi[id];
  const lock=()=>Object.hasOwn(q()?chibi:clips,cfg().lockedPose)?cfg().lockedPose:'';
  function chibiId(group) {
    const ids=Object.keys(chibi);
    const pool=ids.filter(k=>chibi[k].group===group);
    if (pool.includes(current)) return current;
    return pick(pool) || chibi.CHIBI_IDLE && 'CHIBI_IDLE' || ids[0];
  }
  function prefetch() {
    for (const id of warm) {
      window.desk.clipBytes(id).then(bytes=>{
        if (bytes?.length) blobs.set(id,URL.createObjectURL(new Blob([bytes],{type:'video/webm'})));
      }).catch(()=>{});
      mask(id);
    }
  }
  window.addEventListener('pagehide',()=>{for (const url of blobs.values()) URL.revokeObjectURL(url);},{once:true});
  function mask(id) {
    if (!metaFor(id)?.mask) return null;
    if (!masks.has(id)) masks.set(id,window.desk.mask(id).then(raw=>{
      if (!raw) return null;
      return {grid:raw.grid,bits:raw.data.map(s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)))};
    }).catch(()=>null));
    return masks.get(id);
  }
  function frame() {return Math.max(0,Math.min(meta.frames-1,Math.floor(active.currentTime*meta.fps)));}
  function hit(nx,ny) {
    if (nx<0 || ny<0 || nx>=1 || ny>=1) return false;
    if (q() && current.startsWith('CHIBI_')) {
      if (!currentMask) return ny>.06 && ny<.91 && Math.abs(nx-.5)<(ny<.56 ? .35 : .26);
      if (root.style.getPropertyValue('--face')==='-1') nx=Math.min(.99999,1-nx);
    } else if (meta?.mode==='full' || q()) {
      const ratio=(q()?1:1.28333)/(meta?.mode==='full'?16/9:1.28333);
      ny=(ny-.5)/ratio+.5;
      if (ny<0 || ny>=1) return false;
    }
    if (!currentMask || !meta) return Math.abs(nx-.5)<(ny>.48 ? .18 : .26) && ny>.06;
    const {grid:[w,h],bits}=currentMask;
    const idx=Math.floor(ny*h)*w+Math.floor(nx*w);
    return !!(bits[Math.min(frame(),bits.length-1)]?.[idx>>3] & (1<<(idx&7)));
  }
  function reset(keepPaper=false) {
    token?.abort();swapToken?.abort();
    token=new AbortController();
    clearTimeout(idleTimer);cancelAnimationFrame(mouthFrame);
    mouth.hidden=true;smoothed=0;
    if (speech) {window.desk.voiceProgress(null);speech.pause();speech.removeAttribute('src');speech.load();speech=null;}
    sound.duck(false);
    if (!keepPaper && !bubble.writing) bubble.hide();
    if (busy) {busy=false;window.desk.status(true);}
    return token.signal;
  }
  function retire(old,ms) {
    let timer;
    function release(e) {
      if (e && e.propertyName!=='opacity') return;
      old.removeEventListener('transitionend',release);
      clearTimeout(timer);retiring.delete(old);
      if (old===active) return;
      old.pause();old.removeAttribute('src');old.load();
      figure.classList.remove('fading');
    }
    retiring.set(old,release);
    old.addEventListener('transitionend',release);
    timer=setTimeout(release,ms+20);
  }
  async function swap(id,loop=true,hold=false,force=false) {
    const clip=metaFor(id);
    if (!clip || !visible) return false;
    swapToken?.abort();
    swapToken=new AbortController();
    const signal=swapToken.signal;
    if (id===current && meta.file===clip.file && meta.revision===clip.revision && !force) {
      active.loop=loop;
      if (hold) active.pause();else active.play().catch(()=>{});
      return true;
    }
    const next=channels.find(v=>v!==active);
    // Finish an interrupted fade before reusing that decoder.
    retiring.get(next)?.();
    const pendingMask=mask(id);
    next.pause();next.loop=loop;next.muted=true;
    next.src=blobs.get(id) || path(clip.file)+(clip.revision?'?v='+clip.revision:'');
    const loaded=onEnd(next,'loadeddata',2300,signal);
    next.load();
    if (!await loaded || next.readyState<2 || signal.aborted) return false;
    try {await Promise.race([next.play(),wait(550,signal)]);} catch {return false;}
    if (signal.aborted) return false;
    let handle;
    await Promise.race([new Promise(r=>{handle=next.requestVideoFrameCallback(r);}),wait(115,signal)]);
    next.cancelVideoFrameCallback(handle);
    if (signal.aborted) return false;
    const bits=await pendingMask;
    if (signal.aborted) return false;
    const old=active;
    const sleepChange=[current,id].some(k=>/CLOSE|CHIBI_SLEEP/.test(k));
    const ms=reduced()?100:sleepChange?260:meta && !meta.loop && clip.loop?180:140;
    figure.style.setProperty('--fade',ms+'ms');
    lastFade=performance.now()+ms;
    active=next;current=id;meta=clip;currentMask=bits;
    figure.classList.add('fading');next.classList.add('front');old.classList.remove('front');
    retire(old,ms);
    $('fallback').hidden=true;
    figure.dataset.clip=id;
    window.desk.stageClip(id);
    if (hold || !visible) next.pause();
    return true;
  }
  function restId() {
    if (sleeping) return (q() && chibiId('SLEEP')) || 'STANDBY_A_TYPEA_CLOSE';
    if (lock()) return lock();
    const working=['thinking','working','streaming','waiting'].includes(agent);
    if (q()) {
      const group=lifted?'DRAG':walk?'WALK':working?'WORK':menu?'HAPPY':'IDLE';
      const id=chibiId(group);
      if (id) return id;
    }
    if (menu) return actions.suggest[0];
    if (working) return nameOf(agent==='thinking'?4:1);
    return nameOf(prevPose);
  }
  async function rest() {
    clearTimeout(idleTimer);
    if (!visible || busy) return;
    const id=restId();
    const hold=reduced() || (sleeping && !id.startsWith('CHIBI_'));
    const ok=await swap(id,!menu || !!lock(),hold);
    if (!ok && !meta && !busy && visible && id===restId()) {
      const fallback=id!==nameOf(1) && await swap(nameOf(1),true,hold);
      $('fallback').hidden=!!fallback;
    }
    if (!busy && !sleeping && !menu && !lifted && !lock() && !walk && agent==='idle' && visible && !reduced()) {
      clearTimeout(idleTimer);
      idleTimer=setTimeout(idlePose,7000+Math.random()*5000);
    }
  }
  async function idlePose() {
    if (!visible || busy || sleeping || menu || lifted || lock() || agent!=='idle' || walk || reduced()) return;
    const music=sound.playing() && !now().focus;
    const pool=now().focus?[1,2,4,5,8]:music?[2,5,8,9,10,12]:[1,2,3,4,5,6,7,8,9,10,12,13,14,15];
    prevPose=pick(pool.filter(n=>!recent.includes(n)));
    recent=[...recent,prevPose].slice(-3);
    if (q() && chibiId('IDLE')) {
      const next=pick(Object.keys(chibi).filter(k=>chibi[k].group==='IDLE' && k!==current));
      if (next) await swap(next);
    } else if (Math.random()<.32) {
      const dance=music && Math.random()<.52;
      if (await swap(dance?'STANDBY_A_TYPEB_02':warm[3])) {
        const signal=swapToken.signal;
        await wait(dance?2350:1860,signal);
        if (signal.aborted) return;
      }
    }
    rest();
  }
  function drawMouth(at,duration,signal) {
    if (signal.aborted || sleeping || reduced() || !meta?.mouth || speech?.ended) {mouth.hidden=true;return;}
    const elapsed=performance.now()-at;
    if (elapsed>duration) {mouth.hidden=true;return;}
    const env=speech?.env || [0,2,4,6,3,2,0,3,2,2,5,4,1,0,0];
    const t=speech?Math.max(0,speech.currentTime-.03)*24:(elapsed/78)%env.length;
    const n=Math.floor(t),fraction=t-n;
    const value=(env[n]||0)*(1-fraction)+(env[n+1]||0)*fraction;
    smoothed+=(value-smoothed)*.48;
    const m=meta.mouth[smoothed>=3.6?'large':'small'];
    mouth.hidden=!m || smoothed<.42 || performance.now()<lastFade;
    if (!mouth.hidden) {
      if (mouth.dataset.src!==m.img) {mouth.src=path('mouth/'+m.img);mouth.dataset.src=m.img;}
      const y=m.offY?.[frame()] ?? meta.mouth.small.offY?.[frame()] ?? m.y;
      Object.assign(mouth.style,{left:m.x*100+'%',top:y*100+'%',height:m.h*100+'%',width:m.w*100+'%'});
    }
    mouthFrame=requestAnimationFrame(()=>drawMouth(at,duration,signal));
  }
  function volume() {
    if (speech) speech.volume=cfg().muted || now().quietRoom?0:cfg().volume;
  }
  async function perform(line) {
    if (!visible || bubble.writing || menu) return;
    const signal=reset(true);
    busy=true;window.desk.status(false);
    try {
      const voice=voiceMap.get(line.voice);
      const happy=line.kind!=='rest' && line.kind!=='work';
      const normal=nameOf(line.pose || 1);
      const target=sleeping?restId():line.kind==='pose'?line.action:
        lock() || (q() && chibiId(happy?'HAPPY':'IDLE')) || line.action || normal;
      const clip=metaFor(target);
      const intro=line.agentDone && !q() && !lock() && !reduced()?pick(actions.done):'';
      const loaded=await swap(intro || target,!!lock() || (!intro && !!clip?.loop),
        reduced() || sleeping && !q(),!!line.action && !lock());
      if (signal.aborted) return;
      if (!loaded && !meta) $('fallback').hidden=false;
      if (intro && loaded) {
        await wait(metaFor(intro).duration*1000,signal);
        if (signal.aborted) return;
        await swap(target,true);
      }
      if (signal.aborted) return;
      if (line.text) {
        const text=(line.error?'「'+line.error+'」\n':'')+line.text;
        const duration=Math.max(2800,(voice?.dur || 0)*1000+480,Math.min(19000,1550+Array.from(text).length*108));
        bubble.display(text,cfg().showJa && voice?.ja || '',duration,!!line.agentDone);
        if (voice) {
          const track=speech=new Audio(path(voice.file));
          track.onplaying=()=>{if (track===speech) window.desk.voiceProgress(voice.id);};
          track.onended=track.onerror=()=>{if (track===speech) window.desk.voiceProgress(null);};
          track.env=voice.env;track.ja=voice.ja;
          volume();
          if (track.volume>0) sound.duck(true);
          try {await Promise.race([track.play(),wait(900,signal)]);}
          catch {if (!signal.aborted) speech=null;}
          if (signal.aborted) return;
        }
        drawMouth(performance.now(),voice?duration:Math.min(duration-650,600+line.text.length*112),signal);
        await wait(duration,signal);
      } else await wait(clip?.loop?3600:Math.max(1100,(clip?.duration||1)*1000+560),signal);
    } finally {
      if (!signal.aborted) {reset();rest();}
    }
  }
  let morphing=false,arrival;
  function morph() {
    reset();morphing=true;
    clearTimeout(arrival);
    root.classList.remove('arrive');
    if (!reduced()) {root.classList.add('collect');rig.puff();}
  }
  function layout(value) {
    form=value.form;
    root.classList.toggle('chibi',q());
    root.style.setProperty('--h',value.h+'px');
    root.style.setProperty('--lip',value.lip+'px');
    rig.layout(value);bubble.resize();
    if (morphing) {
      root.classList.remove('collect');
      if (!reduced()) root.classList.add('arrive');
      rest();
      arrival=setTimeout(()=>{
        root.classList.remove('arrive');morphing=false;
        rig.land();
        if (q() && !Object.keys(chibi).length && !busy) bubble.notice('Q版素材加载中');
      },reduced()?0:260);
    }
  }
  function setSleep(value) {
    sleeping=value;
    $('dream').hidden=!value;
    reset();rig.start();rest();
  }
  function setVisible(value) {
    visible=value;
    sound.suspend(!value);rig.visible(value);
    if (!value) {
      reset();channels.forEach(v=>v.pause());return;
    }
    rest();
  }
  function prefs(old) {
    volume();rig.prefs();
    if (old?.showJa!==cfg().showJa) bubble.subtitles(cfg().showJa && speech?.ja || '');
    if (visible && !morphing && (old?.lockedPose!==cfg().lockedPose || old?.reduced!==cfg().reduced)) {
      if (busy && old?.lockedPose!==cfg().lockedPose) reset();
      rest();
    }
  }
  function setAgent(event) {
    bubble.agent(event);
    const changed=agent!==event.state;
    agent=event.state;
    if (!changed || !visible || sleeping || busy || menu || lifted || morphing) return;
    if (agent==='waiting' && !bubble.writing) bubble.notice('这杯要加冰吗？');
    if (agent==='error' && event.detail && !bubble.writing) bubble.notice(event.detail);
    if (agent==='streaming' && !bubble.writing) bubble.notice('…',30000);
    if (agent!=='done') rest();
  }
  async function init() {
    visible=true;rig.visible(true);
    $('dream').hidden=!sleeping;
    reset();await rest();
    if (q() && !Object.keys(chibi).length) bubble.notice('Q版素材加载中');
    prefetch();
  }
  return {init,layout,hit,perform,setSleep,setVisible,prefs,morph,rig,bubble,setAgent,refreshMotion:rest,
    chibi:next=>{
      for (const id of Object.keys(chibi)) masks.delete(id);
      chibi=next;if (q() && !busy && !morphing) rest();
    },
    menu:v=>{menu=v;reset();rest();},
    quick:()=>{reset(true);bubble.compose();rest();},
    walk:v=>{walk=v;rig.walk(v);if (!busy) rest();},
    lift:v=>{const change=lifted!==!!v;lifted=!!v;rig.lift(v);if (change && q()) {reset();rest();}},
    get morphing(){return morphing;},get pose(){return current;}};
}
