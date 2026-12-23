import {asset} from './ui.js';

export function createMusic(tracks, now) {
  const audio=new Audio();
  let index=now().cfg.track, desired=false, paused=false, duck=false, last=0, error='', epoch=0;
  function volume() {
    const cfg=now().cfg;
    audio.volume=cfg.muted || now().quietRoom ? 0 : cfg.musicVolume*(duck ? .28 : 1);
  }
  function report() {
    last=Date.now();
    const state={index,playing:!audio.paused && !audio.ended,time:audio.currentTime,
      duration:audio.duration || tracks[index]?.duration || 0,error};
    now().playback=state;
    window.desk.playback(state);
  }
  async function play(i,reset=false) {
    const id=++epoch;
    desired=true; error='';
    if (!audio.src || i!==index || reset) {
      index=i;
      audio.src=asset(tracks[index].file);
    }
    volume();
    if (paused) return;
    try { await audio.play(); }
    catch { if (id===epoch && desired && !paused) { error='音轨读取失败'; desired=false; } }
    report();
  }
  function next(direction=1) {
    const len=tracks.length;
    const step=now().cfg.loop==='shuffle' ? 1+Math.floor(Math.random()*(len-1)) : direction;
    return play((index+step+len)%len,true);
  }
  function command({action,value}) {
    if (action==='seek') {
      if (!audio.src) play(index);
      if (Number.isFinite(value)) audio.currentTime=Math.min(audio.duration || tracks[index].duration,Math.max(0,value));
      report();
    } else if (action==='next' || action==='prev') next(action==='next'?1:-1);
    else if (action==='play' && Number.isInteger(value) && tracks[value]) play(value,true);
    else if (action==='toggle') {
      if (desired) { desired=false; epoch++; audio.pause(); report(); }
      else play(index);
    }
  }
  audio.onended=()=>{ if (desired) now().cfg.loop==='one'?play(index,true):next(); };
  audio.ontimeupdate=()=>{ if (Date.now()-last>480) report(); };
  audio.onpause=report;
  return { command, volume, playing:()=>desired && !paused && !audio.paused,
    duck:v=>{duck=v;volume();}, suspend:v=>{paused=v; if(v) audio.pause(); else if(desired) play(index);} };
}
