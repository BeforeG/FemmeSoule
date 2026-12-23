'use strict';
// Ids are resolved against the user's catalogue once at boot. Never play a
// random unrelated recording over a written line or an AI answer.
const groups = require('./voices.json');
const allVoices = require('../assets/voices.json');
const actions = {
  finish:['CHEERS_A_TYPEA','CHEERS_A_TYPEC_01','CHEERS_A_TYPEC_02'],
  water:['DRINK_A_TYPEA_01','DRINK_B_TYPEA_01'], win:['WIN_A_TYPEB'],
  done:['YES_A_TYPEA','YES_A_TYPEB','YES_A_TYPEC'],
  suggest:['SUGGEST_A_TYPEA','SUGGEST_A_TYPEB','SUGGEST_A_TYPEC']
};
const expressions = {
  greet:[1,2,8], head:[5,6,9], horn:[3,12,13], face:[2,8,10], ear:[7,10,14],
  laugh:[9,12,15], tease:[3,7,13], encourage:[1,2,5], rest:[4,5,6],
  curious:[1,3,10], music:[2,8,9], lore:[1,4,8], idea:[1,2,8], win:[8,9,12],
  repeat:[3,10,13], focus:[1,2], wake:[1,7], bunny:[2,9], chat:[1,2,5,8,9,10],
  night:[4,5,6], work:[1,2,4]
};
const written = {
  head:['嗯哼，今天的发型就拜托你了。','再往左一点……那里是角啦！','蓬松度，满分。谁打的？当然是我。'],
  horn:['叮。恭喜，按到了恶魔的门铃。','左边是角，右边也是。可没有开关哦。','这可是货真价实的角。要看保养清单吗？'],
  ear:['呼——刚才有一阵风从耳朵边跑过去了。','耳朵可是很灵的。连你偷偷敲键盘都……骗你的。'],
  face:['唔。脸颊可不是按钮。','你在数睫毛吗？那我要眨眼了哦。'],
  repeat:['第三下了。再戳就轮到我出题了哦？','嘘——让恶魔也喘口气。'],
  drag:['哎呀，群魔殿今天搬到这一角了。','就这儿？嗯，视野不错。','新地址，记在角上了。'],
  stroke:['哼哼，手法合格。给你盖一枚星星。','好啦好啦，刘海该翘上去了。'],
  wake:['嗯……天亮了？噢，原来是你呀。','我刚才可是在梦里值班哦。'],
  night:['这么晚啦。今天没做完的事，交给明天吧。','轻一点，连那只兔子都睡着啦。'],
  work:['把最难的那一行留给最后？也行，听你的。','看店的事交给我，你忙你的。'],
  bunny:['嘘——看到那对耳朵了？','被你逮到啦，兔子店长！'],
  finish:['漂亮。下一件事，休息一会儿！'],
  chat:['你听，柜台底下有动静。猜猜是谁？','我可是很擅长把小事讲成大冒险的。','今天想听恶魔说话，还是听歌？']
};
function choose(list, recent = [], rng = Math.random) {
  if (!list?.length) return null;
  const fresh = list.filter(x => !recent.includes(x));
  const pool = fresh.length ? fresh : [...list].sort((a,b) => recent.indexOf(a)-recent.indexOf(b)).slice(0,1);
  return pool[Math.floor(rng()*pool.length)];
}
function library(voices=allVoices) {
  const all = new Map(voices.filter(v => v.dur > 0 && v.file).map(v => [v.id,v]));
  const index = new Map(), bank = {};
  for (const [name, ids] of Object.entries(groups)) {
    bank[name] = ids.filter(id => all.has(id));
    for (const id of bank[name]) if (!index.has(id)) index.set(id,{...all.get(id),group:name});
  }
  const recent = [], poses = [];
  function reply(kind, options={}) {
    const pick = options.voice ? index.get(options.voice) || all.get(options.voice) : null;
    const theme = pick?.group || kind;
    const pool = options.pool || bank[theme] || [];
    let voice = pick;
    if (!voice && !options.text && pool.length && (!written[theme] || Math.random() < .64)) {
      voice = index.get(choose(pool,recent));
    }
    const text = voice?.zh || voice?.ja || voice?.en || options.text || choose(written[theme] || written.chat, recent);
    const pose = options.pose || choose(expressions[theme] || expressions.chat,poses);
    recent.push(voice?.id || text);
    if (recent.length > 18) recent.shift();
    poses.push(pose);
    if (poses.length > 3) poses.shift();
    return {kind:theme,text,voice:voice?.id,pose,action:options.action || choose(actions[kind]) || undefined};
  }
  return { voices:[...index.values()], allVoices:voices, playable:id=>all.has(id), reply, bank };
}
const rules = [
  [/早安|早上好|你好|嗨|hello|回来|在吗|晚上好|^hi\b/i,'greet'],
  [/好累|疲惫|难过|伤心|焦虑|郁闷|好烦|紧张|担心|压力|不开心|失望|安慰|搞砸|失败|害怕|夸我|加油/,'encourage'],
  [/晚安|休息|睡觉|打盹|好困/,'rest'],
  [/放歌|音乐|唱歌|节奏|跳舞/,'music'],
  [/角|犄角/,'horn'], [/兔子|耳朵/,'bunny'], [/摸摸|摸头|可爱|真棒|聪明|漂亮/,'head'],
  [/你是谁|梵|女神|人类|恶魔|地狱|故事|以前|群魔殿|秘密|祈祷/,'lore'],
  [/开心|太好了|做完|赢了|成功|完成|哈哈|快乐|好耶/,'win'],
  [/想法|建议|怎么办|选什么|主意|计划|决定/,'idea'],
  [/笑一个|笑话|笑声|好玩/,'laugh'], [/谢谢|多谢|辛苦|帮忙/,'focus'],
  [/什么|怎么|[?？]|为什么|好奇/,'curious']
];
function localChat(text, catalogue) {
  if (/自残|自杀|想死|不想活|伤害自己|结束生命|轻生/.test(text)) {
    return catalogue.reply('encourage',{pose:1,text:'现在先到有人陪你的地方，找一位信得过的大人说说发生了什么。如果有眼前的危险，请马上联系当地急救服务。'});
  }
  if (/几点|现在时间/.test(text)) return catalogue.reply('idea',{text:'让我看看……现在是 '+new Date().toLocaleTimeString('zh-CN',{hour:'2-digit',minute:'2-digit'})+'。'});
  if (/兔子|柜台底下/.test(text)) return catalogue.reply('bunny',{text:'两只耳朵，一条小尾巴。它躲进翻翻乐的牌堆里了。'});
  const kind = rules.find(([pattern])=>pattern.test(text))?.[1] || 'chat';
  return catalogue.reply(kind);
}
module.exports = { library, localChat, choose, groups, allVoices, actions };
