'use strict';

const { app, ipcMain, session, powerMonitor, dialog, net, safeStorage, clipboard, globalShortcut, shell } = require('electron');
const fs = require('node:fs');
const path = require('node:path');
const { createStore, settings, note } = require('./lib/store');
const { day, daysSince, tick, changeFocus } = require('./lib/time');
const { library, localChat, actions } = require('./lib/lines');
const { createWindows } = require('./lib/windows');
const { createTray } = require('./lib/tray');
const { createProviders, PublicError } = require('./lib/providers');
const { readChibi } = require('./lib/chibi');
const { anchor } = require('./lib/geometry');

const assets = path.join(__dirname,'assets');
const testing = !app.isPackaged && process.env.FEMME_TEST === '1' && !!process.env.FEMME_USERDATA;
const userData = path.resolve(process.env.FEMME_USERDATA || path.join(__dirname,'.userdata'));
app.setName('Femme Soule');
fs.mkdirSync(userData,{recursive:true});
app.setPath('userData',userData);
app.setAppUserModelId('FemmeSoule.Desktop.NightShift');
app.commandLine.appendSwitch('autoplay-policy','no-user-gesture-required');
const single = app.requestSingleInstanceLock();
let win, tray, store, dispose;
if (!single) app.quit();
else {
  app.on('second-instance',()=>{ win?.show(); win?.openPanel('home'); });
  app.on('before-quit',()=>dispose?.());
  app.on('window-all-closed',()=>app.quit());
  app.whenReady().then(start).catch(err=>{
    console.error(err);
    if (!testing) dialog.showErrorBox('Femme Soule 启动失败','请检查素材和存档目录。\n'+err.message);
    app.exit(1);
  });
}

async function start() {
  session.defaultSession.setPermissionRequestHandler((_wc,_p,cb)=>cb(false));
  session.defaultSession.setPermissionCheckHandler(()=>false);
  store = createStore(userData);
  const data = store.data;
  const config = ()=>data.cfg;
  const catalogue = library();
  const music = require('./assets/music.json');
  const { clips } = require('./assets/clips.json');
  const masks = new Map();
  let chibi=readChibi(assets), lastScan=0, handoff=null;
  let agent={provider:'local',state:'idle',detail:''}, linked='', agentTimer, hotkeyErrors=[];
  const ai=await createProviders(userData,config,{net,safeStorage,emit:agentEvent,onUpdate:()=>changed()});
  if (config().activeProvider==='deepseek' && config().providers.deepseek.mode==='api' && !ai.status().hasKey)
    data.cfg=settings({activeProvider:'local'},config());
  let sleeping=false, idle=true, lastAction=Date.now(), quietRoom=false;
  let playback={playing:false,index:data.cfg.track,time:0,duration:0};
  let nextWater=0, nextStretch=0, away=false, systemPaused=false, pausedBySystem=false;
  let lastDelivery = 0, nextAside = 0, speechVersion=0, guided=false;
  let musicEver=false, lastQuota='', stageClip='', voiceProgress=null;
  const sendBoth=(type,payload)=>{win.pet(type,payload);win.panel(type,payload);};
  function ambient() {
    if (ai.busy || agentTimer) return;
    const provider=linked && config().agentLink && idle && !sleeping?linked:'';
    if (provider && (agent.provider!==provider || agent.state!=='working'))
      agentEvent({provider,state:'working',detail:'foreground'});
    if (!provider && agent.state!=='idle') agentEvent({provider:agent.provider,state:'idle',detail:''});
  }
  function agentEvent(next) {
    clearTimeout(agentTimer);agentTimer=null;
    agent=next;
    sendBoth('agent:state',next);
    if (['done','error'].includes(next.state)) agentTimer=setTimeout(()=>{
      agentTimer=null;ambient();
    },next.state==='done'?700:3000);
  }
  function scanChibi() {
    lastScan=Date.now();
    const next=readChibi(assets);
    if (JSON.stringify(next)!==JSON.stringify(chibi)) {
      for (const id of Object.keys(chibi)) masks.delete(id);
      chibi=next;win.pet('chibi',chibi);
    }
  }
  function state() {
    const status=ai.status();
    return {cfg:config(), stats:data.stats, focus:data.focus, notes:data.notes, stageClip, voiceProgress,
      stars:data.stars,stamps:data.stamps,days:daysSince(data.first,Date.now()),
      screens:win.displayList(), ai:status, providers:status.providers, agent, hotkeyErrors, sleeping, playback, quietRoom, version:app.getVersion()};
  }
  function changed(persist=false) {
    if (persist) store.save();
    const snapshot=state();
    lastQuota=JSON.stringify(snapshot.providers);
    win.pet('state',snapshot);
    win.panel('state',snapshot);
    tray?.refresh();
  }
  function mark(key) {
    if (data.stamps.includes(key)) return;
    data.stamps.push(key);
    win.panel('stamp',key);
  }
  function schedule() {
    const minutes = [Infinity,12,5,1.7][config().chatter];
    nextAside = Date.now() + minutes * 60000 * (.8 + Math.random()*.55);
  }
  function registerKeys(shortcuts=globalShortcut) {
    if (testing && shortcuts===globalShortcut) return;
    shortcuts.unregisterAll();
    hotkeyErrors=[];
    const handlers={
      recall:()=>win.recall(),
      passthrough:()=>{
        const {passthrough,hotkeys}=patch({passthrough:!config().passthrough});
        const key=hotkeys.passthrough.replace(/CommandOrControl|CmdOrCtrl/i,'Ctrl');
        win.pet('notice',passthrough?'鼠标穿透已开启，按 '+key+' 恢复':'鼠标穿透已关闭');
        win.reveal(3000);
      },
      quickChat:()=>{win.show();win.reveal();win.pet('quickChat');},
      mute:()=>patch({muted:!config().muted})
    };
    for (const [name,fn] of Object.entries(handlers)) {
      try {if (shortcuts.register(config().hotkeys[name],fn)) continue;} catch {}
      hotkeyErrors.push(name);
    }
  }
  function patch(input) {
    const before=data.cfg;
    const next=settings(input,before);
    if (input?.dock!==undefined && input.peek===undefined) next.peek='';
    if (next.peek) next.dock='free';
    if (next.dock==='free' && before.dock!=='free' && !Number.isFinite(input?.cx) && win.petWin)
      Object.assign(next,anchor(win.petWin.getBounds()));
    if (next.lockedPose && !Object.hasOwn(clips,next.lockedPose) && !/^CHIBI_[A-Z0-9_]+$/.test(next.lockedPose))
      next.lockedPose='';
    if (next.lockedPose!==before.lockedPose || next.lockScope!==before.lockScope)
      next.lockUntil=next.lockedPose && next.lockScope==='30m'?Date.now()+1800000:0;
    if (input?.aiEnabled===true && !ai.status().hasKey && next.providers.deepseek.mode==='api')
      {next.aiEnabled=false;next.activeProvider='local';}
    if (before.activeProvider!==next.activeProvider || (before.remember && !next.remember) ||
        JSON.stringify(before.providers)!==JSON.stringify(next.providers)) ai.cancel();
    data.cfg=next;
    ai.configure(before);
    if (before.form!==next.form && next.form==='chibi') scanChibi();
    if (JSON.stringify(before.hotkeys)!==JSON.stringify(next.hotkeys)) registerKeys();
    if (before.water!==next.water) nextWater=0;
    if (before.stretch!==next.stretch) nextStretch=0;
    if (before.chatter!==next.chatter || before.quiet!==next.quiet) schedule();
    win.configure(before);
    changed(true);
    return next;
  }
  function sendLine(line, spontaneous=false) {
    if (!win.visible() || (sleeping && line.kind!=='rest')) return;
    idle=false;
    win.reveal();ambient();
    lastAction=Date.now();
    schedule();
    win.pet('line',{...line,spontaneous});
  }
  function act(kind,arg) {
    if (!win.visible() && kind!=='sleep') return;
    speechVersion++;
    if (kind==='sleep' || (sleeping && ['head','face','horn','chat','ear','stroke'].includes(kind))) {
      sleeping=!sleeping;
      changed();
      win.pet('sleep',sleeping);
      idle=true;
      if (sleeping) sendLine(catalogue.reply('rest',{voice:catalogue.bank.rest[0]}));
      else sendLine(catalogue.reply('wake'));
      return;
    }
    if (sleeping && ['voice','pose'].includes(kind)) {
      sleeping=false; win.pet('sleep',false); changed();
    }
    if (sleeping) return;
    let line;
    if (kind==='pose' && (Object.hasOwn(clips,arg) || Object.hasOwn(chibi,arg))) {
      line={kind:'pose',action:arg}; mark('pose');
    } else if (kind==='voice' && catalogue.playable(arg)) {
      line=catalogue.reply('chat',{voice:arg}); mark('voice');
    } else if (kind==='bow') line=catalogue.reply('greet',{action:'BOW_A'});
    else if (['head','horn','ear','face','chat','stroke','drag','bunny','repeat','tease','laugh','idea','music'].includes(kind)) {
      if (kind!=='drag') data.stats.touch++;
      if (['horn','stroke','bunny'].includes(kind)) mark(kind);
      line=catalogue.reply(kind);
    }
    if (line) { sendLine(line); changed(true); }
  }
  function focus(action,task) {
    if (!changeFocus(data,action,Date.now(),task)) return;
    if (action==='start' && !config().quiet) sendLine(catalogue.reply('focus',{voice:catalogue.bank.focus[3]}));
    if (action==='stop') schedule();
    changed(true);
  }
  function editNotes(action,arg) {
    if (action==='add' || action==='edit') {
      const n=note({text:arg?.text,time:arg?.time,repeat:arg?.repeat});
      if (!n) return {error:'写点什么再保存吧'};
      if (action==='add') {
        if (data.notes.length>=60) return {error:'已满 60 条，先整理一下小本子吧'};
        data.notes.unshift(n);
      } else {
        const i=data.notes.findIndex(v=>v.id===arg.id);
        if (i<0) return {error:'这条便签已经移除'};
        const old=data.notes[i];
        data.notes[i]={...n,id:arg.id,done:old.done,doneOn:old.doneOn};
        if (old.time===n.time && old.repeat===n.repeat) {
          data.notes[i].due=old.due;data.notes[i].firedOn=old.firedOn;
        }
        data.pending=data.pending.filter(v=>v.id!==arg.id);
      }
      mark('note');
    } else {
      const n=data.notes.find(v=>v.id===arg);
      if (!n) return;
      if (action==='done') { n.done=!n.done; n.doneOn=n.done ? day(Date.now()) : ''; }
      else if (action==='delete') data.notes=data.notes.filter(v=>v!==n);
      else return;
      data.pending=data.pending.filter(v=>v.id!==arg);
    }
    changed(true);
  }
  async function chat(input,source) {
    const text=String(input?.text ?? input ?? '').trim().slice(0,300);
    const attachment=config().clipboardAck?Array.from(String(input?.attachment || '')).slice(0,2000).join(''):'';
    if (!text) return;
    if (ai.busy) return {error:'上一句还在路上',busy:true};
    const token=++speechVersion;
    if (sleeping) {sleeping=false;win.pet('sleep',false);changed();}
    win.reveal();
    const sensitive=/自残|自杀|想死|不想活|伤害自己|结束生命|轻生/.test(text);
    const response=sensitive?null:await ai.chat(text,attachment);
    if (response?.cancelled) {win.reveal(1200);return response;}
    const line=response?.text ? catalogue.reply('chat',response) : localChat(text,catalogue);
    if (response?.text) line.agentDone=true;
    if (response?.error) line.error=response.error;
    if (token===speechVersion && !sleeping) sendLine(line);
    data.stats.talk++;mark('chat');
    changed(true);
    const result={line,online:!!response?.text,provider:response?.text?response.provider:'local',error:response?.error};
    if (source==='pet') win.panel('quickReply',{text,...result});
    return result;
  }
  async function readClipboard(role) {
    if (!config().clipboardAck) {
      const {response}=await dialog.showMessageBox(role==='pet'?win.petWin:win.panelWin,{
        type:'question',buttons:['取消','读取文字'],defaultId:0,cancelId:0,title:'读剪贴板',
        message:'仅在你点击时读取最多 2000 字。',
        detail:'发送时会把附件交给所选模型和已配置的备用模型。桌宠不保存本轮记忆。请勿附上密码或敏感信息。'});
      if (response!==1) return null;
      patch({clipboardAck:true});
    }
    return Array.from(clipboard.readText().slice(0,4000)).slice(0,2000).join('');
  }
  function visibility(shown) {
    if (!shown) { speechVersion++; idle=true; return; }
    schedule();
    lastAction=Date.now();
    if (!guided && !data.welcomed) {
      guided=true;
      win.pet('guide');
    } else if (!guided && !data.cfg.quiet && !data.focus && !sleeping) {
      guided=true;
      const hour=new Date().getHours();
      sendLine(catalogue.reply('greet',{voice:catalogue.bank.greet[hour>=5 && hour<11 ? 1 : 0]}),true);
    }
  }
  win=createWindows({config,update:patch,onChange:changed,onVisibility:visibility,testing,
    onAgent:id=>{linked=id;ambient();},
    canPatrol:reason=>idle && !ai.busy && (reason==='retreat' || (!sleeping && !data.focus && agent.state==='idle' && Date.now()-lastAction>3000))
  });
  function background(now) {
    if (tick(data,now)) changed(true);
    if (config().lockUntil && config().lockUntil<=now) patch({lockedPose:''});
    if (config().form==='chibi' && now-lastScan>=2000) scanChibi();
    if (!win.visible() || systemPaused) return;
    if (win.panelOpen && JSON.stringify(ai.status().providers)!==lastQuota) changed();
    const cfg=config();
    const cat=win.category();
    const silence=cfg.sense && ['game','meeting','media','sensitive'].includes(cat);
    if (silence!==quietRoom) { quietRoom=silence; changed(); }
    const wasAway=away;
    away=powerMonitor.getSystemIdleTime()>=300;
    if (wasAway && !away) {
      nextWater=nextStretch=0;
      schedule();
      if (!cfg.quiet && !silence && !sleeping && !data.focus && idle && !win.panelOpen && !data.pending.length)
        sendLine(catalogue.reply('greet',{voice:catalogue.bank.greet[0]}),true);
    }
    if (!nextWater && cfg.water) nextWater=now+cfg.water*60000;
    if (!nextStretch && cfg.stretch) nextStretch=now+cfg.stretch*60000;
    if (win.interacting || ai.busy || away || sleeping || cfg.quiet || silence || !idle || now-lastAction<1700 || now-lastDelivery<5500) return;
    if (data.pending.length) {
      const msg=data.pending.shift();
      sendLine(catalogue.reply(msg.kind,{text:msg.text,pose:msg.kind==='finish'?9:2}),true);
      lastDelivery=now;
      changed(true);
      return;
    }
    if (data.focus || win.panelOpen || now-lastAction<12000) return;
    if (nextWater && now>=nextWater) {
      nextWater=now+cfg.water*60000;
      return sendLine(catalogue.reply('water',{text:'给～你～水～！桌边的水杯该补满啦。'}),true);
    }
    if (nextStretch && now>=nextStretch) {
      nextStretch=now+cfg.stretch*60000;
      return sendLine(catalogue.reply('rest',{text:'我来数三下。起身，伸个懒腰，再看看窗外。'}),true);
    }
    if (now>=nextAside) {
      const hr=new Date(now).getHours();
      if (Math.random()<.24 && !cfg.reduced) { win.pet('bunny'); schedule(); return; }
      const kind=hr<5 || hr>=23 ? 'night' : ['code','office'].includes(cat) ? 'work' :
        playback.playing ? 'music' : Math.random()<.35 ? 'lore':'chat';
      sendLine(catalogue.reply(kind),true);
    }
  }
  const locks=new Set();
  function lock(name,value) {
    if (value) locks.add(name); else locks.delete(name);
    if (systemPaused===!!locks.size) return;
    systemPaused=!!locks.size;
    if (systemPaused) {
      pausedBySystem=!!(data.focus && !data.focus.remaining);
      if (pausedBySystem) focus('pause');
    } else if (pausedBySystem) { pausedBySystem=false; focus('resume'); }
    win.lock(systemPaused);
  }
  powerMonitor.on('lock-screen',()=>lock('lock',true));
  powerMonitor.on('unlock-screen',()=>lock('lock',false));
  powerMonitor.on('suspend',()=>lock('suspend',true));
  powerMonitor.on('resume',()=>lock('suspend',false));

  ipcMain.on('interactive',(event,value)=>{ if (win.role(event.sender)==='pet') win.hit(value); });
  ipcMain.handle('desk',async(event,cmd,a,b)=>{
    const role=win.role(event.sender);
    if (!role || event.senderFrame!==event.sender.mainFrame) return;
    switch (cmd) {
      case 'init': return {state:state(),music,voices:catalogue.voices,allVoices:catalogue.allVoices,
        layout:win.layout(),clips,chibi,actions,visible:win.visible()};
      case 'ready':
        win.loaded(role);
        if (role==='panel' && handoff) {win.panel('draft',handoff);handoff=null;}
        return;
      case 'config': return patch(a);
      case 'chat': return chat(a,role);
      case 'cancelChat': return ai.cancel();
      case 'clipboard': return readClipboard(role);
      case 'recover': return win.recover();
      case 'open': return win.openPanel(a);
      case 'close': return win.closePanel();
      case 'hide': return win.hide();
      case 'quit': setImmediate(()=>app.quit()); return;
      case 'act': return act(a,b);
      case 'focus': return focus(a,b);
      case 'music':
        if (['play','toggle','next','prev','seek'].includes(a)) win.pet('music',{action:a,value:b});
        return;
    }
    if (role==='pet') switch (cmd) {
      case 'stageClip':
        if (Object.hasOwn(clips,a) || Object.hasOwn(chibi,a)) {
          stageClip=a;win.panel('stageClip',a);
        }
        return;
      case 'voiceProgress':
        voiceProgress=a && catalogue.playable(a)?{id:a,start:Date.now()}:null;
        win.panel('voiceProgress',voiceProgress);
        return;
      case 'petFocus': return win.petFocus(!!a,b);
      case 'peek': return a==='reveal'?win.reveal():win.peek();
      case 'reduced': return win.setReduced(a);
      case 'expandChat':
        handoff={text:String(a?.text||'').slice(0,300),attachment:config().clipboardAck?String(a?.attachment||'').slice(0,4000):''};
        win.openPanel('chat');
        if (win.panelOpen) {win.panel('draft',handoff);handoff=null;}
        return;
      case 'clipBytes':
        if (!['STANDBY_A_TYPEA_01','STANDBY_A_TYPEA_02','STANDBY_A_TYPEA_04','STANDBY_A_TYPEA_MABATAKI'].includes(a)) return null;
        try {return await fs.promises.readFile(path.join(assets,clips[a].file));} catch {return null;}
      case 'mask': {
        if (typeof a!=='string' || (!Object.hasOwn(clips,a) && !Object.hasOwn(chibi,a))) return null;
        const mask=(clips[a] || chibi[a]).mask;
        if (!mask) return null;
        if (!masks.has(a)) {
          try { masks.set(a,JSON.parse(fs.readFileSync(path.join(assets,mask.file),'utf8'))); }
          catch { return null; }
        }
        return masks.get(a);
      }
      case 'first': data.welcomed=true; store.save(); return;
      case 'status': idle=!!a; if (idle && config().peek) win.reveal(1200); ambient();return;
      case 'drag': return a ? win.startDrag(a) : win.stopDrag();
      case 'playback':
        if (!a || !Number.isInteger(a.index) || !music[a.index]) return;
        playback=a;
        win.panel('playback',playback);
        if (a.playing && (!musicEver || data.cfg.track!==a.index)) {
          musicEver=true; mark('music'); patch({track:a.index});
        }
        return;
    }
    if (role==='panel') switch (cmd) {
      case 'openDataDir': return shell.openPath(userData);
      case 'copyText':
        if (typeof a==='string' && a.length<=16000) clipboard.writeText(a);
        return;
      case 'note': return editNotes(a,b);
      case 'star':
        if (catalogue.playable(a)) {
          data.stars=data.stars.includes(a)?data.stars.filter(id=>id!==a):[a,...data.stars];
          changed(true);
        }
        return;
      case 'ai':
        try {
          const result=await ai.manage(a,b);
          const id=b?.provider || b || 'deepseek';
          if (a==='remove' && config().activeProvider===id && config().providers[id]?.mode==='api')
            patch({activeProvider:'local'});
          else changed();
          return {result};
        } catch (err) { return {error:err instanceof PublicError?err.message:'本机操作失败，请检查目录权限或配置'}; }
      case 'match':
        if (a==='won') { data.stats.matches++; mark('match'); changed(true); }
        if (!sleeping && ['won','pair','start'].includes(a)) {
          const line=a==='won'?catalogue.reply('win'):
            a==='start'?catalogue.reply('idea',{action:'SHUFFLE_A_TYPEB'}):catalogue.reply('laugh');
          sendLine(line);
        }
        return;
    }
  });
  tick(data,Date.now());
  schedule();
  win.init();
  registerKeys();
  ai.refreshBalance();
  if (process.env.FEMME_USERDATA && process.argv.includes('--smoke-test')) {
    // Fresh Electron profiles can spend several seconds warming the video renderer.
    const waitFor=async (ready,label)=>{
      const end=Date.now()+10000;
      while (!await ready()) {
        if (Date.now()>=end) throw Error(label);
        await new Promise(resolve=>setTimeout(resolve,75));
      }
    };
    setImmediate(async()=>{
      try {
        await waitFor(()=>win.visible() && win.petWin.webContents.executeJavaScript(
          '!!document.querySelector("video.front")'),'Pet did not start');
        win.openPanel('home');
        await waitFor(()=>win.panelOpen && win.panelWin.webContents.executeJavaScript(
          '!!document.querySelector("#view[data-tab=bar] #miniPlayer") && getComputedStyle(document.querySelector("#view")).opacity==="1"'),
          'Panel did not open');
        for(const [name,w] of [['pet',win.petWin],['panel',win.panelWin]]) {
          const image=await w.webContents.capturePage();
          if (image.isEmpty()) throw Error('Empty capture: '+name);
          fs.writeFileSync(path.join(userData,'smoke-'+name+'.png'),image.toPNG());
        }
        app.quit();
      } catch(err) {console.error(err); app.exit(1);}
    });
  }
  if (!testing) tray=createTray(win,data,patch,focus,act);
  const timer=setInterval(()=>background(Date.now()),1000);
  dispose=()=>{
    clearInterval(timer);clearTimeout(agentTimer);
    if (!testing) globalShortcut.unregisterAll();
    ai.dispose();win.dispose();tray?.destroy();
    try { store.flush(); } catch (err) { console.error('存档写入失败',err.code); }
  };
  if (testing) app.emit('nightshift-test',{win,data,patch,focus,background,lock,store,act,ai,registerKeys});
}

