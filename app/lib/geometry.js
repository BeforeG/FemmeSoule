'use strict';

// All rectangles use Electron's device-independent coordinates. The bottom centre
// is the anchor, even when a wheel resize changes both the margin and the stage.
const clamp = (n, lo, hi) => Math.max(lo, Math.min(hi, n));
const strength = cfg => cfg.reduced ? 0 : ({off:0,soft:.6,normal:1,lively:1.35}[cfg.physics] ?? 1);
function layout(cfg, area) {
  const q=cfg.form==='chibi', ratio=q?1.4:1.32;
  const size=q?clamp(cfg.chibiSize || 168,120,260):typeof cfg==='number'?cfg:cfg.size;
  let h=Math.max(72,Math.min(Math.round(size),area.height-136,Math.floor((area.width-16)/ratio)));
  const lipFor=h=>Math.max(q?20:24,Math.round(h*(q ? .11 : .086)));
  const roomFor=h=>clamp(Math.round(h*(q ? .7 : .36)),116,156);
  while (h>72 && h+lipFor(h)+roomFor(h)>area.height) h--;
  const width=Math.min(area.width,Math.max(318,Math.round(h*ratio)+16));
  const lip=lipFor(h),height=Math.min(area.height,Math.max(300,h+lip+roomFor(h)));
  return {width,height,h,lip,form:q?'chibi':'2d'};
}
function fit(rect, area) {
  const width = Math.min(area.width, Math.round(rect.width));
  const height = Math.min(area.height, Math.round(rect.height));
  const x = clamp(Math.round(rect.x), area.x, area.x + area.width - width);
  const y = clamp(Math.round(rect.y), area.y, area.y + area.height - height);
  return { x, y, width, height };
}
function position(cfg, area, previous, target) {
  const { width, height } = layout(cfg, area);
  let x = area.x + area.width - width - 8, y = area.y + area.height - height;
  if (cfg.dock === 'free' && Number.isFinite(cfg.cx) && Number.isFinite(cfg.base)) {
    x = cfg.cx - width / 2;
    y = cfg.base - height;
  } else if (cfg.dock === 'left') x = area.x + 8;
  else if (cfg.dock === 'center') x = area.x + (area.width - width) / 2;
  else if (['follow', 'windowTop'].includes(cfg.dock)) {
    if (target) {
      const top = cfg.dock === 'windowTop';
      x = target.x + (top ? (target.width - width) / 2 : target.width - width - 12);
      y = target.y + (top ? 0 : target.height - 4) - height;
    } else if (previous) {
      x = previous.x + (previous.width - width) / 2;
      y = previous.y + previous.height - height;
    }
  }
  return fit({x, y, width, height}, area);
}
function anchor(b) { return { cx: Math.round(b.x + b.width / 2), base: b.y + b.height }; }
function peekRect(cfg,area,side=cfg.peek) {
  const {width,height,h}=layout(cfg,area);
  const figure=h*(cfg.form==='chibi'?1:1.2833);
  const visible=figure*.42;
  const x=side==='left'?area.x-(width/2+figure/2-visible):area.x+area.width-(width/2-figure/2+visible);
  const y=clamp((cfg.base ?? area.y+area.height)-height,area.y,area.y+area.height-height);
  return {x:Math.round(x),y,width,height};
}
function panelNear(pet, area) {
  const width = 408, height = Math.min(620, area.height - 16);
  const gap = 4;
  const right = pet.x + pet.width + gap;
  const left = pet.x - width - gap;
  const roomL = pet.x - area.x, roomR = area.x + area.width - right;
  const x = roomR >= width || roomR > roomL ? right : left;
  return fit({x, y: pet.y + pet.height - height - 8, width, height}, area);
}
module.exports = { layout, fit, position, anchor, panelNear, peekRect, clamp, strength };
