'use strict';
const {fit,clamp,strength}=require('./geometry');

function spring(point,target,dt) {
  let settled=true;
  for (const axis of ['x','y']) {
    const v='v'+axis;
    point[v]+=(220*(target[axis]-point[axis])-26*point[v])*dt;
    point[axis]+=point[v]*dt;
    if (Math.abs(point[axis]-target[axis])<.5 && Math.abs(point[v])<5) {
      point[axis]=target[axis];point[v]=0;
    } else settled=false;
  }
  return settled;
}
function velocity(samples) {
  const last=samples.at(-1);
  const first=samples.find(p=>p.t>=last.t-50) || last;
  const seconds=Math.max(.016,(last.t-first.t)/1000);
  return {vx:(last.x-first.x)/seconds,vy:(last.y-first.y)/seconds};
}
function edgeSide(b,a) {
  const l=b.x-a.x,r=a.x+a.width-b.width-b.x;
  return Math.min(l,r)<=28?(l<r?'left':'right'):'';
}
function launch(b,v,a,cfg) {
  const gain=strength(cfg);
  if (!gain || Math.hypot(v.vx,v.vy)<=1100) return null;
  return {...b,vx:clamp(v.vx*gain,-9000,9000),vy:clamp(v.vy*gain,-6000,6000),origin:b.x,
    grounded:b.y+b.height>=a.y+a.height && v.vy>=0};
}
function flight(p,a,dt,edgePeek) {
  const drag=.90**(dt/.016);
  const maxX=a.x+a.width-p.width,floor=a.y+a.height-p.height;
  p.vx*=drag;
  p.vy=p.grounded?0:p.vy*drag+2600*dt;
  p.x+=p.vx*dt;p.y+=p.vy*dt;
  let land=0,peek='';
  if (p.x<=a.x || p.x>=maxX) {
    if (edgePeek && Math.abs(p.vx)>600) peek=p.x<=a.x?'left':'right';
    p.x=clamp(p.x,a.x,maxX);p.vx*=-.40;
  }
  if (Math.abs(p.x-p.origin)>a.width*.6) {
    p.x=p.origin+Math.sign(p.x-p.origin)*a.width*.6;p.vx=0;
  }
  if (p.y<a.y) {p.y=a.y;p.vy=Math.abs(p.vy)*.40;}
  if (p.y>=floor && !p.grounded) {
    land=p.vy;p.y=floor;p.vy*=-.32;
    if (Math.abs(p.vy)<40) {p.grounded=true;p.vy=0;}
  }
  return {rect:fit(p,a),land,peek,done:!!peek || (p.grounded && Math.abs(p.vx)<40)};
}
module.exports={spring,velocity,edgeSide,launch,flight};
