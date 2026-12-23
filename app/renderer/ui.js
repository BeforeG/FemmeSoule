export const $ = id=>document.getElementById(id);
export const asset = file=>'../assets/'+file;
export const cover = n=>asset('m3/cg/cg_'+String(n).padStart(2,'0')+'.jpg');
export const esc = text=>String(text??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const paths = {
  more:'M4 11v2h1v-2zM11.5 11v2h1v-2zM19 11v2h1v-2z',
  down:'m5 9 7 7 7-7',copy:'M8 8h12v13H8zM4 16V3h11',
  box:'M4 4h16v16H4z',lock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3',
  unlock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0M12 14v3',
  cocktail:'M3 4h18l-9 11zM7 9h10m-5 6v6m-5 0h10M16 8l4-7',
  'speech-cross':'M3 3h18v14H9l-5 4v-4H3zM12 6v8M9 9h6',
  record:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM5 12a7 7 0 0 1 7-7m7 7a7 7 0 0 1-7 7',
  'gear-cross':'M10 2h4l1 3 3-1 2 2-1 3 3 1v4l-3 1 1 3-2 2-3-1-1 3h-4l-1-3-3 1-2-2 1-3-3-1v-4l3-1-1-3 2-2 3 1zM12 8v8m-3-5h6',
  'mask-swap':'M3 7l9 2 9-2-2 10-7 5-7-5zM7 12l2 1 1-1m4 0 1 1 2-1M5 4h13l-3-3',
  'pin-lock':'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3M12 13v5m-2-3h4',
  'moon-z':'M20 15A10 10 0 0 1 9 3a9 9 0 1 0 11 12ZM14 3h6l-6 6h6',
  hourglass:'M5 2h14M5 22h14M7 3v4l5 5-5 5v4m10 0v-4l-5-5 5-5V3M10 7h4m-4 11h4',
  'edge-peek':'M3 3v18m4-9h14m-9-5-5 5 5 5',
  clipboard:'M8 4H5v18h14V4h-3M9 2h6v5H9zm0 10h6m-6 4h4',
  quill:'M3 21 18 6M5 19l2-9 8-7 6-1-1 7-4 4h-4l1 2-3 3z',
  'eye-cross':'M1 12Q12-3 23 12 12 27 1 12ZM12 8v8m-3-5h6',
  expand:'M5 19 19 5M8 5h11v11',
  menu:'M3 6h18M3 12h14M3 18h18',
  chat:'M21 11c0 4.6-4 8-9 8-1.2 0-2.3-.1-3.4-.5L3 21l1.3-5A7.6 7.6 0 0 1 3 11c0-4.5 4-8 9-8s9 3.5 9 8Zm-13 0h.1m3.9 0h.1m3.9 0h.1',
  mute:'M11 4 6 9H2v6h4l5 5zM16 10l5 5m0-5-5 5',
  volume:'M11 4 6 9H2v6h4l5 5zM15 8q4 4 0 8m3-11q7 7 0 14',
  hide:'M4 17h16', close:'M5 5l14 14M19 5 5 19', back:'m14 5-7 7 7 7M7 12h13', right:'m9 5 7 7-7 7',
  music:'M9 17V5l12-2v12M9 9l12-2M9 17c0 4-7 5-7 1.5C2 15 9 14 9 17Zm12-2c0 4-7 5-7 1.5 0-3.5 7-4.5 7-1.5Z',
  play:'M6.5 4.1v15.8L20 12z', pause:'M7 5v14m10-14v14',
  prev:'M5 5v14M19 5 8 12l11 7z', next:'M19 5v14M5 5l11 7-11 7z',
  clock:'M21 13a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 8v5l3 2M9 1h6M18 5l2-2',
  note:'M6 3h14v18H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm2 0v18m3-13h6m-6 4h4',
  heart:'M12 21S2 15 2 8.5A5.5 5.5 0 0 1 12 5a5.5 5.5 0 0 1 10 3.5C22 15 12 21 12 21Z',
  moon:'M21 14A9 9 0 0 1 10 3a9.2 9.2 0 1 0 11 11Z M17 2v6m-3-3h6',
  sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0ZM12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2',
  bell:'M5 15V9a7 7 0 0 1 14 0v6l2 3H3l2-3ZM10 21h4',
  quiet:'M3 3l18 18M6 7a9 9 0 0 0-1 4v4l-2 3h14M10 21h4M9 3a7 7 0 0 1 10 7v4',
  gear:'M9 3l1-1h4l1 3 2 1 3-.4 2 4-2 2v2l2 2-2 4-3-.5-2 1-1 2h-4l-1-2-2-1-3 .5-2-4 2-2v-2l-2-2 2-4 3 .4 2-1z M15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0Z',
  pin:'m14 3 7 7-3 1-4 5 1 3L5 9l3 1 5-4zM10 14l-7 7',
  check:'m4 12 5 5L20 6', plus:'M12 4v16M4 12h16', refresh:'M20 6v5h-5m5 0a8 8 0 1 0-2 7',
  card:'m4 5 10-2 4 16-10 2zM4 17 2 8m15-3 5 1-2 11M10 9v6m-2.5-3H13',
  star:'M12 2q1 9 10 10-9 1-10 10Q11 13 2 12 11 11 12 2Z',
  search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6',
  stop:'M5 5h14v14H5z', exit:'M12 2v10M6 5a9 9 0 1 0 12 0',
  wave:'M3 10v4m4-9v14m5-17v20m5-16v12m4-8v4',
  edit:'M3 21l5-1L21 7l-4-4L4 16zM14 6l4 4',bin:'M3 6h18M9 3h6M5 6l1 15h12l1-15m-9 4v7m4-7v7',
  send:'m3 4 18 8-18 8 3-8zM6 12h14',album:'M3 4h18v16H3zM3 17l6-6 5 5 3-3 4 4M16 8h.1',
  list:'M3 6h13m-13 6h9M3 18h7m8-8v8m0 0c0 3-6 4-6 1 0-2 6-4 6-1ZM18 10l4-1',
  one:'M17 3l3 3-3 3m3-3H6a3 3 0 0 0-3 3v3m4 9-3-3 3-3m-3 3h14a3 3 0 0 0 3-3v-3m-11-1 2-2v6',
  shuffle:'M3 6h2c6 0 8 12 14 12h2m-3-3 3 3-3 3M3 18h2c2 0 3-1 5-3m4-6c2-2 3-3 5-3h2m-3-3 3 3-3 3',
  heartHand:'M4 11a5 5 0 1 1 8-6 5 5 0 1 1 8 6l-8 8zM2 21h20',
};
export function icon(name,size=18,filled=false) {
  const solid=filled || ['play','next','prev'].includes(name);
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="${solid?'currentColor':'none'}" stroke="currentColor" stroke-width="${name==='pause'?3.8:1.6}" stroke-linecap="square" stroke-linejoin="miter" aria-hidden="true"><path d="${paths[name]||paths.star}"/></svg>`;
}
export function soulCross(id='soul') {
  return `<span id="${esc(id)}" class="soulcross" data-state="idle" aria-hidden="true"><i class="sc-star"></i>${[0,1,2].map(k=>`<b style="--k:${k}"><u></u></b>`).join('')}</span>`;
}
export function soulState(el,state) {
  el.dataset.state=state;
  el.classList.remove('tick');
  if (state==='streaming') {void el.offsetWidth;el.classList.add('tick');}
}
export const providerName=id=>({codex:'GPT',deepseek:'DeepSeek',gemini:'Gemini',local:'原声'})[id] || id;
export function duration(s) {
  const t=Math.max(0,Math.floor(Number(s)||0));
  return String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0');
}
export const remaining = f=>f ? Math.ceil((f.remaining || Math.max(0,f.ends-Date.now()))/1000) : 0;
