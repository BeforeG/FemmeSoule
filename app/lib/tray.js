'use strict';
const {Tray, Menu, app, nativeImage} = require('electron');
const path = require('node:path');
function createTray(win, data, patch, focus, act) {
  const tray = new Tray(nativeImage.createFromPath(path.join(__dirname,'..','icon.ico')));
  let lastKey = '';
  const toggle = ()=>win.hidden() ? win.show() : win.hide();
  tray.on('click',toggle);
  function refresh() {
    const c = data.cfg, f = data.focus;
    const key = JSON.stringify([win.hidden(),c.muted,c.quiet,c.passthrough,c.alwaysOnTop,c.dock,c.display,c.size,c.chibiSize,c.form,
      f?.ends,f?.remaining,c.focusMin,win.displayList()]);
    if (lastKey===key) return;
    lastKey=key;
    tray.setToolTip('梵·醺儿  ·  '+(win.hidden() ? '已收起' : c.passthrough ? '鼠标穿透中' : f ? '专注看店' : '群魔殿营业中'));
    const check = (label,name) => ({label,type:'checkbox',checked:c[name],click:()=>patch({[name]:!c[name]})});
    const screens = win.displayList();
    const q=c.form==='chibi';
    const menu = [
      {label:win.hidden()?'叫她回来':'收起到托盘',click:toggle},
      {label:'群魔殿  ·  互动面板',click:()=>win.openPanel('home')},
      {label:'和她说话',click:()=>win.openPanel('chat')},
      {type:'separator'},
      f ? {label:'专注看店',submenu:[
        {label:f.remaining?'继续专注':'暂停专注',click:()=>focus(f.remaining?'resume':'pause')},
        {label:'结束本次专注',click:()=>focus('stop')}]}
        : {label:'专注看店  ·  '+c.focusMin+' 分钟',click:()=>focus('start')},
      {label:'小本子',click:()=>win.openPanel('notes')},
      {label:'让她打个盹 / 叫醒她',click:()=>act('sleep')},
      {type:'separator'},check('静音','muted'),check('勿扰','quiet'),check('鼠标穿透','passthrough'),
      {label:'位置与大小',submenu:[
        check('置顶','alwaysOnTop'),
        {label:q?'切换为 2D 立绘':'切换为 Q 版',click:()=>patch({form:q?'2d':'chibi'})},
        {type:'separator'},
        ...[['自由摆放','free'],['左下','left'],['底部居中','center'],['右下','right'],['窗口上沿','windowTop'],['跟随窗口','follow']]
          .map(([label,dock])=>({label,type:'radio',checked:c.dock===dock,click:()=>patch({dock})})),
        {type:'separator'},
        ...screens.map(s=>({label:'移到 '+s.label,click:()=>patch({display:s.id,dock:'right'})})),
        {type:'separator'},
        ...(q?[120,168,220,260]:[180,272,360,440]).map(size=>({label:size+' 像素',click:()=>patch({[q?'chibiSize':'size']:size})})),
        {type:'separator'},{label:'找回桌宠',click:()=>win.recover()}
      ]},
      {label:'设置',click:()=>win.openPanel('settings')},
      {type:'separator'},{label:'退出 Femme Soule',click:()=>app.quit()}
    ];
    tray.setContextMenu(Menu.buildFromTemplate(menu));
  }
  refresh();
  return {refresh,destroy:()=>tray.destroy()};
}
module.exports = {createTray};
