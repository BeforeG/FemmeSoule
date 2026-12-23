export const tabs=['bar','chat','archive','settings'];
export const providers=['codex','deepseek','gemini','local'];
export const names={codex:'GPT·Codex',deepseek:'DeepSeek',gemini:'Gemini',local:'本地原声'};
const routes={home:'bar',focus:'bar#focus',notes:'bar#notes',music:'bar#music',game:'bar#game',
  library:'archive',ai:'settings#models',settings:'settings#models'};
export function route(page,lastTab) {
  const target=page==='resume'?lastTab:Object.hasOwn(routes,page)?routes[page]:page;
  const [tab,anchor='']=String(target).split('#');
  return {tab:tabs.includes(tab)?tab:'bar',anchor};
}
export const categories={BAR_TALK:'吧台闲谈',BATTLE:'对决',EVE:'事件',BAR:'酒馆',PAST:'往事',SYS:'系统',END:'结局',EPILOGUE:'尾声'};
export const spoiler=v=>v.cat==='END'||v.cat==='EPILOGUE';
export function filterVoices(voices,{query='',cat='',revealed=false,stars=null}) {
  const term=query.trim().toLowerCase();
  return voices.filter(v=>v.file && v.dur>0 && (!stars || stars.has(v.id)) &&
    (!cat || cat===v.cat) && (revealed || !spoiler(v)) &&
    (!term || [v.zh,v.ja,v.id].some(s=>s?.toLowerCase().includes(term))));
}
export const rowHeight=52;
export function voiceWindow(top,height,count) {
  return [Math.max(0,Math.floor(top/rowHeight)-6),Math.min(count,Math.ceil((top+height)/rowHeight)+6)];
}
export function noteOrder(notes) {
  const key=n=>n.time?(n.due||'')+n.time:'~';
  return [...notes].sort((a,b)=>Number(a.done)-Number(b.done) || (key(a)<key(b)?-1:key(a)>key(b)?1:0));
}
export function poseForm(id) {return id.startsWith('CHIBI_')?'chibi':'2d';}
