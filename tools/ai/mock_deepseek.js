'use strict';
/* M4 本地 mock DeepSeek，用于无 key 开发/自动化测试
 * 启动：node tools/ai/mock_deepseek.js
 * 让 app 走 mock：FSD_AI_BASE_URL=http://127.0.0.1:18765
 * 可选：FSD_MOCK_PRIMARY_FAIL=1 让 deepseek-flash 永远 500（测 v4-pro 兜底）
 */
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = Number(process.env.FSD_MOCK_PORT || 18765);
const LOG = path.join(__dirname, '..', '..', 'research', '_scratch', 'ai_mock_requests.jsonl');
const PRIMARY_FAIL = process.env.FSD_MOCK_PRIMARY_FAIL === '1';
let n = 0;

function log(obj) {
  try {
    fs.mkdirSync(path.dirname(LOG), { recursive: true });
    fs.appendFileSync(LOG, JSON.stringify(obj) + '\n');
  } catch (e) { }
}

function send(res, status, obj) {
  const body = typeof obj === 'string' ? obj : JSON.stringify(obj);
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Content-Length': Buffer.byteLength(body) });
  res.end(body);
}

function userText(body) {
  try {
    const msgs = (body && body.messages) || [];
    const last = [...msgs].reverse().find(m => m.role === 'user');
    return (last && last.content) || '';
  } catch (e) { return ''; }
}

const server = http.createServer((req, res) => {
  if (req.method !== 'POST' || !/\/chat\/completions$/.test(req.url)) {
    send(res, 404, { error: { message: 'not found' } });
    return;
  }
  let raw = '';
  req.on('data', c => { raw += c; if (raw.length > 2e6) req.destroy(); });
  req.on('end', () => {
    n++;
    let body = {};
    try { body = JSON.parse(raw); } catch (e) { }
    const text = userText(body);
    const isPing = /ping/i.test(text);
    const model = body.model || '';
    log({ n, at: new Date().toISOString(), model, response_format: body.response_format, thinking: body.thinking, max_tokens: body.max_tokens, last_user: text.slice(0, 160), auth: req.headers.authorization ? 'present' : 'missing' });

    if (PRIMARY_FAIL && model !== 'deepseek-v4-pro') {
      send(res, 500, { error: { message: 'mock primary down' } });
      return;
    }
    if (/FAIL500/.test(text)) {
      send(res, 500, { error: { message: 'mock fail 500' } });
      return;
    }
    if (/BADJSON/.test(text)) {
      send(res, 200, { model, choices: [{ message: { role: 'assistant', content: '这不是 JSON' } }] });
      return;
    }
    if (isPing) {
      send(res, 200, { model, choices: [{ message: { role: 'assistant', content: '{"ok":true}' } }], usage: { total_tokens: 10 } });
      return;
    }

    let content;
    if (/每天.*睡|凌晨.*睡|作息/.test(text)) {
      content = JSON.stringify({
        say: '凌晨三点才睡……达令，你是在等地狱开门吗？我记住了。',
        emotion: 'tipsy', action: 'suggest', voice_intent: 'tease', serve: null,
        memory_write: [{ kind: 'habit', key: '作息', value: '达令每天凌晨三点才睡' }],
      });
    } else if (/别叫我|叫我/.test(text)) {
      content = JSON.stringify({
        say: '好，达令。只叫达令。……这个名字从你嘴里说出来，真好听。',
        emotion: 'happy', action: null, voice_intent: 'praise', serve: null,
        memory_write: [{ kind: 'expression', key: '称呼', value: '达令希望被叫达令，不喜欢宝贝' }],
      });
    } else if (/记住|咖啡|喜欢什么/.test(text)) {
      content = JSON.stringify({
        say: '咖啡？……哼，苦的东西，配酒倒是不错。我记住了，达令。',
        emotion: 'playful', action: 'suggest', voice_intent: 'tease', serve: null,
        memory_write: [{ kind: 'preference', key: '咖啡', value: '达令喜欢喝咖啡' }],
      });
    } else if (/喝|干杯|酒/.test(text)) {
      content = JSON.stringify({
        say: '干杯。今晚这一杯，敬你，也敬我不肯放手的永远。',
        emotion: 'tipsy', action: 'cheer', voice_intent: 'drink', serve: 'light',
        memory_write: null,
      });
    } else if (/难过|累|烦/.test(text)) {
      content = JSON.stringify({
        say: '过来。今天不逗你了，把杯子放下，靠一会儿。',
        emotion: 'calm', action: null, voice_intent: 'comfort', serve: null,
        memory_write: null,
      });
    } else if (/我回来了|你好|在吗/.test(text)) {
      content = JSON.stringify({
        say: '嘻嘻，欢迎回来。今天也陪我喝到地狱去吧？',
        emotion: 'happy', action: 'cheer', voice_intent: 'greet', serve: null,
        memory_write: null,
      });
    } else {
      content = JSON.stringify({
        say: '……达令，我在听。再靠近一点，说给我听。',
        emotion: 'calm', action: null, voice_intent: 'calm', serve: null,
        memory_write: null,
      });
    }
    // 模拟一点点延迟，方便看“想…”状态
    setTimeout(() => {
      send(res, 200, {
        id: 'mock-' + n, model: model || 'deepseek-flash',
        choices: [{ index: 0, message: { role: 'assistant', content }, finish_reason: 'stop' }],
        usage: { prompt_tokens: 1200, completion_tokens: 60, total_tokens: 1260 },
      });
    }, Number(process.env.FSD_MOCK_DELAY || 450));
  });
});
server.listen(PORT, '127.0.0.1', () => {
  console.log('mock deepseek listening on http://127.0.0.1:' + PORT);
  console.log('log:', LOG);
});
