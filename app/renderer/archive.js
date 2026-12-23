import {$,esc,icon,asset,cover} from './ui.js';
import {api,one,all,toggle,segment,pad,playPose,toast} from './pages.js';
import {filterVoices,voiceWindow,categories,spoiler,rowHeight,poseForm} from './panel-model.mjs';

const scopes=[['session','本次启动'],['30m','30 分钟'],['forever','直到解锁']];
const covers=[1,4,10,13,18,21,22,23];
const stamps={stroke:['heartHand','长按摸头'],horn:['eye-cross','碰一碰角'],chat:['speech-cross','和她说话'],music:['music','播放音乐'],
  voice:['wave','重听原声'],pose:['mask-swap','点播表情'],note:['quill','写下便签'],match:['card','翻牌成功'],focus:['hourglass','完成专注'],bunny:['star','偶遇兔子']};
const qNames={CHIBI_IDLE:'待机',CHIBI_HAPPY:'开心',CHIBI_WALK:'散步',CHIBI_DRAG:'拎起',CHIBI_WORK:'工作',CHIBI_SLEEP:'打盹'};
const groups={cheers:'干杯',drink:'饮酒',win:'胜利',yes:'点头',bow:'鞠躬',shuffle:'洗牌',suggest:'提议',result:'揭晓',
  idle:'待机',blink:'眨眼',idle_b:'小憩',idle_c:'出神',cutin:'说明',puke:'醉意'};
function voices(c,root,favourites) {
  const filter=c.filters[favourites?'stars':'all']??={cat:'',query:'',revealed:false};
  const library=c.playable;
  root.innerHTML=`<div class="searchLine">${icon('search',16)}<input type="search" id="voiceSearch" placeholder="搜索中文 / 日文台词……" aria-label="搜索中日文台词" value="${esc(filter.query)}"></div>
    <div id="categories"></div><button id="reveal" hidden>含结局剧透，点开查看 ${icon('down',14)}</button>
    <div class="scroll" id="voices" tabindex="0" aria-label="原声列表"><div id="spacer"></div></div>`;
  const list=$('voices'),spacer=$('spacer'),strip=$('categories');
  let results=[],range='',frame=0,waveTimer=0;
  function categoriesBar() {
    const source=favourites?library.filter(v=>c.state.stars.includes(v.id)):library;
    strip.innerHTML=[['','全部'],...Object.entries(categories)].map(([cat,name])=>
      `<button class="chip" data-cat="${cat}" aria-pressed="${filter.cat===cat}">${name} ${cat?source.filter(v=>v.cat===cat).length:source.length}</button>`).join('');
  }
  strip.onwheel=e=>{if (Math.abs(e.deltaY)>Math.abs(e.deltaX)) {strip.scrollLeft+=e.deltaY;e.preventDefault();}};
  function paintWave() {
    const canvas=one('.playing canvas',spacer),progress=c.state.voiceProgress;
    if (!canvas || !progress) return;
    const voice=c.byId.get(progress.id),env=voice?.env;
    if (!env?.length) return;
    const ctx=canvas.getContext('2d'),t=Math.floor((Date.now()-progress.start)*.024);
    ctx.clearRect(0,0,canvas.width,10);
    for(let i=0;i<canvas.width/3;i++){
      const sample=t+i-36;
      ctx.fillStyle=i<=36?'#e07796':'#60414f';
      ctx.fillRect(i*3,10,2,-Math.max(1,env[sample]||0));
    }
  }
  function render(force=false) {
    const [start,end]=voiceWindow(list.scrollTop,list.clientHeight,results.length);
    const playing=c.state.voiceProgress?.id;
    const key=[start,end,playing].join('/');
    if (!force && range===key) return;
    range=key;
    clearInterval(waveTimer);
    const stars=new Set(c.state.stars);
    spacer.innerHTML=results.slice(start,end).map((v,i)=>{
      const starred=stars.has(v.id),active=playing===v.id;
      return `<div class="voiceRow ${active?'playing':''}" data-voice="${esc(v.id)}" style="top:${(start+i)*rowHeight}px">
        <button class="listen" title="${esc((v.zh||'')+'\n'+(v.ja||''))}">${icon(active?'wave':'play',14)}
          <span class="lines"><span class="ellipsis">${esc(v.zh||v.ja||v.id)}</span><small class="ellipsis">${esc(v.zh && v.ja?v.ja:categories[v.cat])}</small></span>
          <small>${v.dur.toFixed(1)}s</small></button>
        <button class="icon favourite" title="${starred?'取消收藏':'收藏'}" aria-label="${starred?'取消收藏':'收藏'}" aria-pressed="${starred}">${icon('heart',16,starred)}</button>
        ${active?'<canvas height="10" width="240"></canvas>':''}</div>`;
    }).join('') || `<div class="archiveEmpty">${icon(favourites?'heartHand':'search',32)}<p>${favourites && !stars.size?'还没有珍藏的话':$('reveal').hidden?'没有找到相符的台词':'结局台词已折叠'}</p></div>`;
    if (one('canvas',spacer)) {paintWave();waveTimer=setInterval(paintWave,1000/24);}
  }
  function refresh(reset=true) {
    const options={...filter,stars:favourites?new Set(c.state.stars):null};
    const matches=filterVoices(library,{...options,revealed:true});
    $('reveal').hidden=filter.revealed || !matches.some(spoiler);
    results=filter.revealed?matches:matches.filter(v=>!spoiler(v));
    spacer.style.height=results.length*rowHeight+'px';
    if (reset) list.scrollTop=0;
    render(true);
  }
  list.onscroll=()=>{
    if (!frame) frame=requestAnimationFrame(()=>{frame=0;render();});
  };
  list.onclick=e=>{
    const row=e.target.closest('.voiceRow');if (!row) return;
    if (e.target.closest('.favourite')) api.star(row.dataset.voice);
    else api.act('voice',row.dataset.voice);
  };
  $('voiceSearch').oninput=e=>{filter.query=e.target.value;refresh();};
  strip.onclick=e=>{
    const el=e.target.closest('[data-cat]');if (!el) return;
    filter.cat=el.dataset.cat;
    for(const chip of all('[data-cat]',strip)) chip.ariaPressed=String(el===chip);
    el.scrollIntoView({inline:'nearest',block:'nearest'});refresh();
  };
  $('reveal').onclick=()=>{filter.revealed=true;refresh();};
  categoriesBar();refresh();
  one('[aria-pressed=true]',strip)?.scrollIntoView({inline:'nearest',block:'nearest'});
  const observer=new ResizeObserver(()=>render());observer.observe(list);
  return {scroller:list,update(prev){
    if (prev.stars.join()!==c.state.stars.join()) {categoriesBar();refresh(false);}else render();
  },event(type){if(type==='voiceProgress') render();},dispose(){observer.disconnect();cancelAnimationFrame(frame);clearInterval(waveTimer);}};
}
function poses(c,root) {
  const names={...qNames};
  const groupNames=Object.keys(groups);
  const sorted=groupNames.flatMap(group=>{
    const ids=Object.keys(c.clips).filter(id=>c.clips[id].group===group);
    ids.forEach((id,i)=>names[id]=groups[group]+(ids.length>1?' '+pad(i+1):''));
    return ids;
  });
  for (const id of Object.keys(c.clips)) if (!names[id]) {names[id]=id;sorted.push(id);}
  const grid=ids=>`<div class="poseGrid">${ids.map(id=>`<div class="pose" data-id="${id}">
    <button data-pose="${id}" title="${id} · 长按锁定"><img loading="lazy" alt="" src="${asset('thumbs/'+id+'.webp')}"><span>${names[id]}</span></button>
    <button class="icon poseLock" data-lock="${id}" aria-label="锁定 ${names[id]}" title="点播并锁定">${icon('lock',14)}</button></div>`).join('')}</div>`;
  root.innerHTML=`<div id="poseLock" class="card"><div class="row">${icon('lock',16)}<b>锁定姿势</b><small id="lockName"></small>${toggle('lockedPose','锁定姿势',false)}</div>
    ${segment('lockScope',scopes,c.state.cfg.lockScope)}</div>
    <div class="scroll poseList"><h3>Q 版小人 <small>06</small></h3>${grid(Object.keys(qNames))}
    <h3>2D 立绘 <small>${sorted.length}</small></h3>${grid(sorted)}</div>`;
  let timer,held='',last='';
  function current() {
    const {cfg,stageClip}=c.state;
    if (stageClip && poseForm(stageClip)===cfg.form) return stageClip;
    return cfg.form==='chibi'?'CHIBI_IDLE':'STANDBY_A_TYPEA_01';
  }
  function update() {
    const {cfg}=c.state,id=cfg.lockedPose;
    $('lockName').textContent=names[id || current()] || '待机';
    $('poseLock').classList.toggle('locked',!!id);
    one('.switch',root).ariaChecked=String(!!id);
    for(const chip of all('[data-value]',root)) chip.ariaPressed=String(chip.dataset.value===cfg.lockScope);
    if (id!==last) {
      for (const el of all('.pose',root)) {
        const locked=el.dataset.id===id;
        el.classList.toggle('locked',locked);one('.poseLock',el).ariaPressed=String(locked);
      }
      last=id;
    }
  }
  const cancel=()=>clearTimeout(timer);
  root.onpointerdown=e=>{
    cancel();held='';
    const btn=e.target.closest('[data-pose]');
    if (!btn || e.button!==0) return;
    btn.setPointerCapture(e.pointerId);
    timer=setTimeout(()=>{held=btn.dataset.pose;playPose(c,held,true);toast('已锁定 '+names[held]);},480);
  };
  root.onpointerup=root.onpointercancel=cancel;
  root.onpointermove=e=>{if(e.buttons && Math.hypot(e.movementX,e.movementY)>6) cancel();};
  root.onclick=e=>{
    const btn=e.target.closest('button');if(!btn) return;
    const {pose,lock,value}=btn.dataset;
    if (pose && held===pose) {held='';return;}
    if (pose) playPose(c,pose);
    else if (lock) playPose(c,lock,true);
    else if (value) api.config({lockScope:value});
    else if (btn.matches('.switch')) {
      if (c.state.cfg.lockedPose) api.config({lockedPose:''});else playPose(c,current(),true);
    }
  };
  update();
  return {scroller:one('.poseList'),update,event(type){if (type==='stageClip') update();},dispose:cancel};
}
function album(c,root) {
  root.innerHTML=`<div class="scroll album"><h3>吧台封面</h3><div class="covers">${covers.map(n=>`<button data-cover="${n}" aria-label="选择封面 ${n}"><img alt="" src="${cover(n)}"><b>当前</b></button>`).join('')}</div>
    <h3>相遇印章 <small id="stampCount"></small></h3><div class="stamps">${Object.entries(stamps).map(([key,[g,t]])=>`<div data-stamp="${key}" title="${t}"><i>${icon(g,23)}</i>${t}</div>`).join('')}</div></div>`;
  root.onclick=e=>{const el=e.target.closest('[data-cover]');if(el) api.config({cover:+el.dataset.cover});};
  function update() {
    for(const el of all('[data-cover]',root)) el.ariaPressed=String(+el.dataset.cover===c.state.cfg.cover);
    for(const el of all('[data-stamp]',root)) el.classList.toggle('earned',c.state.stamps.includes(el.dataset.stamp));
    $('stampCount').textContent=c.state.stamps.length+' / 10';
  }
  update();return {scroller:one('.album'),update};
}
export function mountArchive(c,view) {
  c.playable??=filterVoices(c.allVoices,{revealed:true});
  c.byId??=new Map(c.playable.map(v=>[v.id,v]));c.filters??={};
  let tab='',part;
  view.innerHTML=`<div id="archiveTabs" class="segment"></div><section id="collection"></section>`;
  const scroller=one('#collection');
  function navigation() {
    const labels={all:'原声 '+c.playable.length,poses:'动作',stars:'收藏 ♥'+c.state.stars.length,art:'画册·印章'};
    $('archiveTabs').innerHTML=Object.entries(labels).map(([id,name])=>`<button class="chip" data-archive="${id}" aria-pressed="${id===tab}">${name}</button>`).join('');
  }
  function disposePart() {
    if (!part) return;
    c.positions.set('archive-'+tab,part.scroller.scrollTop);
    part.dispose?.();
  }
  function open(id) {
    if (id==='voices') id='all';
    if (id===tab || !['all','stars','poses','art'].includes(id)) return;
    if (part) {c.positions.set('archive-'+tab,part.scroller.scrollTop);part.dispose?.();}
    tab=id;navigation();
    const root=document.createElement('div');root.className='collectionPage';scroller.replaceChildren(root);
    part=id==='poses'?poses(c,root):id==='art'?album(c,root):voices(c,root,id==='stars');
    part.scroller.scrollTop=c.positions.get('archive-'+id)||0;
    if (c.state.cfg.archiveTab!==tab) api.config({archiveTab:tab});
  }
  $('archiveTabs').onclick=e=>open(e.target.dataset.archive);
  open(c.state.cfg.archiveTab);
  return {get scroller(){return part.scroller;},open,update(prev){
    if (prev.stars.length!==c.state.stars.length) navigation();
    part.update?.(prev);
  },event(type){part.event?.(type);},dispose:disposePart};
}
