const R3=Math.sqrt(3),DIRS=[[1,0],[0,1],[-1,1],[-1,0],[0,-1],[1,-1]],key=(q,r)=>q+','+r;
const COLS=['#e5484d','#3e8ef7','#f5b83d','#46b36b','#a45be0','#f07c3a','#27b5b0','#e05fa0'],ICONS=['🏠','🌾','⛏️','🛡️','🗼','🏭'];
const T={ocean:['#1b3763','اقیانوس'],sea:['#2c5f9e','دریا'],plain:['#86b25a','دشت'],forest:['#3f7a45','جنگل'],hill:['#a39560','تپه'],mtn:['#8c919b','کوه'],desert:['#dcc682','بیابان']};
// noise: must stay identical to terr() in server.py
function mkTerr(seed){const cache=new Map();
 const h=(x,y,z)=>{let n=(Math.imul(x,374761393)+Math.imul(y,668265263)+Math.imul(z,1274126177))|0;n=Math.imul(n^(n>>>13),1274126177);n^=n>>>16;return(n>>>0)/4294967296};
 const vn=(x,y,z)=>{const xi=Math.floor(x),yi=Math.floor(y),xf=x-xi,yf=y-yi,u=xf*xf*(3-2*xf),v=yf*yf*(3-2*yf),a=h(xi,yi,z),b=h(xi+1,yi,z),c=h(xi,yi+1,z),d=h(xi+1,yi+1,z);return a+(b-a)*u+(c-a)*v+(a-b-c+d)*u*v};
 const fbm=(x,y,z)=>(vn(x,y,z)+.5*vn(x*2,y*2,z+1)+.25*vn(x*4,y*4,z+2))/1.75;
 return(q,r)=>{const k=key(q,r);let t=cache.get(k);if(t)return t;
  const x=(q+r/2)*.07,y=r*.0606,e=fbm(x,y,seed),m=fbm(x+50,y+50,seed+7);
  t=e<.37?'ocean':e<.44?'sea':e>.68?'mtn':e>.6?'hill':m<.36?'desert':m>.56?'forest':'plain';cache.set(k,t);return t}}
// m.owner: key -> [uid, buildingId]; m.vis: null (see all) or (q,r)=>bool
function HexMap(cv,o){
 const ctx=cv.getContext('2d'),terr=mkTerr(o.seed),m={terr,owner:new Map(),cities:[],names:{},sel:null,hl:new Set(),vis:o.vis||null,iconOf:()=>'🏠',onPick(){}};
 let s=26,cam={x:0,y:0},W,H,dpr,drag=null;m.cam=cam;
 const col=u=>COLS[u%8],seen=(q,r)=>!m.vis||m.vis(q,r),sx=(q,r)=>(R3*(q+r/2)-cam.x)*s+W/2,sy=r=>(1.5*r-cam.y)*s+H/2;
 function hex(x,y,z){ctx.beginPath();for(let i=0;i<6;i++){const a=(60*i-30)*Math.PI/180;i?ctx.lineTo(x+z*Math.cos(a),y+z*Math.sin(a)):ctx.moveTo(x+z*Math.cos(a),y+z*Math.sin(a))}ctx.closePath()}
 function draw(){ctx.setTransform(dpr,0,0,dpr,0,0);ctx.fillStyle='#0a0f1c';ctx.fillRect(0,0,W,H);
  const r0=Math.floor((cam.y-H/2/s)/1.5)-1,r1=Math.ceil((cam.y+H/2/s)/1.5)+1,edges=[];
  ctx.lineWidth=1;ctx.textAlign='center';ctx.textBaseline='middle';
  for(let r=r0;r<=r1;r++){const q0=Math.floor((cam.x-W/2/s)/R3-r/2)-1,q1=Math.ceil((cam.x+W/2/s)/R3-r/2)+1;
   for(let q=q0;q<=q1;q++){if(!seen(q,r))continue;const x=sx(q,r),y=sy(r),t=terr(q,r),k=key(q,r),o=m.owner.get(k);
    hex(x,y,s);ctx.fillStyle=T[t][0];ctx.fill();
    if(o){ctx.fillStyle=col(o[0])+'66';ctx.fill();edges.push([q,r,o[0],x,y])}
    ctx.strokeStyle='rgba(0,0,0,.28)';ctx.stroke();
    if(o&&o[1]!=null&&s>=14){ctx.font=s*.85+'px sans-serif';ctx.fillText(m.iconOf(o[1]),x,y+1)}
    else if(s>=20&&(t==='forest'||t==='mtn')){ctx.globalAlpha=.75;ctx.font=s*.8+'px sans-serif';ctx.fillText(t==='forest'?'🌲':'⛰️',x,y);ctx.globalAlpha=1}
    if(m.hl.has(k)){hex(x,y,s*.92);ctx.fillStyle='rgba(255,255,255,.3)';ctx.fill();ctx.setLineDash([5,4]);ctx.strokeStyle='#fff';ctx.lineWidth=2;ctx.stroke();ctx.setLineDash([])}}}
  ctx.lineWidth=Math.max(2,s*.12);ctx.lineCap='round';
  for(const[q,r,u,x,y]of edges){ctx.strokeStyle=col(u);
   DIRS.forEach(([a,b],i)=>{const n=m.owner.get(key(q+a,r+b));if(n&&n[0]===u)return;
    const c1=(60*i-30)*Math.PI/180,c2=(60*i+30)*Math.PI/180;ctx.beginPath();ctx.moveTo(x+s*Math.cos(c1),y+s*Math.sin(c1));ctx.lineTo(x+s*Math.cos(c2),y+s*Math.sin(c2));ctx.stroke()})}
  for(const[q,r,u]of m.cities){if(!seen(q,r))continue;const x=sx(q,r),y=sy(r);
   ctx.fillStyle='#fffdf5';ctx.strokeStyle=col(u);ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(x,y,s*.52,0,7);ctx.fill();ctx.stroke();ctx.font=s*.7+'px sans-serif';ctx.fillStyle='#000';ctx.fillText('🏛️',x,y+1)}
  if(m.sel&&seen(...m.sel)){hex(sx(...m.sel),sy(m.sel[1]),s);ctx.strokeStyle='#fff';ctx.lineWidth=3;ctx.stroke()}}
 function pick(px,py){const wx=(px-W/2)/s+cam.x,wy=(py-H/2)/s+cam.y,r=wy/1.5,x=wx/R3-r/2,z=r,y=-x-z;
  let rx=Math.round(x),ry=Math.round(y),rz=Math.round(z);const dx=Math.abs(rx-x),dy=Math.abs(ry-y),dz=Math.abs(rz-z);
  if(dx>dy&&dx>dz)rx=-ry-rz;else if(dy>dz)ry=-rx-rz;else rz=-rx-ry;return[rx,rz]}
 m.resize=()=>{dpr=devicePixelRatio||1;W=cv.clientWidth||innerWidth;H=cv.clientHeight||innerHeight;cv.width=W*dpr;cv.height=H*dpr;draw()};
 m.draw=draw;m.zoom=f=>{s=Math.min(70,Math.max(8,s*f));draw()};
 m.center=(q,r)=>{cam.x=R3*(q+r/2);cam.y=1.5*r;draw()};
 cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);drag={x:e.clientX,y:e.clientY,m:false}};
 cv.onpointermove=e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>4)drag.m=true;if(!drag.m)return;cam.x-=dx/s;cam.y-=dy/s;drag.x=e.clientX;drag.y=e.clientY;draw()};
 cv.onpointerup=e=>{if(drag&&!drag.m){const[q,r]=pick(e.clientX,e.clientY);if(seen(q,r))m.onPick(q,r)}drag=null};
 cv.onwheel=e=>{e.preventDefault();m.zoom(e.deltaY<0?1.12:.89)};
 addEventListener('resize',m.resize);m.resize();return m}
