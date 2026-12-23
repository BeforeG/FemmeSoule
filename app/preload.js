'use strict';
const {contextBridge,ipcRenderer} = require('electron');
const routes = ['init','ready','open','close','hide','quit','config','act','focus','note',
  'match','chat','ai','music','star','playback','mask','drag','first','status',
  'petFocus','peek','clipboard','clipBytes','expandChat','recover','reduced','cancelChat',
  'openDataDir','copyText','stageClip','voiceProgress'];
const api = {};
for (const key of routes) api[key] = (...args)=>ipcRenderer.invoke('desk',key,...args);
api.interactive = flag => ipcRenderer.send('interactive',!!flag);
const listeners = new Map();
ipcRenderer.on('event',(_event,type,payload)=>{
  for (const fn of listeners.get(type) || []) fn(payload);
});
api.on = (name,callback) => {
  if (!listeners.has(name)) listeners.set(name,new Set());
  const set=listeners.get(name);
  set.add(callback);
  return ()=>set.delete(callback);
};
contextBridge.exposeInMainWorld('desk',api);
