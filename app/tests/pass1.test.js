'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {settings,normalise,createStore}=require('../lib/store');
const {layout,peekRect,panelNear,position,strength}=require('../lib/geometry');
const {spring,velocity,edgeSide,launch,flight}=require('../lib/motion');
const {library,allVoices,actions}=require('../lib/lines');
const {readChibi}=require('../lib/chibi');
const {createProviders,parseReply}=require('../lib/providers');
const {day}=require('../lib/time');

function temp(t) {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'fs-m6-unit-'));
  t.after(()=>{
    if (path.dirname(dir)===path.resolve(os.tmpdir()) && /^fs-m6-unit-[a-z0-9]+$/i.test(path.basename(dir)))
      fs.rmSync(dir,{recursive:true,force:true});
  });
  return dir;
}
// This deterministic test double only exercises serialization and framing.
// The desktop smoke test separately checks Electron's own safeStorage.
const storage={isEncryptionAvailable:()=>true,encryptString:s=>Buffer.from(Buffer.from(s).toString('base64')),
  decryptString:b=>Buffer.from(b.toString(),'base64').toString()};
const fakeRunner={findCli:id=>id+'.exe',runCli:async()=> '测试成功',launchCliLogin:async()=>{}};
const fixture=async(t,options={},fetch=()=>{throw Error('unexpected fetch');},runner=fakeRunner,dir=temp(t))=>{
  const cfg=settings(options),events=[];
  const ai=await createProviders(dir,()=>cfg,{safeStorage:storage,net:{fetch},runner,emit:e=>events.push(e)});
  t.after(()=>ai.dispose());
  return {ai,events,dir,cfg};
};
const key='fixture-api-token-ignored';
const json=v=>new Response(JSON.stringify(v),{headers:{'Content-Type':'application/json'}});
function sse(content,headers={}) {
  const bytes=Buffer.from('data: '+JSON.stringify({choices:[{delta:{content}}]})+'\r\n\r\ndata: {"choices":[],"usage":{"total_tokens":71}}\n\ndata: [DONE]\n\n');
  return new Response(new ReadableStream({start(c){
    for (let i=0;i<bytes.length;i+=3) c.enqueue(bytes.subarray(i,i+3));
    c.close();
  }}),{headers:{'Content-Type':'text/event-stream; charset=utf-8',...headers}});
}
test('v2 saves keep legacy fields, user records and partial provider changes',t=>{
  const dir=temp(t),now=Date.now();
  const old={version:2,cfg:{aiEnabled:true,aiDailyLimit:37,aiModel:'legacy',lockedPose:'BOW_A'},
    stats:{date:day(now),touch:77},stars:['a'],stamps:['chat'],notes:[{id:'keep',text:'第一条'}]};
  fs.writeFileSync(path.join(dir,'nightshift.json'),JSON.stringify(old));
  const store=createStore(dir,now),d=store.data;
  assert.equal(d.cfg.activeProvider,'deepseek');
  assert.equal(d.cfg.providers.deepseek.dailyLimit,37);
  assert.equal(d.cfg.lockedPose,'');
  d.cfg=settings({chibiSize:800,form:'bad',physics:'lively',openCards:['models','models','voice'],
    hotkeys:{mute:'Ctrl+Shift+K',recall:'invalid'},providers:{deepseek:{mode:'cli',key:'blocked'},
    gemini:{baseUrl:'http://example.com'},codex:{baseUrl:'http://127.0.0.1:1234/v1/'}}},d.cfg);
  assert.equal(d.cfg.form,'2d');assert.equal(d.cfg.chibiSize,260);assert.equal(strength(d.cfg),1.35);
  assert.equal(d.cfg.hotkeys.recall,'CommandOrControl+Alt+F');assert.equal(d.cfg.hotkeys.mute,'Ctrl+Shift+K');
  assert.equal(d.cfg.providers.deepseek.model,'legacy');assert(!('key' in d.cfg.providers.deepseek));
  assert.equal(d.cfg.providers.gemini.baseUrl,'');assert.equal(d.cfg.providers.codex.baseUrl,'http://127.0.0.1:1234/v1');
  assert.deepEqual(d.cfg.openCards,['models','voice']);
  store.flush();
  const saved=createStore(dir,now).data;
  assert.equal(saved.notes[0].id,'keep');assert.deepEqual(saved.stars,old.stars);
  assert.deepEqual(saved.stamps,old.stamps);assert.equal(saved.stats.touch,77);
  assert.equal(normalise({cfg:{lockedPose:'BOW_A',lockScope:'30m',lockUntil:now+12}},now).cfg.lockedPose,'BOW_A');
});
test('bottom anchor, minimum layout, peek and height-constrained panel work on negative displays',()=>{
  const a={x:-1440,y:55,width:1440,height:850};
  const c=settings({dock:'free',cx:-800,base:845,size:160});
  for (const cfg of [c,{...c,form:'chibi',chibiSize:120}]) {
    const l=layout(cfg,a),b=position(cfg,a);
    assert.equal(l.width,318);assert.equal(l.height,300);assert.equal(b.y+b.height,845);
    const left=peekRect(cfg,a,'left'),right=peekRect(cfg,a,'right');
    assert(left.x<a.x);assert(right.x+right.width>0);assert.equal(left.y,b.y);
    assert.equal(panelNear(b,a).height,620);assert.equal(panelNear(b,{...a,height:536}).height,520);
  }
});
test('drag speed, edge attraction, spring convergence and damped throw',()=>{
  const a={x:0,y:0,width:1440,height:900},b={x:700,y:10,width:318,height:300};
  const v=velocity([{x:0,y:0,t:0},{x:100,y:0,t:48}]);
  assert(v.vx>1100);
  assert.equal(launch(b,v,a,{reduced:true}),null);assert.equal(launch(b,v,a,{physics:'off'}),null);
  assert.equal(edgeSide({...b,x:28},a),'left');
  const p=launch(b,v,a,{});let hits=0,done=false;
  for (let n=0;n<300 && !done;n++) {
    const step=flight(p,a,.016,false);
    if (step.land) hits++;
    done=step.done;
  }
  assert(hits>=2 && done);assert.equal(p.y,600);
  const wall=launch({...b,x:1110},v,a,{});
  assert.equal(flight(wall,a,.016,true).peek,'right');
  const from={x:0,y:0,vx:0,vy:0};
  for(let k=0;k<100;k++) spring(from,{x:440,y:-120},.016);
  assert.deepEqual(from,{x:440,y:-120,vx:0,vy:0});
});
test('voice and action catalogues resolve, partial chibi manifests can appear later',t=>{
  assert.equal(allVoices.length,709);assert.equal(library().voices.length,128);
  for (const id of Object.values(actions).flat()) assert(require('../assets/clips.json').clips[id]);
  const dir=temp(t);
  assert.deepEqual(readChibi(dir),{});
  fs.writeFileSync(path.join(dir,'chibi.json'),JSON.stringify({clips:{CHIBI_IDLE:{file:'chibi/idle.webm'},WALK:'../other.webm'}}));
  assert.deepEqual(readChibi(dir),{});
  fs.mkdirSync(path.join(dir,'chibi'));fs.writeFileSync(path.join(dir,'chibi','idle.webm'),'fixture');
  assert.deepEqual(Object.keys(readChibi(dir)),['CHIBI_IDLE']);
});
test('legacy encrypted key and memory counters migrate once, balance levels use CNY',async t=>{
  const dir=temp(t),oldFile=path.join(dir,'ai_key.bin');
  fs.writeFileSync(oldFile,Buffer.concat([Buffer.from('FSDKEY01'),storage.encryptString(JSON.stringify({key}))]));
  fs.writeFileSync(path.join(dir,'night-memory.bin'),Buffer.concat([Buffer.from('FSDBLOB1'),
    storage.encryptString(JSON.stringify({used:3,date:day(Date.now())}))]));
  let calls=0,amount='18.42';
  const fetch=async(url,o)=>{
    assert.equal(o.headers.Authorization,'Bearer '+key);
    if (url.endsWith('/chat/completions')) return sse('{"say":"欢迎","emotion":"happy"}');
    assert.equal(url,'https://api.deepseek.com/user/balance');assert.equal(o.method,'GET');calls++;
    return json({is_available:true,balance_infos:[{currency:'CNY',total_balance:amount}]});
  };
  const {ai,cfg}=await fixture(t,{aiEnabled:true},fetch,fakeRunner,dir);
  assert.equal(cfg.activeProvider,'deepseek');assert.equal(ai.status().count,3);
  assert(!fs.existsSync(oldFile));assert(!JSON.stringify(ai.status()).includes(key));
  assert(!fs.readFileSync(path.join(dir,'providers_vault.bin')).includes(key));
  await ai.refreshBalance();assert.equal(ai.quota('deepseek').text,'¥18.42');
  assert.equal((await ai.chat('你好')).pose,9);assert.equal(calls,1);
  for (const [v,level] of [['5','low'],['1','crit']]) {
    amount=v;assert.equal((await ai.testConnection('deepseek')).level,level);
  }
  await ai.manage('remove','deepseek');
  const another=await fixture(t,{},fetch,fakeRunner,dir);
  assert.equal(another.ai.status().hasKey,false);
});
test('SSE split inside UTF-8, API usage and real rate headers override daily counts',async t=>{
  const {ai,events}=await fixture(t,{activeProvider:'codex'},async(url,o)=>{
    assert.equal(url,'https://api.openai.com/v1/chat/completions');
    assert.equal(o.headers.Authorization,'Bearer '+key);assert(JSON.parse(o.body).stream);
    return sse('{"say":"听到了","emotion":"gentle"}',{'x-ratelimit-limit-requests':'100',
      'x-ratelimit-remaining-requests':'64','x-ratelimit-reset-requests':'12s'});
  });
  await ai.manage('save',{provider:'codex',key});
  const r=await ai.chat('测试');
  assert.equal(r.text,'听到了');assert.equal(r.pose,5);
  assert.deepEqual(events.map(e=>e.state),['thinking','streaming','done']);
  assert.equal(ai.quota('codex').pct,64);assert.equal(ai.quota('codex').cups,4);
  assert.equal(ai.status().providers.codex.tokens,71);
});
test('Gemini request and daily limit, no attachment in memory, no secret on changed origin',async t=>{
  const {ai,cfg}=await fixture(t,{activeProvider:'gemini',remember:true,
    providers:{gemini:{model:'a/b',dailyLimit:2}}},async(url,o)=>{
    assert(url.endsWith('/v1beta/models/a%2Fb:generateContent'));
    assert.equal(o.headers['x-goog-api-key'],key);
    assert(JSON.parse(o.body).contents.at(-1).parts[0].text.includes('临时附件'));
    return json({candidates:[{content:{parts:[{text:'嗯哼'}]}}],usageMetadata:{totalTokenCount:17}});
  });
  await ai.manage('save',{provider:'gemini',key});
  assert.equal((await ai.chat('看一下','临时附件')).text,'嗯哼');
  assert.equal(ai.status().history,0);assert.equal(ai.status().providers.gemini.tokens,17);
  assert.equal(ai.quota('gemini').pct,50);await ai.chat('看一下','临时附件');
  assert.match((await ai.chat('again')).error,/上限/);
  cfg.providers.gemini.baseUrl='https://gateway.invalid';
  assert.match((await ai.chat('test')).error,/密钥/);
});
test('CLI window persists and expires, secondary fallback and cancellation do not recurse',async t=>{
  const options={activeProvider:'gemini',fallbackProvider:'codex',providers:{codex:{mode:'cli',window5hLimit:5}}};
  const {ai,events,dir}=await fixture(t,options);
  const answer=await ai.chat('text');assert(answer.error);assert.equal(answer.text,'测试成功');
  assert.equal(ai.quota('codex').pct,80);
  assert.deepEqual(events.map(e=>e.state),['thinking','error','thinking','working','done']);
  const again=await fixture(t,options,undefined,fakeRunner,dir);
  assert.equal(again.ai.quota('codex').pct,80);
  const file=path.join(dir,'provider_usage.json'),raw=JSON.parse(fs.readFileSync(file,'utf8'));
  raw.codex.calls=[Date.now()-5*3600000-1];fs.writeFileSync(file,JSON.stringify(raw));
  const expired=await fixture(t,options,undefined,fakeRunner,dir);
  assert.equal(expired.ai.quota('codex').pct,100);
  const cancel=await fixture(t,{...options,activeProvider:'codex',fallbackProvider:'deepseek'},undefined,
    {...fakeRunner,runCli:(_id,_file,_model,_list,sig)=>new Promise((_,reject)=>sig.addEventListener('abort',reject))});
  const task=cancel.ai.chat('text');cancel.ai.cancel();
  assert((await task).cancelled);assert.equal(cancel.events.at(-1).state,'idle');
});
test('provider reply parsing accepts fenced JSON and normal prose, rejects unsafe or broken output',()=>{
  assert.equal(parseReply('```json\n{"say":"好","emotion":"happy"}\n```').pose,9);
  assert.equal(Array.from(parseReply('好'.repeat(230)).text).length,180);
  assert.throws(()=>parseReply('干 杯'));assert.throws(()=>parseReply('{"say":'));
});
test('CLI gateway uses the explicit origin and tracks the 5h window without a provider key',async t=>{
  const {ai}=await fixture(t,{activeProvider:'deepseek',
    providers:{deepseek:{mode:'cli',baseUrl:'http://127.0.0.1:4141/v1',window5hLimit:10}}},
    async(url,options)=>{
      assert.equal(url,'http://127.0.0.1:4141/v1/chat/completions');
      assert.equal(options.headers.Authorization,undefined);
      return json({choices:[{message:{content:'欢迎回来'}}],usage:{total_tokens:35}});
    },{...fakeRunner,findCli:()=>''});
  const r=await ai.chat('嗨');
  assert.equal(r.text,'欢迎回来');
  assert.equal(ai.quota('deepseek').pct,90);
  assert.equal(ai.status().count,0);
});
test('a corrupt vault is preserved when encryption keys are inaccessible',async t=>{
  const dir=temp(t),file=path.join(dir,'providers_vault.bin');
  fs.writeFileSync(file,'FSVAULT1unreadable');
  const {ai}=await fixture(t,{},undefined,fakeRunner,dir);
  await assert.rejects(ai.manage('save',{provider:'codex',key}),/无法解密/);
  assert.equal(fs.readFileSync(file,'utf8'),'FSVAULT1unreadable');
});
test('Windows npm shim passes a quoted prompt as one argument without a shell',{skip:process.platform!=='win32'},async t=>{
  const dir=temp(t),entry=path.join(dir,'node_modules','@deepseek-ai','dsh','lib','bin.js');
  fs.mkdirSync(path.dirname(entry),{recursive:true});
  fs.writeFileSync(entry,'process.stdout.write(JSON.stringify(process.argv.slice(2)))');
  const message={role:'user',content:'双引号 " & | %PATH% 换行\n第二行'};
  const out=await require('../lib/cli').runCli('deepseek',path.join(dir,'dsh.cmd'),'',[message],new AbortController().signal,()=>{});
  const args=JSON.parse(out);
  assert.deepEqual(args.slice(0,2),['--profile','headless']);
  assert.equal(args.length,3);assert(args[2].endsWith(JSON.stringify([message])));
});
