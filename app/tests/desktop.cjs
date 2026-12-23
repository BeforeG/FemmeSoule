'use strict';
// Run with npm run test:desktop. No access to the real profile,
// clipboard, login state or provider endpoints.
const {app,dialog,clipboard,safeStorage,screen}=require('electron');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const assert=require('node:assert/strict');
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'fs-m6-'));
process.env.FEMME_TEST='1';
process.env.FEMME_USERDATA=dir;
console.log('Test profile',dir);
const errors=[];
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn,msg,ms=3500) {
  const start=Date.now();
  do {if (await fn()) return;await pause(60);} while (Date.now()-start<ms);
  throw Error(msg);
}
app.on('browser-window-created',(_,w)=>{
  w.webContents.on('console-message',e=>{
    if (e.level==='error' || /uncaught|content security policy|refused to/i.test(e.message)) errors.push(e.message);
  });
  w.webContents.on('did-fail-load',(_event,code,message)=>errors.push([code,message]));
});
setTimeout(()=>{console.error('timeout',errors);app.exit(1);},75000);
app.on('nightshift-test',async({win,data,patch,focus,act,ai,store,background,registerKeys})=>{
  const pet=code=>win.petWin.webContents.executeJavaScript(code);
  const panel=code=>win.panelWin.webContents.executeJavaScript(code);
  const shot=async name=>{
    if (!process.argv.includes('--shots')) return;
    const png=await win.petWin.webContents.capturePage();
    fs.writeFileSync(path.join(dir,name+'.png'),png.toPNG());
  };
  const click=selector=>pet('document.querySelector('+JSON.stringify(selector)+').click()');
  const inside=selector=>pet('Array.from(document.querySelectorAll('+JSON.stringify(selector)+')).every(v=>{const b=v.getBoundingClientRect();return b.top>=0 && b.left>=0 && b.bottom<=innerHeight && b.right<=innerWidth;})');
  try {
    patch({muted:true,size:160,chatter:0,agentLink:false,hideOnFullscreen:false,patrol:false});
    await until(()=>win.visible(),'not visible');
    await pause(500);
    assert.equal(await pet("document.querySelectorAll('video.front').length"),1);
    console.log('startup',win.petWin.getBounds(),await pet('document.getElementById("figure").dataset.clip'));
    assert(await inside('#talk,#caption'));
    await shot('min');
    const keys=new Map();
    registerKeys({unregisterAll:()=>keys.clear(),register:(key,fn)=>keys.set(key,fn)});
    assert.equal(keys.size,4);
    const hotkey=id=>keys.get(data.cfg.hotkeys[id])();
    hotkey('mute');assert.equal(data.cfg.muted,false);hotkey('mute');
    hotkey('passthrough');assert(data.cfg.passthrough);hotkey('passthrough');
    assert(!data.cfg.passthrough);
    hotkey('recall');assert(win.hidden());hotkey('recall');assert(win.visible());
    await pause(420);
    if (!(await pet('document.body.classList.contains("reduced")'))) {
      await pet('window.fadeSample=new Promise(resolve=>{const at=performance.now();function check(){const [a,b]=document.querySelectorAll("video");const both=[a,b].every(v=>!v.paused && +getComputedStyle(v).opacity>0 && +getComputedStyle(v).opacity<1);if(both || performance.now()-at>2100)resolve(both);else requestAnimationFrame(check);}check();});void 0');
      act('pose','STANDBY_A_TYPEA_04');
      assert(await pet('window.fadeSample'),'both videos should be playing during the crossfade');
      await pause(240);
      assert(await pet('document.querySelector("video.front").src.startsWith("blob:")'));
    }
    const openRing=async()=>{
      await pet('window.dispatchEvent(new MouseEvent("contextmenu",{clientX:innerWidth/2,clientY:innerHeight-10,button:2}))');
      await until(()=>pet('document.querySelector("#ring").classList.contains("open")'),'ring not open');
      await pause(345);
    };
    await openRing();
    assert.equal(await pet("document.querySelectorAll('#ring button').length"),6);
    assert(await inside('#ring .node,#ring .ring-label'));
    await shot('ring');
    await click('[data-ring="chat"]');
    await until(()=>pet('document.activeElement.id==="prompt"'),'focus not on prompt');
    assert(win.petWin.isFocusable());
    await pause(320);
    await shot('quick');
    let reads=0,consent=0;
    dialog.showMessageBox=async()=>({response:consent});
    clipboard.readText=()=>{reads++;return '示例内容'.repeat(700);};
    await click('#attach');await pause(90);assert.equal(reads,0);
    consent=1;
    await click('#attach');await pause(160);assert.equal(reads,1);assert(data.cfg.clipboardAck);
    assert((await pet('document.querySelector("#attach").title')).includes('2000'));
    await pet('let p=document.getElementById("prompt");p.value="第一行\\n第二行\\n第三行";p.dispatchEvent(new Event("input"))');
    assert(await inside('#talk,#quickChat,#caption,#prompt,#expand'));
    await shot('attached');
    await click('#expand');
    await until(()=>win.panelOpen,'panel failed');
    await until(()=>panel('document.querySelector("#message")?.value.includes("第一行")'),'draft not handed off');
    assert(await panel('!!document.querySelector("#detach")'));
    assert(!win.petWin.isFocusable());
    await panel('document.getElementById("detach").click()');
    await require('./panel-desktop.cjs')({win,data,patch,panel,pet,until,pause,dir});
    win.closePanel();await pause(40);assert(win.panelOpen);
    win.openPanel('home');await pause(170);assert(win.panelOpen);
    win.closePanel();await pause(215);assert(!win.panelOpen);
    hotkey('quickChat');
    await until(()=>pet('document.activeElement.id==="prompt"'),'reopening quick chat');
    await pet('document.getElementById("prompt").value="几点";document.getElementById("quickChat").requestSubmit()');
    await until(()=>pet('document.getElementById("zh").textContent.includes("现在")'),'no quick reply');
    assert(!win.petWin.isFocusable());
    assert.equal(data.stats.talk,2);
    await shot('reply');
    await openRing();
    await click('[data-ring="lock"]');await pause(250);
    assert(data.cfg.lockedPose);assert.equal(await pet('document.getElementById("figure").dataset.clip'),data.cfg.lockedPose);
    patch({lockScope:'30m'});assert(data.cfg.lockUntil>Date.now());
    data.cfg.lockUntil=Date.now()-1;background(Date.now());assert.equal(data.cfg.lockedPose,'');
    act('sleep');await pause(450);
    assert.match(await pet('document.getElementById("figure").dataset.clip'),/CLOSE/);
    act('sleep');await pause(450);
    act('pose','WIN_A_TYPEB');await pause(250);
    assert.equal(await pet('document.getElementById("figure").dataset.clip'),'WIN_A_TYPEB');
    patch({form:'chibi',chibiSize:120});
    await pause(900);
    assert(await pet('document.body.classList.contains("chibi")'));
    await shot('chibi');
    const initial=win.petWin.getBounds();
    console.log('chibi bounds',initial);
    assert(initial.width>=318 && initial.height>=300);
    const q=await pet('desk.init().then(i=>i.chibi)');
    if (q.CHIBI_IDLE && q.CHIBI_HAPPY) {
      const clip=()=>pet('document.getElementById("figure").dataset.clip');
      await until(async()=>await clip()==='CHIBI_IDLE','chibi idle missing');
      if (q.CHIBI_IDLE.mask) assert((await pet('desk.mask("CHIBI_IDLE")')).data.length);
      if (q.CHIBI_WALK && q.CHIBI_DRAG && q.CHIBI_WORK && q.CHIBI_SLEEP) {
        const expectClip=async id=>until(async()=>await clip()===id,'Missing action '+id);
        if (!(await pet('document.body.classList.contains("reduced")'))) {
          patch({patrol:true,passthrough:true});
          await until(()=>Math.abs(win.petWin.getBounds().x-initial.x)>8,'automatic patrol did not move',5500);
          await expectClip('CHIBI_WALK');
          patch({patrol:false,passthrough:false});
          await expectClip('CHIBI_IDLE');
        }
        win.pet('walk',-1);await expectClip('CHIBI_WALK');
        assert.equal(await pet('document.body.style.getPropertyValue("--face")'),'-1');
        win.pet('walk',0);
        win.pet('dragMotion',{vx:-300,vy:50});await expectClip('CHIBI_DRAG');
        win.pet('dragEnd',{vy:300,flying:true});
        win.pet('agent:state',{provider:'codex',state:'working',detail:'foreground'});
        await expectClip('CHIBI_WORK');
        win.pet('agent:state',{provider:'codex',state:'idle',detail:''});
        act('sleep');await expectClip('CHIBI_SLEEP');
        act('sleep');
      }
      act('head');
      await until(async()=>await clip()==='CHIBI_HAPPY','chibi happy missing');
      await pause(300);await shot('happy');
      patch({chibiSize:168});
      await pause(300);await shot('chibi-default');
      if (process.argv.includes('--shots')) {
        await pet('document.body.style.background="#25242a"');await pause(120);await shot('chibi-matte');
        await pet('document.body.style.background=""');
      }
      console.log('chibi actions verified',Object.keys(q));
    }
    patch({form:'2d',size:272});await pause(780);
    win.peek('right');await pause(820);
    const b=win.petWin.getBounds(),a=screen.getDisplayMatching(b).workArea;
    console.log('peek',b,a);
    assert(b.x+b.width>a.x+a.width);
    win.reveal(1200);await pause(620);
    assert(win.petWin.getBounds().x<b.x);
    win.peek('');await pause(100);
    for (const state of ['thinking','streaming','working','waiting','done','error','idle']) {
      win.pet('agent:state',{provider:'codex',state,detail:''});
      await pause(85);
      assert.equal(await pet('document.getElementById("soul").dataset.state'),state);
    }
    patch({reduced:true,quiet:true});
    focus('start');assert(data.focus);focus('pause');assert(data.focus.remaining);focus('resume');focus('stop');
    assert(!data.focus);
    if (await safeStorage.isAsyncEncryptionAvailable()) {
      await ai.manage('save',{provider:'codex',key:'test-key-only-1234567'});
      const vault=fs.readFileSync(path.join(dir,'providers_vault.bin'));
      assert(!vault.includes('test-key-only'));
      assert(!JSON.stringify(ai.status()).includes('test-key-only'));
      const decoded=await safeStorage.decryptStringAsync(vault.subarray(8));
      assert.equal(JSON.parse(decoded.result).codex.key,'test-key-only-1234567');
      await ai.manage('remove','codex');
    }
    store.flush();
    assert(!fs.readFileSync(path.join(dir,'nightshift.json'),'utf8').includes('示例内容'));
    assert.deepEqual(errors,[]);
    console.log('PASS desktop');app.quit();
  } catch(e) {console.error(e,errors);app.exit(1);}
});
require('../main');
