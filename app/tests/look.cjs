const {app}=require('electron'),fs=require('node:fs'),path=require('node:path');
const out=path.resolve(__dirname,'../../tools/tmp/qa');
fs.mkdirSync(out,{recursive:true});
process.env.FEMME_USERDATA=path.join(out,'look-profile');
process.env.FEMME_TEST='1';
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
setTimeout(()=>{console.error('test timeout');app.exit(1);},19000);
app.on('browser-window-created',(_,win)=>{
  win.webContents.on('console-message',(_event,level,message)=>console.log('renderer',level,message));
  win.webContents.on('did-fail-load',(_event,code,message)=>console.log('load',code,message));
});
app.on('nightshift-test', async({win,patch,act})=>{
  try {
    patch({muted:true,size:272,hideOnFullscreen:false});
    const shot=async(w,id)=>{
      const page=await w.webContents.capturePage();
      fs.writeFileSync(path.join(out,id+'.png'),page.toPNG());
      console.log(id,w.getBounds(),page.getSize());
    };
    await wait(1450);
    console.log('visible',win.visible());
    await shot(win.petWin,'pet');
    if (process.argv.includes('--panel')) {
      win.openPanel('home'); await wait(1100);
      await shot(win.panelWin,'home');
    }
    console.log(await win.petWin.webContents.executeJavaScript('document.getElementById("figure").dataset.clip'));
    app.quit();
  } catch(e) {console.error(e);app.exit(1);}
});
require('../main');
