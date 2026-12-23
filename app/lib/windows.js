'use strict';
const { BrowserWindow, screen, app } = require('electron');
const path = require('node:path');
const { layout, fit, anchor, position, panelNear, peekRect, clamp } = require('./geometry');
const {spring,velocity,edgeSide,launch,flight}=require('./motion');
const classify = require('../context');
let native;
try { native = require('../win32'); }
catch (err) { console.warn('Window tracking unavailable',err.code); }

const root = path.resolve(__dirname,'..');
const follow = cfg => ['follow','windowTop'].includes(cfg.dock);
const alive = w => w && !w.isDestroyed();
const equal = (a,b) => ['x','y','width','height'].every(k=>a[k]===b[k]);
const send = (w,...args) => { if (alive(w) && !w.webContents.isDestroyed()) w.webContents.send('event',...args); };

function createWindows({config,update,onChange,onVisibility,onAgent=()=>{},canPatrol=()=>false,testing=false}) {
  let pet, panel, trayHidden = false, fullscreen = false, locked = false, quitting = false;
  let ready = false, panelReady = false, desired = '', drag = null, ignored, over = false;
  let restorePage = '', lastCursor = '', lastSent = 0, streak = 0, sensed = 'unknown', sensedPid = 0;
  let lastCrash = 0, lastSensed = 0;
  let closing, morph, retreat, hoverTimer, peekOpen=false, focused=false, menu=false;
  let motionTimer, followTimer, point, goal, airborne, lastTick, targetArea, targetWindow, lastAgentAt=0, agent='';
  let walk=0, direction=-1, walkAfter=0, reduced=false;
  const lowMotion=()=>reduced || config().reduced || config().physics==='off';
  const peeking=()=>config().peek && !peekOpen;
  const visible = () => ready && !trayHidden && !locked && !(config().hideOnFullscreen && fullscreen);
  const displays = () => screen.getAllDisplays();
  const current = () => displays().find(d => String(d.id)===config().display) ||
    (alive(pet) ? screen.getDisplayMatching(pet.getBounds()) : screen.getPrimaryDisplay());
  const displayList = () => displays().map((d,i) => ({id:String(d.id),label:d.label || '显示器 '+(i+1)}));
  function create(rect, isPet) {
    const win = new BrowserWindow({ ...rect, show:false, title:isPet ? 'Femme Soule' : '梵·醺儿  ·  群魔殿',
      frame:false, transparent:true, backgroundColor:'#00000000', hasShadow:false,
      resizable:false, maximizable:false, minimizable:false, movable:!isPet, skipTaskbar:true,
      focusable:!isPet, fullscreenable:false, autoHideMenuBar:true, icon:path.join(root,'icon.ico'),
      webPreferences:{ preload:path.join(root,'preload.js'), sandbox:true, contextIsolation:true,
        nodeIntegration:false, backgroundThrottling:!isPet, autoplayPolicy:'no-user-gesture-required',
        devTools:!app.isPackaged || testing, spellcheck:false } });
    win.setMenu(null);
    const wc = win.webContents;
    wc.setWindowOpenHandler(()=>({action:'deny'}));
    wc.on('will-navigate',e=>e.preventDefault());
    wc.on('will-attach-webview',e=>e.preventDefault());
    wc.on('render-process-gone',(_e,details)=>{
      if (quitting || !alive(win)) return;
      console.error('Renderer stopped',details.reason);
      const now = Date.now();
      if (now-lastCrash < 5000) return;
      lastCrash = now;
      if (isPet) { ready=false;stopDrag(false);stopMotion();petFocus(false); }
      else panelReady = false;
      wc.reload();
    });
    win.on('close',e=>{
      if (quitting) return;
      e.preventDefault();
      if (isPet) hide(); else closePanel();
    });
    if (!isPet) win.on('blur',()=>{
      if (config().pin || testing || quitting || !alive(pet)) return;
      const p=screen.getCursorScreenPoint(),b=pet.getBounds();
      if (p.x<b.x || p.y<b.y || p.x>=b.x+b.width || p.y>=b.y+b.height) closePanel();
    });
    win.loadFile(path.join(root,'renderer',isPet?'index.html':'panel.html'));
    return win;
  }
  function top() {
    for (const w of [pet,panel]) if (alive(w) && w.isAlwaysOnTop() !== config().alwaysOnTop)
      w.setAlwaysOnTop(config().alwaysOnTop,'floating');
  }
  function init() {
    pet = create(position(config(),current().workArea),true);
    top();
    hit(false,true);
    for (const name of ['display-added','display-removed','display-metrics-changed']) screen.on(name,adjustDisplays);
  }
  function hit(value,force=false) {
    if (!alive(pet)) return;
    over = !!value;
    if (over) walkAfter=Date.now()+1800;
    if (!drag && peeking() && over && !hoverTimer) hoverTimer=setTimeout(()=>{
      hoverTimer=null;
      if (over && peeking()) reveal(1500);
    },260);
    if (!over) {clearTimeout(hoverTimer);hoverTimer=null;}
    const next = !visible() || (!focused && !menu && (config().passthrough || (!drag && !over)));
    if (next !== ignored || force) {
      pet.setIgnoreMouseEvents(next, next ? {forward:true} : {});
      ignored = next;
    }
  }
  function cursor(force=false) {
    if (!alive(pet) || !visible() || (config().passthrough && !focused) || drag) return;
    const p = screen.getCursorScreenPoint(), b = pet.getBounds();
    const x = p.x-b.x, y = p.y-b.y;
    if (x < 0 || y < 0 || x >= b.width || y >= b.height) {
      if (lastCursor || over) { send(pet,'cursor',null); lastCursor=''; hit(false); }
      return;
    }
    const key = x+','+y;
    if (!force && key===lastCursor && Date.now()-lastSent < 280) return;
    lastSent = Date.now();
    lastCursor = key;
    send(pet,'cursor',{x,y});
  }
  function move(rect) {
    if (!alive(pet) || equal(pet.getBounds(),rect)) return;
    pet.setBounds(rect,false);
    if (!drag && !airborne) cursor();
  }
  function walking(value) {
    if (walk!==value) {walk=value;send(pet,'walk',walk);}
  }
  function animate() {
    if (motionTimer) return;
    lastTick=performance.now();
    motionTimer=setInterval(frame,16);
  }
  function stopMotion() {
    clearInterval(motionTimer);motionTimer=null;
    point=goal=airborne=null;
    walking(0);
  }
  function to(rect,smooth=true) {
    if (!smooth || lowMotion() || !visible()) {
      point=goal=null;move(rect);return;
    }
    if (goal && equal(goal,rect)) return;
    const b=pet.getBounds();
    if (!point && equal(b,rect)) return;
    if (!point) point={x:b.x,y:b.y,vx:0,vy:0};
    goal=rect;
    animate();
  }
  function arrange(smooth=false) {
    if (drag || !alive(pet)) return;
    const cfg=config(),area=current().workArea;
    const target=peeking()?peekRect(cfg,area):position(cfg,area,pet.getBounds());
    send(pet,'layout',layout(cfg,area));
    send(pet,'peek',peeking()||'');
    to(target,smooth);
  }
  function adjustDisplays() {
    stopDrag(false);stopMotion();
    targetWindow=null;
    arrange();
    if (alive(panel)) {
      const b=panel.getBounds(),area=screen.getDisplayMatching(b).workArea;
      panel.setBounds(fit({...b,width:408,height:Math.min(620,area.height-16)},area));
    }
    onChange();
  }
  function reveal(ms=0) {
    if (!config().peek) return;
    clearTimeout(retreat);
    if (!peekOpen) {peekOpen=true;arrange(true);}
    if (ms) retreat=setTimeout(function shrink(){
      if (!config().peek || !peekOpen) return;
      if (over || focused || menu || drag || !canPatrol('retreat')) {retreat=setTimeout(shrink,ms);return;}
      peekOpen=false;arrange(true);
    },ms);
  }
  function peek(side) {
    const b=pet.getBounds(),display=current(),a=display.workArea;
    const value=side ?? (config().peek?'':b.x+b.width/2<a.x+a.width/2?'left':'right');
    const normal=fit({...b,x:value==='left'?a.x+8:value==='right'?a.x+a.width-b.width-8:b.x},a);
    const coords=config().peek && !value?{}:anchor(normal);
    update({...coords,peek:value,dock:'free',display:String(display.id)});
  }
  function petFocus(value,kind='chat') {
    focused=!!value && kind==='chat';menu=!!value && kind==='ring';
    if (!alive(pet)) return;
    if (value) reveal();
    else if (config().peek) reveal(1500);
    pet.setFocusable(!!value);
    if (value) pet.focus();
    hit(over,true);cursor(true);
  }
  function startDrag(offset) {
    if (drag || !visible() || config().passthrough || morph) return;
    stopMotion();
    const b=pet.getBounds(),t=performance.now();
    drag={start:t,b,x:Number(offset?.x)||0,y:Number(offset?.y)||0,samples:[{x:b.x,y:b.y,t}]};
    hit(true,true);animate();
  }
  function sample(t) {
    const p=screen.getCursorScreenPoint();
    const a=screen.getDisplayNearestPoint(p).workArea;
    const b=fit({...drag.b,x:p.x-drag.x,y:p.y-drag.y},a);
    if (a.y+a.height-b.y-b.height<=14) b.y=a.y+a.height-b.height;
    drag.samples.push({x:b.x,y:b.y,t});
    if (drag.samples.length>6) drag.samples.shift();
    move(b);
    return velocity(drag.samples);
  }
  function settle(side='') {
    const b=pet.getBounds(),d=screen.getDisplayMatching(b);
    const x=side==='left'?d.workArea.x+8:side==='right'?d.workArea.x+d.workArea.width-b.width-8:b.x;
    const resuming=side && config().peek===side;
    if (resuming) {peekOpen=false;clearTimeout(retreat);}
    update({...anchor({...b,x}),peek:side,dock:'free',display:String(d.id)});
    if (resuming) arrange(true);
    hit(false,true);cursor(true);
  }
  function stopDrag(throwable=true) {
    if (!drag) return;
    if (!alive(pet)) {drag=null;stopMotion();return;}
    const v=sample(performance.now()),cfg=config();
    drag=null;
    const b=pet.getBounds(),area=screen.getDisplayMatching(b).workArea;
    const side=throwable && cfg.edgePeek?edgeSide(b,area):'';
    airborne=!side && throwable && !lowMotion()?launch(b,v,area,cfg):null;
    targetArea=area;
    send(pet,'dragEnd',{flying:!!airborne,vy:v.vy,peek:side});
    if (airborne) {hit(false,true);animate();}
    else settle(side);
  }
  function canWalk() {
    const c=config();
    return c.form==='chibi' && c.patrol && !c.peek && !c.lockedPose && !lowMotion() && !focused &&
      !menu && !over && !panel?.isVisible() && !morph && Date.now()>=walkAfter && canPatrol();
  }
  function patrol(dt) {
    if (!canWalk()) return false;
    const b=pet.getBounds(),cfg=config(),isTop=cfg.dock==='windowTop' && targetWindow;
    const a=isTop?targetArea:current().workArea;
    if (!isTop && (follow(cfg) || Math.abs(b.y+b.height-a.y-a.height)>2)) return false;
    const left=Math.max(a.x,isTop?targetWindow.x:a.x);
    const right=Math.min(a.x+a.width,isTop?targetWindow.x+targetWindow.width:a.x+a.width)-b.width;
    if (right<=left+2) return false;
    const x=goal?.x ?? b.x;
    if (x<=left) direction=1;
    if (x>=right) direction=-1;
    walking(direction);
    if (!goal) {goal={...b};point={x:b.x,y:b.y,vx:0,vy:0};}
    goal.x=clamp(x+direction*40*dt,left,right);
    if (isTop) goal.y=clamp(targetWindow.y-b.height,a.y,a.y+a.height-b.height);
    return true;
  }
  function frame() {
    if (!alive(pet) || !visible()) return stopMotion();
    const now=performance.now(),dt=Math.min(1/30,(now-lastTick)/1000);
    lastTick=now;
    if (drag) {
      if (native && !native.leftDown() && now-drag.start>160) return stopDrag();
      return send(pet,'dragMotion',sample(now));
    }
    if (airborne) {
      const step=flight(airborne,targetArea,dt,config().edgePeek);
      move(step.rect);
      if (step.land>80) send(pet,'land',step.land);
      if (step.done) {airborne=null;settle(step.peek);}
      return;
    }
    const moving=patrol(dt);
    if (!moving && walk) {walking(0);point=goal=null;}
    if (goal && point) {
      const done=spring(point,goal,dt);
      move({...goal,x:Math.round(point.x),y:Math.round(point.y)});
      if (done && !moving) point=goal=null;
    }
    if (!moving && !point) stopMotion();
  }
  function refresh() {
    if (!alive(pet)) return;
    const shown = visible();
    syncFollowTimer();
    if (shown && !pet.isVisible()) {
      pet.showInactive();
      hit(false,true);
      cursor(true);
      send(pet,'visible',true);
      if (restorePage) { const p=restorePage; restorePage=''; openPanel(p); }
      onVisibility(true);
    } else if (!shown && pet.isVisible()) {
      stopDrag(false);stopMotion();petFocus(false);
      if (!trayHidden && config().pin && panel?.isVisible()) restorePage = 'resume';
      closePanel();
      send(pet,'visible',false);
      hit(false,true);
      pet.hide();
      onVisibility(false);
    }
  }
  function hide() { trayHidden=true; restorePage=''; closePanel(); refresh(); onChange(); }
  function show() { trayHidden=false; refresh(); if (visible()) pet.moveTop(); onChange(); }
  function recover() {
    update({dock:'right',peek:'',display:String(screen.getPrimaryDisplay().id),size:272,chibiSize:168,
      passthrough:false,alwaysOnTop:true});
    stopMotion();arrange();show();
  }
  function recall() {
    const b=pet.getBounds();
    const onScreen=displays().some(({workArea:a})=>b.x+b.width>a.x && b.x<a.x+a.width && b.y+b.height>a.y && b.y<a.y+a.height);
    if (!onScreen) return recover();
    if (trayHidden) {show();if(config().peek) reveal(1500);}
    else hide();
  }
  function openPanel(page='home') {
    if (trayHidden) show();
    if (!visible()) { restorePage = page; return; }
    clearTimeout(closing);closing=null;
    desired = page;
    const rect = panelNear(pet.getBounds(),screen.getDisplayMatching(pet.getBounds()).workArea);
    if (!alive(panel)) {
      panelReady = false;
      panel = create(rect,false);
      top();
    }
    if (!panelReady) return;
    if (!panel.isVisible() && (!config().pin || page !== 'resume')) panel.setBounds(rect);
    send(panel,'open',page);
    if (!testing) { panel.show(); panel.focus(); } else panel.showInactive();
    send(pet,'panel',true);
  }
  function closePanel() {
    desired = '';
    if (closing || !alive(panel) || !panel.isVisible()) return;
    send(panel,'closing');
    closing=setTimeout(()=>{
      closing=null;
      if (desired || !alive(panel)) return;
      panel.hide();
      send(panel,'closed');send(pet,'panel',false);
    },config().reduced?1:130);
  }
  function loaded(role) {
    if (role === 'pet') { ready=true; arrange(); refresh(); }
    else {
      panelReady=true;
      if (desired) openPanel(desired);
    }
  }
  function configure(before) {
    const cfg = config();
    if (cfg.dock!==before.dock) syncFollowTimer();
    if (cfg.alwaysOnTop !== before.alwaysOnTop) top();
    if (cfg.passthrough !== before.passthrough) { hit(false,true); send(pet,'cursor',null); cursor(true); }
    if (!cfg.agentLink && agent) {agent='';onAgent('');}
    if (cfg.form!==before.form) {
      stopMotion();clearTimeout(morph);
      send(pet,'morph',cfg.form);
      morph=setTimeout(()=>{morph=null;targetWindow=null;arrange();},reduced || cfg.reduced?0:180);
    }
    if (['size','chibiSize','dock','peek','display','cx','base','physics','reduced'].some(k=>cfg[k]!==before[k])) {
      stopMotion();targetWindow=null;
      if (cfg.peek!==before.peek || !cfg.peek) {clearTimeout(retreat);peekOpen=false;}
      if (!morph) arrange(cfg.peek!==before.peek);
    }
    if (cfg.hideOnFullscreen !== before.hideOnFullscreen) refresh();
  }
  // Geometry is sampled every frame only in the two follow modes. Agent,
  // fullscreen and application-category checks stay on the slow timer.
  function syncFollowTimer() {
    clearInterval(followTimer);
    if (native && follow(config()) && visible()) followTimer=setInterval(trackWindow,16);
  }
  function trackWindow() {
    if (quitting || !visible() || drag || airborne || morph || focused || menu) return;
    const snap=native.snapshot();
    if (!snap?.pid || snap.pid===process.pid || !snap.rect || snap.fullscreen || snap.rect[0]<=-10000) return;
    const [x,y,width,height]=snap.rect;
    const target=screen.screenToDipRect(null,{x,y,width,height});
    if (target.width<=100 || target.height<=80 || (targetWindow && equal(targetWindow,target))) return;
    targetWindow=target;
    const area=screen.getDisplayMatching(target).workArea;
    if (!targetArea || !equal(area,targetArea)) send(pet,'layout',layout(config(),area));
    targetArea=area;
    if (!walk) to(position(config(),area,null,target));
  }
  function watch() {
    if (!alive(pet) || !ready || locked || trayHidden || drag || airborne || morph) return;
    const cfg = config();
    if (native && (cfg.hideOnFullscreen || follow(cfg) || cfg.sense || cfg.agentLink)) {
      const snap = native.snapshot();
      const external = snap?.pid && snap.pid !== process.pid;
      const physical = snap?.mon;
      const mon = physical && screen.getDisplayNearestPoint(screen.screenToDipPoint({
        x:physical[0]+Math.round(physical[2]/2),y:physical[1]+Math.round(physical[3]/2)
      }));
      const same = mon?.id === screen.getDisplayMatching(pet.getBounds()).id;
      const full = !!(external && same && snap.fullscreen && cfg.hideOnFullscreen);
      streak = full ? Math.max(0,streak)+1 : Math.min(0,streak)-1;
      if ((streak>=2 && !fullscreen) || (streak<=-2 && fullscreen)) { fullscreen=full; refresh(); }
      if (cfg.agentLink && Date.now()-lastAgentAt>1500) {
        lastAgentAt=Date.now();
        const next=external?native.foregroundAgent(snap.pid,native.processName(snap.pid)):'';
        if (agent!==next) {agent=next;onAgent(agent);}
      }
      if (cfg.sense && external && (sensedPid !== snap.pid || Date.now()-lastSensed > 30000)) {
        sensedPid = snap.pid;
        lastSensed = Date.now();
        sensed = classify(native.processName(snap.pid));
      }
      if (!cfg.sense) { sensedPid=0; sensed='unknown'; }
    }
    if (visible() && canWalk()) animate();
    if (visible() && native && ignored != null) {
      const handle = Number(pet.getNativeWindowHandle().readBigUInt64LE(0));
      if (!!(native.exStyle(handle) & 0x20) !== ignored) hit(over,true);
    }
  }
  const cursorTimer = setInterval(()=>cursor(),52);
  const timer = setInterval(watch,450);
  function dispose() {
    quitting=true;
    stopMotion();
    for (const timer of [closing,morph,hoverTimer,retreat]) clearTimeout(timer);
    clearInterval(cursorTimer);
    clearInterval(followTimer);
    clearInterval(timer);
  }
  return { init, loaded, dispose, peek, reveal, petFocus, recover, recall,
    setReduced:v=>{reduced=!!v;if (reduced) {stopMotion();arrange();}},
    get interacting(){return !!(focused||menu||drag||airborne||morph);}, startDrag, stopDrag, hit, configure, openPanel, closePanel, visible,
    show, hide, displayList, lock:v=>{locked=v;refresh();}, hidden:()=>trayHidden,
    category:()=>config().sense ? sensed : 'unknown',
    role:sender=>sender===pet?.webContents ? 'pet' : sender===panel?.webContents ? 'panel' : '',
    layout:()=>layout(config(),current().workArea), pet:(...args)=>send(pet,...args), panel:(...args)=>send(panel,...args),
    get petWin(){return pet;}, get panelWin(){return panel;}, get panelOpen(){return !!panel?.isVisible();} };
}
module.exports = { createWindows };
