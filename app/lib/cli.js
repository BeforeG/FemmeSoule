'use strict';

const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const {execFile,spawn} = require('node:child_process');
const {promisify} = require('node:util');
const execute = promisify(execFile);
const binary = {codex:'codex',deepseek:'dsh',gemini:'gemini'};
const npmEntry = {deepseek:'@deepseek-ai/dsh/lib/bin.js',gemini:'@google/gemini-cli/dist/index.js'};
const windows = process.platform==='win32';

function exists(file) {
  try { return path.isAbsolute(file) && !file.startsWith('\\\\') && fs.statSync(file).isFile(); }
  catch { return false; }
}
function fromPath(names) {
  for (const dir of (process.env.PATH || '').split(path.delimiter)) {
    if (!dir) continue;
    for (const name of names) {
      const file=path.join(dir.replace(/^"|"$/g,''),name);
      if (exists(file)) return file;
    }
  }
  return '';
}
function findCli(id, override='') {
  if (!Object.hasOwn(binary,id)) return '';
  const name=binary[id];
  const names=windows ? (id==='codex'?['codex.exe']:[name+'.exe',name+'.cmd']) : [name];
  if (override) return names.includes(path.basename(override).toLowerCase()) && exists(override) ? override : '';
  const direct=fromPath(names);
  if (direct || !windows) return direct;
  if (id!=='codex') {
    const npm=path.join(process.env.APPDATA||'','npm',name+'.cmd');
    return exists(npm)?npm:'';
  }
  if (!process.env.LOCALAPPDATA) return '';
  const base=path.join(process.env.LOCALAPPDATA,'OpenAI','Codex','bin');
  try {
    const files=fs.readdirSync(base,{recursive:true}).filter(f=>path.basename(f).toLowerCase()==='codex.exe')
      .map(f=>path.join(base,f)).filter(exists);
    return files.sort((a,b)=>fs.statSync(b).mtimeMs-fs.statSync(a).mtimeMs)[0] || '';
  } catch { return ''; }
}

// npm .cmd shims interpolate their arguments in cmd.exe. Run their known JS
// entrypoints directly so no chat text is ever parsed by a command shell.
function invocation(id, file) {
  if (!file) throw new Error('未找到 CLI');
  if (!/\.cmd$/i.test(file)) return {file,args:[]};
  const entry=path.join(path.dirname(file),'node_modules',npmEntry[id]);
  const node=fromPath(['node.exe']);
  if (!exists(entry) || !node) throw new Error('请检查 Node.js 和 CLI 的安装');
  return {file:node,args:[entry]};
}
async function runCli(id, file, model, messages, signal, pulse) {
  const bin=invocation(id,file);
  const dir=await fs.promises.mkdtemp(path.join(os.tmpdir(),'femme-chat-'));
  const output=path.join(dir,'reply.txt');
  const prompt='仅进行文本对话，不要调用工具、浏览文件或联网。按以下对话的 system 要求回答最后一条 user 消息。\n'+JSON.stringify(messages);
  const args=id==='codex' ? ['exec','--skip-git-repo-check','-s','read-only','-o',output,'--ephemeral',
    ...(model?['-m',model]:[]),prompt] :
    id==='gemini' ? ['-p',prompt] : ['--profile','headless',prompt];
  try {
    signal.throwIfAborted();
    const task=execute(bin.file,[...bin.args,...args],{cwd:dir,windowsHide:true,shell:false,
      signal,timeout:45000,maxBuffer:2*1024*1024,encoding:'utf8'});
    task.child.stdin?.end();
    task.child.stderr?.on('data',s=>{
      if (/needs? approval|awaiting (?:approval|input)|请确认|等待授权/i.test(s)) pulse('waiting');
      else if (/tool|executing|running/i.test(s)) pulse('working');
    });
    const {stdout}=await task;
    return id==='codex' ? await fs.promises.readFile(output,'utf8') : stdout;
  } finally {
    await fs.promises.rm(dir,{recursive:true,force:true,maxRetries:3}).catch(()=>{});
  }
}

async function launchCliLogin(id,file) {
  if (!windows || !file) throw new Error('请先安装 CLI，再在终端登录');
  const bin=invocation(id,file);
  // Only the explicit login button opens a console. All paths are environment
  // values, never PowerShell source, and no user prompt or key is passed here.
  const shell=path.join(process.env.SystemRoot,'System32','WindowsPowerShell','v1.0','powershell.exe');
  const command='& $env:FEMME_LOGIN_CLI'+(bin.args.length?' $env:FEMME_LOGIN_ENTRY':'')+(id==='codex'?' login':'');
  await new Promise((resolve,reject)=>{
    const child=spawn(shell,['-NoLogo','-NoProfile','-NoExit','-Command',command],{
      cwd:os.homedir(),detached:true,stdio:'ignore',windowsHide:false,
      env:{...process.env,FEMME_LOGIN_CLI:bin.file,FEMME_LOGIN_ENTRY:bin.args[0]||''}});
    child.once('error',reject);
    child.once('spawn',()=>{child.unref();resolve();});
  });
}
module.exports={findCli,runCli,launchCliLogin};
