'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {settings,normalise,providerIds}=require('../lib/store');
const {createProviders}=require('../lib/providers');
const {allVoices}=require('../lib/lines');
const panel=import('../renderer/panel-model.mjs');

test('all legacy links and tab state survive the archive preference migration',async()=>{
  const {route,tabs}=await panel;
  const links={home:'bar',focus:'bar#focus',notes:'bar#notes',music:'bar#music',game:'bar#game',chat:'chat',
    library:'archive',settings:'settings#models',ai:'settings#models','settings#sound':'settings#sound',bad:'bar'};
  for(const [link,to] of Object.entries(links)) {
    const [tab,anchor='']=to.split('#');assert.deepEqual(route(link),{tab,anchor});
  }
  for (const tab of tabs) assert.equal(route('resume',tab).tab,tab);
  const cfg=normalise({cfg:{lastTab:'stars'}},Date.now()).cfg;
  assert.equal(cfg.archiveTab,'stars');assert.equal(cfg.lastTab,'bar');
  const saved=settings({lastTab:'chat',openCards:['models','shape','shape']},cfg);
  assert.equal(saved.archiveTab,'stars');assert.deepEqual(saved.openCards,['models','shape']);
  assert.equal(normalise({cfg:saved},Date.now()).cfg.lastTab,'chat');
});

test('voice filter, spoiler protection, exact 52px virtual range and catalogue assets',async()=>{
  const {filterVoices,voiceWindow,categories,rowHeight,spoiler,poseForm}=await panel;
  const library=filterVoices(allVoices,{revealed:true}),normal=filterVoices(allVoices,{});
  assert.equal(library.length,699);assert.equal(normal.length,683);assert(!normal.some(spoiler));
  assert.equal(Object.keys(categories).length,8);
  for (const cat of Object.keys(categories)) {
    const rows=filterVoices(library,{cat,revealed:true});
    assert(rows.length>0);assert(rows.every(v=>v.cat===cat));
  }
  const row=normal.find(v=>v.zh && v.ja);
  for(const query of [row.zh,row.ja]) assert(filterVoices(library,{query}).includes(row));
  assert.deepEqual(filterVoices(library,{stars:new Set([row.id])}),[row]);
  assert.equal(rowHeight,52);
  assert.deepEqual(voiceWindow(0,468,699),[0,15]);assert.deepEqual(voiceWindow(5200,468,699),[94,115]);
  assert.deepEqual(voiceWindow(690*52,468,699),[684,699]);
  const clips=require('../assets/clips.json').clips,chibi=require('../lib/chibi').readChibi(path.resolve(__dirname,'../assets'));
  assert.equal(Object.keys(clips).length,54);assert.equal(Object.keys(chibi).length,6);
  for (const [id,clip] of Object.entries({...clips,...chibi})) {
    assert.equal(poseForm(id),clips[id]?'2d':'chibi');
    for(const file of ['thumbs/'+id+'.webp',clip.file]) assert(fs.existsSync(path.resolve(__dirname,'../assets',file)),file);
  }
});

test('note order keeps due reminders ahead, done items last, and leaves the store unchanged',async()=>{
  const {noteOrder}=await panel;
  const notes=['','18:00','09:00','05:00'].map((time,i)=>({time,due:'2026-12-23',done:i===3}));
  assert.deepEqual(noteOrder(notes).map(n=>n.time),['09:00','18:00','','05:00']);
  assert.equal(notes[0].time,'');
});

test('only HTTPS and loopback HTTP gateways are accepted, including IPv6 loopback',()=>{
  const normalized=baseUrl=>settings({providers:{codex:{baseUrl}}}).providers.codex.baseUrl;
  for(const url of ['http://127.0.0.1:4141/v1','http://localhost/v1','http://[::1]:9000','https://example.org/v1'])
    assert.equal(normalized(url+'/'),url);
  for (const url of ['http://example.org','http://127.0.0.1.example.org','http://localhost.evil','http://192.168.1.9',
    'https://user:pass@example.org','http://localhost:1234/?key=abc','https://example.org/#hash','file:///tmp','not a URL'])
    assert.equal(normalized(url),'');
});

const fakeStorage={isEncryptionAvailable:()=>true,encryptString:s=>Buffer.from(s),decryptString:b=>b.toString()};
function temp(t) {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'fs-pass2-'));
  t.after(()=>{if (path.dirname(dir)===path.resolve(os.tmpdir()) && /^fs-pass2-\w+$/i.test(path.basename(dir))) fs.rmSync(dir,{recursive:true,force:true});});
  return dir;
}
for(const id of providerIds) test(id+' routes subscriptions through an optional gateway first, CLI only when blank',async t=>{
  const dir=temp(t),baseUrl='http://localhost:4141/v1';
  let cfg=settings({activeProvider:id,providers:{[id]:{mode:'cli',model:'demo-model',baseUrl,window5hLimit:3}}});
  const calls=[],cli=[];
  const net={fetch:async(url,o)=>{
    calls.push({url,model:JSON.parse(o.body).model,auth:o.headers.Authorization});
    return new Response(JSON.stringify({choices:[{message:{content:'欢迎光临'}}]}),{headers:{'Content-Type':'application/json'}});
  }};
  const runner={findCli:()=>'',runCli:async name=>{cli.push(name);return '回来了';}};
  const ai=await createProviders(dir,()=>cfg,{safeStorage:fakeStorage,runner,net});t.after(()=>ai.dispose());
  assert.equal(ai.quota(id).pct,100);assert.equal(ai.quota(id).cliFound,false);
  assert.equal((await ai.chat('嗨')).text,'欢迎光临');
  assert.deepEqual(calls[0],{url:baseUrl+'/chat/completions',model:'demo-model',auth:undefined});
  assert.equal(ai.quota(id).cups,4);
  runner.findCli=()=>id+'.exe';await ai.manage('detect',id);
  await ai.manage('save',{provider:id,key:'fixture-optional-123456'});
  await ai.testConnection(id);
  assert.equal(calls[1].auth,'Bearer fixture-optional-123456');assert.equal(ai.quota(id).level,'low');
  assert.equal(ai.status().providers[id].windowCount,2);assert.equal(ai.status().providers[id].count,0);
  const before=cfg;cfg=settings({providers:{[id]:{baseUrl:''}}},cfg);ai.configure(before);
  await ai.chat('测试');assert.deepEqual(cli,[id]);assert.equal(calls.length,2);
  assert.equal(ai.quota(id).level,'crit');assert.equal(ai.quota(id).pct,0);
  assert.match(ai.quota(id).resetText,/重置/);
});
