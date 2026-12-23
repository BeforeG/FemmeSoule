'use strict';
const {shell,clipboard,safeStorage}=require('electron');
const http=require('node:http');
const assert=require('node:assert/strict');
const path=require('node:path');
const {providerIds}=require('../lib/store');

module.exports=async function panelDesktop({win,data,patch,panel,pet,until,pause,dir}) {
  const js=panel;
  const find=selector=>'document.querySelector('+JSON.stringify(selector)+')';
  const click=async selector=>{
    await until(()=>js('!!'+find(selector)),selector+' missing');
    await js(find(selector)+'.click()');await pause(60);
  };
  const input=async(selector,value,type='change')=>{
    await js(`(()=>{const el=${find(selector)};el.value=${JSON.stringify(value)};el.dispatchEvent(new Event("${type}",{bubbles:true}))})()`);
    await pause(70);
  };
  const key=async(key,ctrlKey=false)=>{
    await js(`document.activeElement.dispatchEvent(new KeyboardEvent("keydown",{key:${JSON.stringify(key)},ctrlKey:${ctrlKey},bubbles:true,cancelable:true}))`);
    await pause(75);
  };
  const tab=()=>js('document.querySelector("#view").dataset.tab');
  async function open(link,want) {
    win.openPanel(link);await pause(100);assert.equal(await tab(),want,link);
  }
  const count=selector=>js('document.querySelectorAll('+JSON.stringify(selector)+').length');
  const noOverflow=async()=>{
    const wide=await js(`Array.from(document.querySelectorAll('main,#tabs,#view,.options,.counter,.fields,.provider,.summary,.composer,#miniPlayer,.today,.poseGrid,.drawer')).filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+2).map(el=>[el.id||el.className,el.clientWidth,el.scrollWidth])`);
    assert.deepEqual(wide,[],await tab()+' horizontal overflow '+JSON.stringify(wide));
  };
  assert.equal(await count('#tabs [role=tab]'),4);
  assert.equal(await count('#detach'),0);
  for(let i=0;i<4;i++) {await key(String(i+1),true);assert.equal(await tab(),['bar','chat','archive','settings'][i]);}
  await key('ArrowRight');assert.equal(await tab(),'bar');
  await key('ArrowLeft');assert.equal(await tab(),'settings');
  await open('focus','bar');
  assert(await js('document.querySelector("#focus").classList.contains("flash")'));
  await click('[data-min="15"]');assert.equal(data.cfg.focusMin,15);
  await input('#task','清点杯子','input');await click('#start');
  assert.equal(data.focus.task,'清点杯子');await click('#start');assert(data.focus.remaining);
  await click('#stop');assert(await js('document.querySelector("#confirm").open'));
  await click('#confirm [value=ok]');assert.equal(data.focus,null);
  await open('notes','bar');
  assert(await js('document.querySelector("#notes").classList.contains("flash")'));
  await input('#newNote','晚安','input');await click('#schedule');await input('#dueTime','22:30');
  await click('.timePicker [type=checkbox]');await click('.timePicker .btn-primary');await click('#addNote');
  assert.equal(data.notes[0].time,'22:30');assert(data.notes[0].repeat);
  await click('[data-op=edit]');await input('.noteEdit','洗杯子','input');await click('[data-op=save]');
  assert.equal(data.notes[0].text,'洗杯子');await click('[data-op=done]');assert(data.notes[0].done);
  await click('#moreNotes');assert(await js('document.querySelector("#noteList").classList.contains("expanded")'));
  const normal=win.panelWin.getBounds();
  win.panelWin.setBounds({...normal,height:520});await pause(280);
  assert.equal(await js('getComputedStyle(document.querySelector("#sign")).height'),'56px');
  assert.equal(await js('getComputedStyle(document.querySelector("#tabs")).height'),'36px');
  assert(await js('document.querySelector("#miniPlayer").getBoundingClientRect().bottom<=innerHeight'));
  await noOverflow();win.panelWin.setBounds(normal);await pause(200);
  await open('music','bar');assert.equal(await count('[data-track]'),22);
  await click('#loop');assert.equal(data.cfg.loop,'one');
  await input('[data-slider=musicVolume]','0.16','input');assert.equal(data.cfg.musicVolume,.16);
  await key('Escape');await pause(220);assert(await js('document.querySelector("#sheet").hidden'));
  await open('game','bar');assert.equal(await count('[data-pair]'),12);
  await js(`(()=>{const cards=Array.from(document.querySelectorAll('[data-pair]'));const first=cards.shift();first.click();cards.find(v=>v.dataset.pair===first.dataset.pair).click();})()`);
  assert.equal(await count('#board button:disabled'),2);
  await click('#handle');await pause(230);assert(await js('document.querySelector("#sheet").hidden'));
  await open('library','archive');
  const total=await count('.voiceRow');assert(total>6 && total<=23);
  assert.equal(await js('document.getElementById("spacer").offsetHeight'),683*52);
  await js('document.querySelector("#voices").scrollTop=5200');await pause(110);
  assert.equal(await js('document.querySelector(".voiceRow").offsetTop'),94*52);
  await key('1',true);await key('3',true);
  assert.equal(await js('document.querySelector("#voices").scrollTop'),5200);
  await click('[data-cat="END"]');assert.equal(await count('.voiceRow'),0);
  await click('#reveal');assert.equal(await count('.voiceRow'),11);
  await click('[data-cat=""]');
  const voice=require('../assets/voices.json').find(v=>v.dur>2 && v.zh && v.ja && v.file);
  for(const query of [voice.zh,voice.ja]) {
    await input('#voiceSearch',query,'input');assert(await count('[data-voice="'+voice.id+'"]'));
  }
  await click('.favourite');assert.equal(data.stars.length,1);
  await click('.listen');await until(()=>js('!!document.querySelector(".voiceRow.playing canvas")'),'waveform missing');
  await click('[data-archive=stars]');assert.equal(await count('.voiceRow'),1);
  await click('[data-archive=art]');assert.equal(await count('[data-cover]'),8);assert.equal(await count('[data-stamp]'),10);
  await click('[data-cover="4"]');assert.equal(data.cfg.cover,4);
  await click('[data-archive=poses]');assert.equal(await count('[data-pose]'),60);await noOverflow();
  await click('[data-lock=CHIBI_WALK]');
  assert.equal(data.cfg.form,'chibi');assert.equal(data.cfg.lockedPose,'CHIBI_WALK');
  await until(()=>pet('document.getElementById("figure").dataset.clip==="CHIBI_WALK"'),'cross-form lock');
  await click('[data-segment=lockScope] [data-value="30m"]');assert(data.cfg.lockUntil>Date.now());
  await click('#poseLock .switch');assert.equal(data.cfg.lockedPose,'');
  await click('[data-pose=WIN_A_TYPEB]');
  await until(()=>pet('document.getElementById("figure").dataset.clip==="WIN_A_TYPEB"'),'manual 2D preview');
  await open('chat','chat');await noOverflow();
  assert.equal(await count('#providers button'),4);
  assert.match(await js('document.querySelector("#message").value'),/第一行/);
  await input('#message','现在几点','input');await click('#send');
  await until(()=>data.stats.talk===1,'local chat');await until(()=>js('!document.getElementById("send").disabled'),'send disabled');
  await click('#noteReply');assert(data.notes[0].text.includes('现在'));
  let copied='';clipboard.writeText=t=>{copied=t;};await click('#copyReply');assert(copied.includes('现在'));
  await click('#attach');assert(await count('#detach'));await click('#detach');
  await click('#providers [data-provider=gemini]');assert.equal(await tab(),'settings');
  assert(await js('document.querySelector("[data-expand=gemini]").ariaExpanded==="true"'));
  await open('ai','settings');await pause(300);
  // All three renderer forms use the same isolated OpenAI-compatible loopback endpoint.
  const requests=[];
  let stalled=false;
  const server=http.createServer((req,res)=>{
    const chunks=[];
    req.on('data',chunk=>chunks.push(chunk));
    req.on('end',()=>{
      const body=JSON.parse(Buffer.concat(chunks).toString());
      requests.push({url:req.url,auth:req.headers.authorization,model:body.model});
      res.writeHead(200,{'Content-Type':'text/event-stream'});
      res.write('data: '+JSON.stringify({choices:[{delta:{content:'联调成功'}}]})+'\n\n');
      if (!stalled) res.end('data: [DONE]\n\n');
    });
  });
  await new Promise((resolve,reject)=>server.once('error',reject).listen(0,'127.0.0.1',resolve));
  const base='http://127.0.0.1:'+server.address().port;
  try {
  for (const [i,id] of providerIds.entries()) {
    const selector='[data-model='+id+'] ';
    await click(selector+'[data-value=cli]');
    const url=base+'/'+id+'/v1';
    await input(selector+'[data-field=baseUrl]',url);
    await input(selector+'[data-field=window5hLimit]',18+i);
    assert.equal(data.cfg.providers[id].window5hLimit,18+i);
    assert.equal(data.cfg.providers[id].mode,'cli');
    assert.equal(await count(selector+'.quota .cups i.on'),5);
    await input(selector+'[data-field=model]','fixture-model');
    assert.equal(data.cfg.providers[id].model,'fixture-model');
    await click(selector+'[data-value=api]');assert.equal(data.cfg.providers[id].mode,'api');
    await input(selector+'[data-field=dailyLimit]',9+i);
    assert.equal(data.cfg.providers[id].dailyLimit,9+i);
    assert.equal(await count(selector+'[type=password]'),1);
    if (id==='deepseek') assert.equal(await count(selector+'[data-ai=balance]'),1);
    await input(selector+'[data-field=baseUrl]','http://public.example/v1');
    assert.equal(data.cfg.providers[id].baseUrl,url);
    await click(selector+'[data-value=cli]');await noOverflow();
    const canEncrypt=await safeStorage.isAsyncEncryptionAvailable();
    if (i===0 && canEncrypt) {
      await input(selector+'[type=password]','example-loopback-secret','input');
      await click(selector+'[data-ai=save]');
      await until(()=>js('!'+find(selector+'[data-ai=remove]')+'.disabled'),'encrypted key unavailable');
      assert.equal(await js(find(selector+'[type=password]')+'.value'),'');
    }
    await click(selector+'[data-ai=test]');
    await until(()=>requests.length===i+1 && js('!'+find(selector+'[data-ai=test]')+'.disabled'),id+' loopback request');
    assert.deepEqual(requests[i],{url:'/'+id+'/v1/chat/completions',model:'fixture-model',
      auth:i===0 && canEncrypt?'Bearer example-loopback-secret':undefined});
    assert.match(await js(find(selector+'.quotaLine')+'.textContent'),/近 5 小时 1\//);
    if (i===0 && canEncrypt) {
      await click(selector+'[data-ai=remove]');await click('#confirm [value=ok]');
      await until(()=>js(find(selector+'[data-ai=remove]')+'.disabled'),'key not removed');
    }
  }
  await click('#manage');assert.equal(await count('#sheet[data-kind=memory]'),1);await click('#dismiss');await pause(220);
  await click('[data-jump=shape]');await pause(500);assert(data.cfg.openCards.includes('shape'));
  await click('[data-switch=passthrough]');assert(await js('document.querySelector("#confirm").open'));
  await click('#confirm [value=cancel]');assert(!data.cfg.passthrough);
  await click('[data-jump=sound]');await pause(490);
  await input('[data-setting=birthday]','02-29');assert.equal(data.cfg.birthday,'02-29');
  await click('[data-jump=about]');await pause(500);await noOverflow();
  let opened='';shell.openPath=async p=>{opened=p;return '';};
  await pet('desk.openDataDir()');assert.equal(opened,'');
  await click('#openDataDir');assert.equal(path.resolve(opened),path.resolve(dir));
  await open('home','bar');await click('#choose');await click('#popover [data-provider=codex]');
  assert.equal(data.cfg.activeProvider,'codex');
  await open('chat','chat');assert((await js('document.querySelector("#log").textContent')).includes('换成 GPT·Codex'));
  stalled=true;
  await input('#message','取消这一句'.repeat(30),'input');await click('#send');
  await until(()=>js('document.getElementById("waitingSoul")?.dataset.state==="streaming"'),'streaming pulse');
  await click('.mine .messagePages button:last-child');
  assert.match(await js('document.querySelector(".mine .messagePages small").textContent'),/^2 \//);
  await click('#cancelChat');
  await until(()=>js('!document.getElementById("cancelChat")'),'stream cancellation');
  assert.equal(data.stats.talk,1);
  assert.equal(requests.length,4);assert.equal(requests[3].auth,undefined);
  assert((await js('document.getElementById("log").textContent')).includes('已取消'));
  await click('#providers [data-provider=local]');assert.equal(data.cfg.activeProvider,'local');
  } finally {server.closeAllConnections();server.close();}
  patch({lockScope:'session',activeProvider:'local',form:'2d',focusMin:25});
  console.log('PASS panel routes, keyboard, drawers, notes, compact mode, 699 voices, 60 poses and provider forms');
};
