import {$,soulCross,soulState} from './ui.js';
import {reduced} from './rig.js';

export function createBubble() {
  const talk=$('talk'),reply=$('reply'),quick=$('quickChat'),caption=$('caption');
  const zh=$('zh'),ja=$('ja'),pips=$('pips'),home=$('soulHome');
  home.innerHTML=soulCross();
  const star=$('soul');
  let pageTimer,typeTimer,leaveTimer,noticeTimer,content=null;
  function moveStar() {
    const inside=talk.classList.contains('show') && star.dataset.state!=='idle';
    $('glyph').hidden=inside;
    const parent=inside?caption:home;
    if (star.parentNode!==parent) parent.prepend(star);
  }
  function clear() {
    clearTimeout(pageTimer);clearInterval(typeTimer);clearTimeout(leaveTimer);clearTimeout(noticeTimer);
    content=null;
  }
  function show(writing=false) {
    clear();
    $('speaker').textContent=writing?'对她说…':'梵 · 醺儿';
    quick.hidden=!writing;
    reply.hidden=writing;
    talk.classList.remove('leaving','dim');
    talk.classList.toggle('writing',writing);
    talk.classList.add('show');
    moveStar();
  }
  function hide() {
    clear();
    talk.classList.remove('show','writing','dim');
    talk.classList.add('leaving');
    quick.hidden=true;
    leaveTimer=setTimeout(()=>talk.classList.remove('leaving'),135);
    moveStar();
  }
  function display(text,japanese,duration,typing=false) {
    show();
    content={text,japanese,duration,typing,at:performance.now()};
    paginate();
  }
  function paginate() {
    if (!content) return;
    clearInterval(typeTimer);clearTimeout(pageTimer);
    const {text,japanese,duration,typing,at}=content;
    const limit=innerHeight-parseFloat(getComputedStyle(talk).bottom)-17;
    const lineHeight=parseFloat(getComputedStyle(zh).lineHeight);
    const pages=[],rest=Array.from(text);
    ja.textContent=japanese;
    // Reserve at least one complete line of speech even at 318 × 300.
    zh.textContent='字';
    if (talk.offsetHeight>limit || ja.offsetHeight>lineHeight*1.7) ja.textContent='';
    const subtitle=ja.textContent;
    while (rest.length) {
      ja.textContent=pages.length?'':subtitle;
      let lo=1,hi=Math.min(80,rest.length);
      while (lo<hi) {
        const mid=(lo+hi+1)>>1;
        zh.textContent=rest.slice(0,mid).join('');
        if (talk.offsetHeight<=limit && zh.offsetHeight+ja.offsetHeight<=Math.ceil(lineHeight*4)) lo=mid;
        else hi=mid-1;
      }
      if (lo<rest.length) {
        const cut=rest.slice(0,lo).findLastIndex(c=>'。！？、…，；!? \n'.includes(c));
        if (cut>=lo*.55) lo=cut+1;
      }
      pages.push(rest.splice(0,lo));
    }
    const pageTime=duration/Math.max(1,pages.length);
    function draw(i) {
      clearInterval(typeTimer);
      const chars=pages[i] || [];
      ja.textContent=i?'':subtitle;
      zh.textContent=chars.join('');
      pips.textContent=pages.length>1?(i+1)+' / '+pages.length:'';
      if (!reduced() && i) reply.animate([{opacity:0},{opacity:1}],{duration:120});
      if (typing && !reduced() && chars.length>1) {
        const begin=performance.now(),ms=Math.min(900,chars.length*28,pageTime*.55);
        typeTimer=setInterval(()=>{
          const n=Math.ceil(chars.length*(performance.now()-begin)/ms);
          zh.textContent=chars.slice(0,n).join('');
          if (n>=chars.length) clearInterval(typeTimer);
        },Math.min(28,ms/chars.length));
        zh.textContent=chars[0];
      }
      if (i+1<pages.length) pageTimer=setTimeout(()=>draw(i+1),Math.max(1,at+(i+1)*pageTime-performance.now()));
    }
    draw(Math.max(0,Math.min(pages.length-1,Math.floor((performance.now()-at)/pageTime))));
  }
  function notice(text,ms=2600) {
    if (!quick.hidden) return;
    display(text,'',ms);
    noticeTimer=setTimeout(hide,ms);
  }
  function agent({state}) {
    soulState(star,state);moveStar();
    bodyClass('working',state==='working');
    bodyClass('waiting',state==='waiting');
  }
  function bodyClass(name,on) {document.body.classList.toggle(name,on);}
  return {display,hide,notice,agent,compose:()=>show(true),resize:paginate,
    subtitles:jaText=>{if (content && content.japanese!==jaText) {content.japanese=jaText;paginate();}},
    get writing(){return !quick.hidden;}};
}
