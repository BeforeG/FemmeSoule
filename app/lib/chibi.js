'use strict';
const fs=require('node:fs');
const path=require('node:path');

const groups=['IDLE','HAPPY','WALK','DRAG','WORK','SLEEP'];
function fileName(src,extension) {
  if (typeof src!=='string') return '';
  const file=src.replaceAll('\\','/').replace(/^(?:\.\/)?(?:assets\/)?(?:chibi\/)?/,'');
  return /^(?:[\w-]+\/)*[\w.-]+$/i.test(file) && file.toLowerCase().endsWith(extension)?'chibi/'+file:'';
}
function stat(assets,file) {
  if (!file) return;
  try {
    const s=fs.statSync(path.join(assets,file));
    if (s.isFile() && s.size) return s;
  } catch { /* Media may still be rendering. */ }
}

// Accept clips.json-style maps, flat action maps and arrays of {id,file}.
// While the manifest is being written, only probe the six known filenames.
function readChibi(assets) {
  let raw;
  try {raw=JSON.parse(fs.readFileSync(path.join(assets,'chibi.json'),'utf8').replace(/^\uFEFF/,''));}
  catch {raw=null;}
  const clips={},list=raw?.clips || raw?.actions || raw ||
    Object.fromEntries(groups.map(key=>[key,key.toLowerCase()+'.webm']));
  for (const [name,value] of Object.entries(list)) {
    const key=String(value?.id || value?.name || name).toUpperCase().replace(/^CHIBI_/,'');
    if (!/^[A-Z][A-Z0-9_]{0,56}$/.test(key)) continue;
    const pool=Array.isArray(value)?value:[value];
    for (const [i,v] of pool.entries()) {
      const file=fileName(typeof v==='string'?v:v?.file || v?.src,'.webm');
      const video=stat(assets,file);
      if (!video) continue;
      const maskFile=fileName(v.mask?.file || v.mask || 'mask_'+path.basename(file,'.webm')+'.json','.json');
      const mask=stat(assets,maskFile);
      const fps=Number(v.fps) || 24,duration=Number(v.duration) || 4;
      clips['CHIBI_'+key+(i?'_'+i:'')]={file,group:key.split('_')[0],fps,duration,
        frames:Number(v.frames) || Math.round(fps*duration),loop:v.loop!==false,
        mask:mask?{file:maskFile}:null,revision:video.mtimeMs+'-'+(mask?.mtimeMs || 0)};
    }
  }
  return clips;
}
module.exports={readChibi};
