'use strict';
// Portable side-by-side release. The optional desktop sync only copies app files.
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'../..');
const src=path.join(root,'app');
const pkg=require(path.join(src,'package.json'));
const out=path.join(root,'release','FemmeSoule-'+pkg.version+'-Preview');
const app=path.join(out,'resources','app');
const runtime=path.join(root,'release','FemmeSoule');
function copy(a,b) {
  fs.mkdirSync(path.dirname(b),{recursive:true});
  fs.cpSync(a,b,{recursive:true,force:true});
}
function json(file,data) {
  const target=path.join(app,file);
  fs.mkdirSync(path.dirname(target),{recursive:true});
  fs.writeFileSync(target,JSON.stringify(data,null,1)+'\n');
}
function include(file) { copy(path.join(src,file),path.join(app,file)); }
if (fs.readFileSync(path.join(runtime,'version'),'utf8').trim()!==pkg.devDependencies.electron)
  throw Error('Electron runtime version mismatch');
for(const file of fs.readdirSync(runtime)) {
  if(file==='resources'||file.startsWith('.')||/\.(lnk|log)$/i.test(file)) continue;
  copy(path.join(runtime,file),path.join(out,file));
}
for(const name of ['main.js','preload.js','context.js','win32.js','ai.js','ai_persona.js','icon.ico','icon.png','lib','node_modules/koffi']) include(name);
include('renderer');
const {name,version,main,productName,dependencies}=pkg;
json('package.json',{name,version,main,productName,dependencies,private:true});
const clips=require(path.join(src,'assets/clips.json'));
for(const clip of Object.values(clips.clips)) {
  include('assets/'+clip.file);
  if(clip.mask) include('assets/'+clip.mask.file);
}
json('assets/clips.json',clips);
const voices=require(path.join(src,'assets/voices.json'));
json('assets/voices.json',voices);
for(const voice of voices) if(voice.file) include('assets/'+voice.file);
for(const name of ['mouth','music','music.json','ui6','thumbs','chibi','chibi.json','m3/ui/item_stuffed_bunny.png','m3/cg/cg_19.png'])
  if(fs.existsSync(path.join(src,'assets/'+name))) include('assets/'+name);
for(const id of ['01','04','10','13','18','21','22','23']) include('assets/m3/cg/cg_'+id+'.jpg');
for(const id of ['07','10','17','29','32','35']) include('assets/m3/achievements/A'+id+'.png');
console.log(path.join(out,'Femme Soule.exe'));
if(process.argv.includes('--sync-desktop')) {
  // The existing desktop shortcut uses this runtime and its portable profile.
  const desktop=path.join(root,'release','FemmeSoule-0.2.0-Preview');
  const dest=path.join(desktop,'resources','app');
  if(!fs.existsSync(path.join(desktop,'Femme Soule.exe')) ||
     fs.readFileSync(path.join(desktop,'version'),'utf8').trim()!==pkg.devDependencies.electron ||
     JSON.parse(fs.readFileSync(path.join(dest,'package.json'),'utf8')).name!==name)
    throw Error('Desktop preview or Electron version mismatch');
  for(const entry of ['assets','lib','renderer','node_modules/koffi','main.js','preload.js','context.js',
    'win32.js','ai.js','ai_persona.js','icon.ico','icon.png','package.json'])
    copy(path.join(app,entry),path.join(dest,entry));
  console.log('Updated desktop preview:',desktop);
}
