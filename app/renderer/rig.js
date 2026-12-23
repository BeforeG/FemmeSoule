import {$} from './ui.js';
const clamp=(v,min,max)=>Math.min(max,Math.max(min,v));
const body=document.body;
const gain={off:0,soft:.6,normal:1,lively:1.35};
export const reduced=()=>body.classList.contains('reduced');

let audio;
export function chime(state,wood=false) {
  const c=state.cfg;
  if (!c.sfx || c.muted || !c.volume || state.quietRoom) return;
  try {
    audio ||= new AudioContext();
    if (audio.state==='suspended') audio.resume().catch(()=>{});
    const t=audio.currentTime;
    for (const [hz,amp,decay] of wood?[[370,.037,.067],[695,.012,.043]]:[[1174.66,.025,.23],[1760,.010,.17],[2466,.004,.11]]) {
      const osc=audio.createOscillator(),level=audio.createGain();
      osc.type='sine';osc.frequency.value=hz;
      level.gain.setValueAtTime(.00001,t);
      level.gain.exponentialRampToValueAtTime(Math.max(.00001,c.volume*amp),t+.005);
      level.gain.exponentialRampToValueAtTime(.00001,t+decay);
      osc.connect(level).connect(audio.destination);
      osc.start(t);osc.stop(t+decay);
    }
  } catch { /* Audio devices can disappear on suspend. */ }
}
function particles(x,y,kind='spark') {
  if (reduced()) return;
  const dust=kind==='dust',puff=kind==='puff',count=puff?6:dust?3:4;
  for (let i=0;i<count;i++) {
    const el=document.createElement('i'),angle=i*Math.PI*2/count;
    el.className=kind;
    el.textContent=dust?'':puff?'✚':['✚','✦','•'][i%3];
    el.style.left=(x+(dust?(i-1)*9:Math.random()*12-6))+'px';
    el.style.top=y+'px';
    el.style.color='var(--fs-'+['rose','bone','magenta'][Math.floor(Math.random()*3)]+')';
    el.style.fontSize=(i?10+Math.random()*6:18)+'px';
    el.style.setProperty('--dx',(puff?Math.cos(angle)*50:dust?(i-1)*18:Math.random()*52-26)+'px');
    if (puff) el.style.setProperty('--dy',Math.sin(angle)*50+'px');
    $('sparkles').append(el);
    setTimeout(()=>el.remove(),710);
  }
}

export function createRig(now) {
  const rig=$('rig'),figure=$('figure');
  const fields=['sx','sy','tx','ty','rot'];
  const points=Object.fromEntries(fields.map(k=>[k,{x:0,v:0}]));
  let h=272,lip=24,q=false,shown=false,hover=0,stroke=false,drag=null,walk=0,jump=0,impact=0;
  let frame=0,last=0,rotImpulse=0;
  const strength=()=>reduced()?0:gain[now().cfg.physics];
  function impulse(key,x) {points[key].x=x*strength();points[key].v=0;}
  function squash(x,y=-x) {impulse('sx',x);impulse('sy',y);impact=performance.now();}
  function land(vy=630) {
    if (!strength()) return;
    squash(q ? .18 : .10*clamp(Math.abs(vy)/1800,.25,1));
    particles(innerWidth/2,innerHeight-lip-(q?h*.121:0)-2,'dust');
    start();
  }
  function touch(zone,x,y) {
    chime(now(),zone!=='horn');
    particles(x,y);
    if (!strength()) return;
    if (q) {squash(.12);jump=performance.now();}
    else if (zone==='head') squash(.045);
    else if (zone==='horn' || zone==='ear') {
      impulse('rot',x<innerWidth/2?-2.2:2.2);rotImpulse=performance.now();
    } else impulse('ty',-4);
    start();
  }
  function step(name,target,k,c,dt) {
    const p=points[name];
    p.v+=(-k*(p.x-target)-c*p.v)*dt;
    p.x+=p.v*dt;
    if (Math.abs(p.x-target)<.0001 && Math.abs(p.v)<.001) {p.x=target;p.v=0;}
    return p.x;
  }
  function start() {
    if (shown && !frame) {last=performance.now();frame=requestAnimationFrame(tick);}
  }
  function tick(t) {
    frame=0;
    const dt=clamp((t-last)/1000,.001,1/30);
    last=t;
    const a=strength(),peek=body.dataset.peek;
    const idle=q && !now().sleeping && !drag && !peek;
    let rot=hover, sx=0,sy=0,y=0,k=90,c=16,sk=300,sc=16;
    if (peek) {rot=peek==='left'?7:-7;y=h*.03;}
    if (t-rotImpulse<420 && rotImpulse) {k=260;c=12;}
    if (stroke) {sy=-.025;rot=clamp(hover*1.7,-1,1);k=sk=140;c=sc=20;}
    if (drag) {
      const max=q?14:10;
      rot=clamp(-drag.vx*.018,-max,max);k=q?150:170;c=q?12:16;
      const prep=t-drag.at<90;
      sy=prep ? .04 : clamp(Math.hypot(drag.vx,drag.vy)/2600,0,q ? .10 : .07);
      sx=prep?-.03:-sy*.6;sk=260;sc=prep?22:26;
    } else if (q) {
      sk=340;sc=16;
      if (jump && t-jump<70) {sx=.12;sy=-.12;}
      else if (jump && t-jump<390) {
        const u=(t-jump-70)/320;
        y-=h*.12*4*u*(1-u);
      } else if (jump) {jump=0;land();squash(.16,-.14);}
      else if (idle) y-=walk?1-Math.cos(t*Math.PI/83):h*.01*(1-Math.cos(t*Math.PI/700));
    } else if (impact && t-impact<450 && Math.abs(points.sx.x)>.045) {sk=320;sc=18;}
    if (!a) {
      jump=0;
      for (const p of Object.values(points)) p.x=p.v=0;
    }
    const offset=step('ty',0,280,18,dt)+y*a;
    const values=[1+step('sx',sx*a,sk,sc,dt),1+step('sy',sy*a,sk,sc,dt),0,offset,step('rot',rot*a,k,c,dt)];
    fields.forEach((key,i)=>rig.style.setProperty('--'+key,values[i].toFixed(4)+(i===4?'deg':i>1?'px':'')));
    if (q) body.style.setProperty('--shade',clamp(1+offset/(h*.8),0,1));
    if (a && (idle || drag || jump || Object.values(points).some(p=>p.v!==0))) start();
  }
  function aim(x) {
    const next=x==null?0:clamp((x-innerWidth/2)/(h*(q?1:1.28333))*2.4,-1.4,1.4);
    figure.classList.toggle('near',x!=null);
    if (hover!==next) {hover=next;start();}
  }
  function lift(v) {
    if (v && !drag) {jump=0;squash(-.03,.04);}
    drag=v?{...v,at:drag?.at??performance.now()}:null;
    body.classList.toggle('dragging',!!drag);start();
  }
  return {touch,land,aim,lift,stroke:v=>{stroke=v;start();},walk:v=>{
    walk=v;
    if (v) body.style.setProperty('--face',Math.sign(v));
    start();
  },layout:v=>{h=v.h;lip=v.lip;q=v.form==='chibi';start();},
  visible:v=>{shown=v;if(v) start();else {cancelAnimationFrame(frame);frame=0;}},
  prefs:()=>{body.classList.toggle('still',!strength());start();},
  puff:()=>particles(innerWidth/2,innerHeight-lip-h*.45,'puff'),start};
}
