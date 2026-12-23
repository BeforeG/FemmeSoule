'use strict';
// Capture actual Electron windows with a throwaway profile. Never contact a provider.
const {app}=require('electron');
const path=require('node:path'),fs=require('node:fs'),os=require('node:os');
const {day}=require('../lib/time');
const {note}=require('../lib/store');
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'fs-m6-capture-'));
const out=path.resolve(__dirname,'../../tools/tmp/qa');
fs.mkdirSync(out,{recursive:true});
process.env.FEMME_TEST='1';process.env.FEMME_USERDATA=dir;
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const now=Date.now();
const simulated=n=>({date:day(now),used:0,tokens:0,calls:Array.from({length:n},(_,i)=>now-90*60000+i*10000)});
fs.writeFileSync(path.join(dir,'provider_usage.json'),JSON.stringify({codex:simulated(17),deepseek:simulated(26),gemini:simulated(6)}));
// The time samples above are local display data, never credentials or remote responses.
const errors=[];
app.on('browser-window-created',(_,w)=>{
  w.webContents.setBackgroundThrottling(false);
  w.webContents.on('console-message',e=>{
    if (e.level==='error') {console.error(e.message,e.sourceId,e.lineNumber);errors.push(e.message);}
  });
});
setTimeout(()=>{console.error('Timed out');app.exit(1);},45000);
async function until(check,label) {
  for(let i=0;i<65;i++) {if (await check()) return;await pause(80);}
  throw Error(label);
}
app.on('nightshift-test',async({win,data,patch})=>{
  const pet=code=>win.petWin.webContents.executeJavaScript(code);
  const panel=code=>win.panelWin.webContents.executeJavaScript(code);
  const inspect=process.argv.includes('--extra-qa');
  if (inspect) console.log('Additional QA captures',dir);
  const shot=async(name,w=win.panelWin,folder=out)=>{
    await w.webContents.executeJavaScript('Promise.all([document.fonts.ready,...Array.from(document.images).filter(i=>i.loading!=="lazy" || i.getBoundingClientRect().top<innerHeight).map(i=>i.decode().catch(()=>{}))]).then(()=>true)');
    await pause(380);
    // Compositor animations may begin late when a transparent window first becomes visible.
    await w.webContents.executeJavaScript(`(async()=>{
      const frame=()=>new Promise(resolve=>requestAnimationFrame(()=>resolve()));
      await frame();
      const transitions=document.getAnimations().filter(a=>a.playState==='running' && a.effect.getComputedTiming().endTime<=650);
      await Promise.allSettled(transitions.map(a=>a.finished));
      await frame();await frame();
    })()`);
    if (w===win.panelWin) await until(()=>panel('getComputedStyle(document.querySelector("#view")).opacity==="1"'),'panel still fading');
    const image=await w.webContents.capturePage();
    if (image.isEmpty()) throw Error('Empty capture '+name);
    fs.writeFileSync(path.join(folder,'m6_'+name+'.png'),image.toPNG());
    console.log(name,image.getSize());
  };
  try {
    data.welcomed=true;
    patch({size:312,muted:true,chatter:0,patrol:false,agentLink:false,hideOnFullscreen:false,edgePeek:false});
    await until(()=>win.visible(),'pet unavailable');
    await until(()=>pet('!!document.querySelector("video.front")'),'2D not ready');
    await pause(700);
    await pet('window.dispatchEvent(new MouseEvent("contextmenu",{clientX:innerWidth/2,clientY:innerHeight-12,button:2}))');
    await until(()=>pet('document.querySelector("#ring").classList.contains("open")'),'ring failed');
    await shot('pet_2d_ring',win.petWin);
    await pet('document.querySelector("[data-ring=chat]").click()');
    await pause(350);
    await pet('window.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}))');
    patch({form:'chibi',chibiSize:210});
    await until(()=>pet('document.getElementById("figure").dataset.clip?.startsWith("CHIBI_")'),'Q form failed');
    await pause(550);
    win.pet('quickChat');await pause(250);
    win.pet('agent:state',{provider:'codex',state:'thinking',detail:''});
    await pet('document.getElementById("prompt").value="今晚，陪我看店吧。"');
    await shot('pet_chibi_quick',win.petWin);
    win.pet('agent:state',{provider:'local',state:'idle',detail:''});
    await pet('window.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}))');
    Object.assign(data.stats,{touch:12,talk:8,focus:50,matches:2});
    data.notes=[note({text:'取回寄到酒馆的包裹',time:'18:30'}),note({text:'给窗边的薄荷浇水',time:'22:00',repeat:true}),note({text:'补齐吧台的冰块',done:true})];
    const gateway={mode:'cli',baseUrl:'http://127.0.0.1:4141/v1',window5hLimit:45};
    patch({form:'2d',cover:4,activeProvider:'codex',providers:{codex:{...gateway,model:'gpt-5'},deepseek:gateway,gemini:gateway}});
    await pause(550);
    async function open(route,tab) {
      win.openPanel(route);
      await until(()=>win.panelOpen && panel('document.querySelector("#view").dataset.tab==='+JSON.stringify(tab)),route+' failed');
      await pause(230);
    }
    await open('home','bar');
    await panel('document.querySelector("#task").value="整理今晚的酒单"');
    await shot('panel_bar');
    await open('chat','chat');
    const sample=require('../assets/voices.json').find(v=>v.dur && v.file && v.zh?.includes('最擅长“存酒”'));
    win.panel('quickReply',{text:'今天有点累，想听首轻松的歌。',line:{text:'坐近一点吧，给你留了个安静的位置。',pose:5}});
    win.panel('quickReply',{text:'你还有什么拿手绝活？',line:{text:sample.zh,pose:9,voice:sample.id}});
    await pause(160);await panel('document.activeElement.blur()');
    await shot('panel_chat');
    await open('library','archive');
    if (inspect) {
      await panel('document.querySelector(".listen").click()');
      await shot('voices',win.panelWin,dir);
      await panel('document.querySelector("[data-archive=art]").click()');
      await shot('album',win.panelWin,dir);
    }
    await panel('document.querySelector("[data-archive=poses]").click()');
    await shot('panel_archive');
    await open('settings','settings');
    await panel('document.querySelector("[data-expand=codex]").click()');
    await pause(480);await shot('panel_settings');
    await open('game','bar');
    await panel('document.querySelector("#board button").click()');
    await shot('panel_sheet');
    if (inspect) {
      await open('music','bar');
      await shot('music',win.panelWin,dir);
      await open('home','bar');
      win.panelWin.setBounds({...win.panelWin.getBounds(),height:520});
      await shot('compact',win.panelWin,dir);
    }
    if (errors.length) throw Error('Renderer errors');
    console.log('PASS capture',out);app.quit();
  } catch(error) {console.error(error);app.exit(1);}
});
require('../main');
