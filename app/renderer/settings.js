import {$,icon,esc,soulCross,soulState} from './ui.js';
import {api,all,one,segment,toggle,slider,paintRange,quota,toast,confirmAction,sheet} from './pages.js';
import {names,providers} from './panel-model.mjs';

const online=providers.slice(0,3);
const cards={models:['大模型','大模型与订阅接入'],shape:['形态','角色形态、物理与防丢热键'],
  sound:['声音','声音、情境感知与提醒'],about:['关于','关于与数据']};
const keyLabels={recall:'召回 / 隐藏',passthrough:'鼠标穿透',quickChat:'快聊',mute:'静音'};
const readable=s=>s.replace(/CommandOrControl|CmdOrCtrl/i,'Ctrl');
const option=(label,control)=>`<div class="option"><span>${label}</span>${control}</div>`;
const switchRow=(key,label)=>option(label,toggle(key,label,false));
const select=(key,label,choices)=>option(label,`<select data-setting="${key}" aria-label="${label}">${choices.map(([v,t])=>`<option value="${esc(v)}">${esc(t)}</option>`).join('')}</select>`);
const range=(key,label,min,max,step)=>option(label,`<div class="row">${slider(key,label,min,min,max,step)}<output></output></div>`);
const remind=(key,label,choices)=>select(key,label,choices.map(n=>[n,n? n+' 分钟':'关闭']));
const modeOptions=[['api','API'],['cli','订阅 CLI']];
function providerRow(id) {
  return `<section class="provider" data-model="${id}">
    <div class="row summary"><button data-expand="${id}" aria-expanded="false">${icon('right',12)}${id==='codex'?'GPT · Codex':names[id]}</button>
    ${segment('mode',modeOptions,'api')}<span class="connection"></span></div>
    <div class="row quotaLine"></div><small class="warning" hidden></small>
    <div class="providerForm" hidden></div></section>`;
}
function providerForm(c,id) {
  const p=c.state.cfg.providers[id],cli=p.mode==='cli';
  const field=(key,label,placeholder='',numeric=false)=>`<label class="providerField"><span>${label}</span>
    <input aria-label="${names[id]} ${label}" data-field="${key}" type="${numeric?'number':'text'}" ${numeric?'min="1" max="100000"':'maxlength="512"'} placeholder="${placeholder}" value="${esc(p[key])}"></label>`;
  const action=(id,text)=>`<button class="chip" data-ai="${id}">${text}</button>`;
  return `${cli?`<div class="row cliTools"><input data-field="cliPath" aria-label="手动 CLI 路径" maxlength="512" value="${esc(p.cliPath)}">${action('detect','重新检测')}${action('login','终端登录')}</div>`:''}
    ${field('baseUrl','网关',cli?'留空使用 CLI，或填本机网关地址':'可选 · 默认使用官方地址')}
    <div class="row keyRow"><input aria-label="${names[id]} 密钥" type="password" autocomplete="off" maxlength="512">${action('save','保存')}${action('remove','移除')}</div>
    ${field('model','模型','默认模型')}
    <div class="row limits">${cli?field('window5hLimit','5 小时上限','',true):field('dailyLimit','每日上限','',true)}
      ${!cli && id==='deepseek'?action('balance','刷新余额'):''}${action('test','测试连接')}</div>
    ${cli?'<small>网关兼容 OpenAI 接口，额度按本机请求估算。</small>':''}`;
}
function content(c) {
  const choices=providers.map(id=>[id,names[id]]);
  return {
    models:online.map(providerRow).join('')+`<div class="row localInfo">${icon('wave',17)}本地原声<small>离线可用 · 不限次数</small></div>
      ${select('activeProvider','默认对话模型',choices)}${select('fallbackProvider','失败时回退',choices)}
      ${switchRow('remember','保存对话记忆')}
      <button class="row manage" id="manage">管理记忆 <small id="memorySize"></small> ${icon('right',14)}</button>`,
    shape:option('形态',segment('form',[['2d','2D 立绘'],['chibi','Q 版小人']]))+
      `<div id="sizeControl"></div>`+
      select('dock','停靠位置',[['free','自由摆放'],['left','左下角'],['center','底部居中'],['right','右下角'],['follow','跟随窗口'],['windowTop','窗口上沿']])+
      select('display','显示器',[['','当前显示器'],...c.state.screens.map(s=>[s.id,s.label])])+
      switchRow('edgePeek','贴边探头')+switchRow('patrol','Q 版空闲巡逻')+
      option('物理手感',segment('physics',[['off','关'],['soft','轻柔'],['normal','标准'],['lively','活泼']]))+
      [['reduced','减少动态'],['alwaysOnTop','置顶'],['hideOnFullscreen','全屏时收起'],['simple','极简底座'],['sfx','微音效'],['passthrough','鼠标穿透']].map(args=>switchRow(...args)).join('')+
      `<h4>全局热键</h4><small>点击后按下新组合键，也可直接输入。按回车保存。</small>
      ${Object.entries(keyLabels).map(([key,label])=>option(label,`<input data-hotkey="${key}" aria-label="${label}快捷键" maxlength="48">`)).join('')}
      <small class="warning" id="keyConflict"></small><button class="btn-secondary" id="recover">找回桌宠</button>`,
    sound:switchRow('muted','总静音')+switchRow('quiet','勿扰模式')+range('volume','原声音量',0,1,.01)+range('musicVolume','音乐音量',0,1,.01)+
      switchRow('showJa','日文字幕')+option('主动搭话',segment('chatter',[[0,'关'],[1,'偶尔'],[2,'经常'],[3,'活泼']]))+
      switchRow('sense','会议 / 游戏时安静')+`<small>仅判断前台应用类别。</small>`+switchRow('agentLink','本地智能体联动')+
      remind('water','喝水提醒',[0,30,45,60,90,120])+remind('stretch','起身提醒',[0,30,45,50,60,90,120])+
      option('生日',`<input type="text" maxlength="5" aria-label="生日" data-setting="birthday" placeholder="MM-DD">`),
    about:`<div class="row brand">${icon('cocktail',22)} Femme Soule v${esc(c.state.version)}</div>
      <div class="row"><button class="btn-secondary" id="openDataDir">打开数据目录</button><button class="chip" id="quit">${icon('exit',15)}退出</button></div>`
  };
}
async function memory(c) {
  const body=sheet('memory','对话记忆','<small>正在读取本机记忆……</small>');
  async function show() {
    const {result,error}=await api.ai('list');
    if (!body.isConnected) return;
    if (error) {body.textContent=error;return;}
    body.innerHTML=`<p class="muted">已保存 ${result.length} 条偏好 · 近期对话 ${c.state.ai.history} 轮</p>
      <div class="scroll" id="memories">${result.map(item=>`<div class="row"><span>${esc(item.value)}</span>
      <button class="chip" data-memory="forget" data-id="${esc(item.id)}">忘记</button></div>`).join('')||'<p class="muted">还没有保存的偏好。</p>'}</div>
      <div class="row">${c.state.ai.canImport?'<button data-memory="import" class="chip">导入旧记忆</button>':''}
      <button class="chip" data-memory="history">清空近期对话</button><button class="chip" data-memory="erase">清除全部记忆</button></div>`;
  }
  body.onclick=async e=>{
    const el=e.target.closest('[data-memory]');if (!el) return;
    if (el.dataset.memory!=='import' && !await confirmAction(el.textContent+'？','此操作无法撤销。')) return;
    const r=await api.ai(el.dataset.memory,el.dataset.id);
    if (r.error) return toast(r.error);
    if (['history','erase'].includes(el.dataset.memory)) {c.chat.log.length=0;c.positions.delete('chat');}
    show();
  };
  show();
}
function rangeText(el) {
  paintRange(el);
  el.nextElementSibling.value=el.max==='1'?Math.round(el.value*100)+'%':el.value+' px';
}
export function mountSettings(c,view) {
  const components=content(c);
  view.innerHTML=`<div id="index" class="segment">${Object.entries(cards).map(([id,[name]])=>`<button class="chip" data-jump="${id}">${name}</button>`).join('')}</div>
    <div class="scroll options">${Object.entries(cards).map(([id,[,title]])=>`<section class="card ${id==='models'?'riveted':''}" id="${id}">
      <h3><button data-card="${id}" aria-controls="fields-${id}">${title}${icon('right',14)}</button></h3>
      <div class="fold" id="fields-${id}"><div class="fields">${components[id]}</div></div></section>`).join('')}</div>`;
  const scroller=one('.options'),expanded=c.expandedModels??=new Set();
  const pending=new Set();
  function providerUpdate(el) {
    const id=el.dataset.model,p=c.state.cfg.providers[id],{quota:q,hasKey}=c.state.providers[id];
    const busy=pending.has(id),cli=p.mode==='cli';
    const status=busy?'检测中':q.lastError?'有异常':q.connected?'已接入':'未设置';
    const line=one('.connection',el);
    line.dataset.status=busy?'busy':q.lastError?'error':q.connected?'ready':'off';
    line.innerHTML=(busy?soulCross('busy-'+id):'<i></i>')+status;
    if (busy) soulState(one('.soulcross',el),'working');
    for(const chip of all('[data-value]',el)) chip.ariaPressed=String(chip.dataset.value===p.mode);
    const hint=q.pct==null?q.text:cli?'近 5 小时 '+c.state.providers[id].windowCount+'/'+p.window5hLimit:
      q.estimated && !/^[$¥]/.test(q.text)?'今日 '+q.text:q.text;
    one('.quotaLine',el).innerHTML=quota(c.state,id,'short')+`<small>${esc([hint,q.resetText].filter(Boolean).join(' · '))}</small>`;
    const warning=one('.warning',el);
    warning.textContent=q.lastError;warning.hidden=!q.lastError;
    const open=expanded.has(id),form=one('.providerForm',el);
    one('[data-expand]',el).ariaExpanded=String(open);
    form.hidden=!open;
    if (!open) {form.replaceChildren();delete form.dataset.mode;return;}
    if (form.dataset.mode!==p.mode) {
      form.innerHTML=providerForm(c,id);form.dataset.mode=p.mode;
      form.getAnimations().forEach(a=>{a.cancel();a.play();});
    }
    const key=one('[type=password]',form);
    key.placeholder=hasKey?'已保存密钥 · 输入可替换':cli?'网关密钥（可选）':'API 密钥';
    for (const input of all('[data-field]',form)) if (document.activeElement!==input) input.value=p[input.dataset.field];
    if (cli) {
      const path=one('[data-field=cliPath]',form);
      path.title=q.cliPath?'检测到 '+q.cliPath+'，可输入路径覆盖':'未检测到 CLI，可输入完整路径';
      path.placeholder=q.cliPath?'自动 · '+q.cliPath.split(/[\\/]/).at(-1):'手动 CLI 路径';
      key.disabled=!p.baseUrl;
    }
    for(const btn of all('[data-ai]',form)) btn.disabled=busy || (btn.dataset.ai==='remove' && !hasKey);
  }
  function update(prev) {
    const {cfg,hotkeyErrors,ai}=c.state;
    for(const el of all('[data-card]',view)) {
      const open=cfg.openCards.includes(el.dataset.card);
      el.ariaExpanded=String(open);const fold=$(el.getAttribute('aria-controls'));
      fold.classList.toggle('unfold',open);fold.inert=!open;
    }
    if (prev?.cfg.form!==cfg.form) $('sizeControl').innerHTML=cfg.form==='chibi'?range('chibiSize','Q 版大小',120,260,1):range('size','立绘大小',160,520,1);
    for (const el of all('[data-setting]',view)) if(el!==document.activeElement || el.tagName==='SELECT') el.value=cfg[el.dataset.setting];
    for (const el of all('[data-slider]',view)) {
      if (!el.matches(':active')) el.value=cfg[el.dataset.slider];rangeText(el);
    }
    for(const el of all('[data-switch]',view)) el.ariaChecked=String(cfg[el.dataset.switch]);
    for(const el of all('[data-segment]:not([data-segment=mode]) button',view))
      el.ariaPressed=String(el.dataset.value===String(cfg[el.parentElement.dataset.segment]));
    for(const el of all('[data-hotkey]',view)) {
      if (document.activeElement!==el) el.value=readable(cfg.hotkeys[el.dataset.hotkey]);
      el.classList.toggle('conflict',hotkeyErrors.includes(el.dataset.hotkey));
    }
    $('keyConflict').textContent=hotkeyErrors.length?'快捷键冲突或无法注册，请更换组合键。'+hotkeyErrors.map(k=>keyLabels[k]).join('、'):'';
    $('memorySize').textContent=ai.memory+' 条';
    for(const el of all('.provider',view)) providerUpdate(el);
  }
  async function action(btn,el) {
    const id=el.dataset.model,key=one('input[type=password]',el),op=btn.dataset.ai;
    if (op==='remove' && !await confirmAction('移除 '+names[id]+' 密钥？','再次使用 API 时需要重新保存密钥。','移除')) return;
    if (op==='save' && key.disabled) return toast('请先填写订阅网关地址');
    if (op==='save' && !key.value.trim()) return toast('请先填写密钥');
    pending.add(id);providerUpdate(el);
    try {
      const {result,error}=await api.ai(op,op==='save'?{provider:id,key:key.value}:id);
      if (error) return toast(error);
      if (op==='save' || op==='remove') key.value='';
      const q=result?.providers?.[id]?.quota || result;
      const message={save:'密钥已加密保存',remove:'已移除密钥',test:'连接成功',detect:q?.cliFound?'已找到 CLI':'未检测到 CLI',
        login:'已打开登录终端',balance:q && /^[$¥]/.test(q.text)?'已刷新余额':'暂无官方余额，请检查密钥和网关'};
      toast(q?.lastError || message[op]);
    } finally {pending.delete(id);if (el.isConnected) providerUpdate(el);}
  }
  async function setField(el) {
    const id=el.closest('[data-model]').dataset.model,k=el.dataset.field;
    const value=el.type==='number'?+el.value:el.value.trim();
    const next=await api.config({providers:{[id]:{[k]:value}}});
    const actual=next.providers[id][k];
    if (k==='baseUrl' && value) {
      let canonical;
      try {canonical=new URL(value).href.replace(/\/+$/,'');} catch {}
      if (canonical!==actual) toast('请使用 HTTPS 或本机回环 HTTP 地址，去掉参数和凭据');
    } else if (actual!==value) toast('请检查输入的格式或范围');
    el.value=actual;
  }
  function saveHotkey(el) {
    const key=el.dataset.hotkey,value=el.value.trim();
    if (readable(c.state.cfg.hotkeys[key])===value) return;
    api.config({hotkeys:{[key]:value}}).then(next=>{
      el.value=readable(next.hotkeys[key]);
      if (value!==el.value) toast('请使用修饰键加字母、数字、空格或功能键');
    });
  }
  scroller.onkeydown=e=>{
    const el=e.target;
    if (el.dataset.hotkey) {
      if (e.key==='Escape') {e.preventDefault();el.value=readable(c.state.cfg.hotkeys[el.dataset.hotkey]);el.blur();return;}
      if ((e.ctrlKey || e.altKey || e.metaKey || e.shiftKey) && /^(?:[a-z0-9]| |F\d{1,2})$/i.test(e.key)) {
        e.preventDefault();e.stopPropagation();
        el.value=[e.ctrlKey?'Ctrl':'',e.altKey?'Alt':'',e.shiftKey?'Shift':'',e.metaKey?'Super':'',e.key===' '?'Space':e.key.toUpperCase()].filter(Boolean).join('+');
        return;
      }
    }
    if (e.key==='Enter' && el.tagName==='INPUT' && !e.isComposing) {
      if (el.type==='password') one('[data-ai=save]',el.parentElement).click();
      else el.blur();
    }
  };
  scroller.onfocusout=e=>{if (e.target.dataset.hotkey) saveHotkey(e.target);};
  scroller.onchange=async e=>{
    const el=e.target,k=el.dataset.setting;
    if (el.dataset.field) return setField(el);
    if (!k) return;
    const value=['water','stretch'].includes(k)?+el.value:el.value.trim();
    if (['activeProvider','fallbackProvider'].includes(k) && value!=='local' && c.state.providers[value].quota.pct==null) {
      el.value=c.state.cfg[k];toast('请先接入 '+names[value]);open('models',value);return;
    }
    const next=await api.config({[k]:value});
    if (k==='birthday' && value!==next[k]) {el.value=next[k];toast('请填写有效日期，例如 03-28');}
  };
  scroller.oninput=e=>{
    const el=e.target;if (!el.dataset.slider) return;
    rangeText(el);api.config({[el.dataset.slider]:+el.value});
  };
  async function open(id,provider) {
    if (!Object.hasOwn(cards,id)) return;
    const el=$(id),{cfg}=c.state;
    if (id==='models' && online.includes(provider)) expanded.add(provider);
    if (!cfg.openCards.includes(id)) await api.config({openCards:[...cfg.openCards,id]});
    if (!el.isConnected) return;
    if (provider) update(c.state);
    const target=provider?one('[data-model="'+provider+'"]',el) || el:el;
    const scroll=()=>{
      if (!target.isConnected) return;
      scroller.scrollTo({top:scroller.scrollTop+target.getBoundingClientRect().top-scroller.getBoundingClientRect().top-9,behavior:cfg.reduced?'instant':'smooth'});
    };
    scroll();
    if (!cfg.openCards.includes(id)) setTimeout(scroll,275);
    target.classList.remove('flash');void target.offsetWidth;target.classList.add('flash');
    setTimeout(()=>target.classList.remove('flash'),600);
  }
  $('index').onclick=e=>open(e.target.dataset.jump);
  scroller.onclick=async e=>{
    const btn=e.target.closest('button');if (!btn) return;
    const d=btn.dataset,{cfg}=c.state,model=btn.closest('[data-model]');
    if (d.card) return api.config({openCards:cfg.openCards.includes(d.card)?cfg.openCards.filter(k=>k!==d.card):[...cfg.openCards,d.card]});
    if (d.expand) {
      if (expanded.has(d.expand)) expanded.delete(d.expand);else expanded.add(d.expand);
      return providerUpdate(model);
    }
    if (d.ai) return action(btn,model);
    if (d.switch) {
      if (d.switch==='passthrough' && !cfg.passthrough && !await confirmAction('开启鼠标穿透？','按 '+readable(cfg.hotkeys.passthrough)+' 恢复点击。\n也可以从系统托盘关闭穿透。','开启')) return;
      return api.config({[d.switch]:!cfg[d.switch]});
    }
    if (d.value!==undefined) {
      const key=btn.parentElement.dataset.segment;
      if (key==='mode') {
        const id=model.dataset.model;expanded.add(id);
        return api.config({providers:{[id]:{mode:d.value}}});
      }
      return api.config({[key]:key==='chatter'?+d.value:d.value,...(key==='form' && cfg.form!==d.value?{lockedPose:''}:{})});
    }
    if (btn.id==='manage') return memory(c);
    if (btn.id==='recover') return api.recover();
    if (btn.id==='openDataDir' && await api.openDataDir()) toast('无法打开数据目录');
    if (btn.id==='quit') api.quit();
  };
  update();return {scroller,update,open};
}
