"""Make an offline WebGL2 orbit viewer backed by the actual CAD-derived GLB."""
from pathlib import Path
import base64
H=Path(__file__).resolve().parent
glb=H/(H.name+'.glb')
page=r'''<!DOCTYPE html>
<html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>SpiderMech V7 – 3D CAD</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f6f8;color:#1b2935;font:14px system-ui,sans-serif;display:flex;flex-direction:column;height:100dvh;overflow:hidden}
header{padding:14px 20px;border-bottom:1px solid #dce3e8;display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;background:#fff}
h1{margin:0;font-size:19px;letter-spacing:-.3px}.sub{font-size:12px;color:#647481;margin-top:3px}.tools{display:flex;gap:7px;flex-wrap:wrap;align-items:center}
button,select{height:35px;border:1px solid #ccd5dd;background:#fff;border-radius:7px;color:#213748;padding:0 12px;font:inherit;cursor:pointer}
button:hover,select:hover{background:#edf3f7}button:focus-visible,select:focus-visible{outline:2px solid #267cab}
main{position:relative;flex:1;min-height:0}canvas{width:100%;height:100%;display:block;touch-action:none;cursor:grab}canvas:active{cursor:grabbing}
.hint{position:absolute;top:16px;left:18px;background:#ffffffd9;border:1px solid #d9e1e7;border-radius:10px;padding:11px 13px;line-height:1.55;pointer-events:none;color:#4b5f6e}
footer{padding:9px 20px;border-top:1px solid #dce3e8;background:white;color:#61727d;font-size:12px}
#err{display:none;padding:25px} @media(max-width:600px){header{padding:10px}.hint{font-size:11px;top:8px;left:8px;padding:6px 8px}button,select{padding:0 8px;font-size:12px}footer{font-size:10px;padding:8px}}
</style>
<header><div><h1>SpiderMech V7</h1><div class="sub">8 servo · 8 DOF · mô hình CAD thực</div></div>
<div class="tools"><select id="mode" aria-label="Chọn bộ phận"><option value="all">Toàn bộ robot</option><option value="imu">GY-521 (8 chân)</option><option value="screen">ES3C28P và gá</option><option value="battery">Khay pin 18650</option><option value="deck">Khay mạch / lỗ thân</option><option value="wire">Lỗ dẫn dây coxa</option><option value="print">Khung in 3D</option><option value="leg">Một cụm chân</option><option value="coxa">Càng hông</option><option value="tibia">Cẳng chân</option></select><button id="iso">3D</button><button id="front">Trước</button><button id="top">Trên</button><button id="side">Bên</button><button id="under">Dưới</button><button id="minus" aria-label="Thu nhỏ">−</button><button id="plus" aria-label="Phóng to">+</button></div></header>
<main><canvas id="cv" aria-label="Mô hình robot 3D có thể xoay"></canvas><div class="hint" id="hint">Kéo để xoay · Cuộn để zoom<br>Shift + kéo để dịch</div><div id="err">Trình duyệt chưa hỗ trợ WebGL 2. Mở file GLB hoặc FreeCAD.</div></main><footer id="info">CAD tư thế tĩnh · không phải mô phỏng chuyển động</footer>
<script>
const cv=document.getElementById('cv'),gl=cv.getContext('webgl2',{antialias:true,alpha:false});
if(!gl){document.getElementById('err').style.display='block';cv.style.display='none';throw Error('WebGL2 unavailable')}
const data=Uint8Array.from(atob('__GLB__'),c=>c.charCodeAt(0)), dv=new DataView(data.buffer), jl=dv.getUint32(12,true),g=JSON.parse(new TextDecoder().decode(data.subarray(20,20+jl))),base=28+jl;
function shader(type,text){const s=gl.createShader(type);gl.shaderSource(s,text);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s}
const vs=shader(gl.VERTEX_SHADER,`#version 300 es
in vec3 p;in vec3 n;uniform mat4 vp;out vec3 N;out vec3 P;void main(){P=p;N=n;gl_Position=vp*vec4(p,1.);}`);
const fs=shader(gl.FRAGMENT_SHADER,`#version 300 es
precision highp float;in vec3 N;in vec3 P;uniform vec3 color;uniform vec3 eye;uniform float metallic;out vec4 frag;
void main(){vec3 n=normalize(N),v=normalize(eye-P);vec3 l=normalize(vec3(0.65,1.,0.45)),h=normalize(l+v);float diff=max(dot(n,l),0.);float rim=pow(1.-max(dot(n,v),0.),3.);float fill=max(dot(n,normalize(vec3(-0.5,0.3,-0.8))),0.);float spec=pow(max(dot(n,h),0.),metallic>0.1?35.:22.);vec3 c=color*(0.38+0.72*diff+0.28*fill)+vec3(0.6)*spec*(0.12+0.28*metallic)+vec3(0.04)*rim;frag=vec4(clamp(c,0.,1.),1.);}`);
const prog=gl.createProgram();gl.attachShader(prog,vs);gl.attachShader(prog,fs);gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));gl.useProgram(prog);
const lp=gl.getAttribLocation(prog,'p'),ln=gl.getAttribLocation(prog,'n'),lvp=gl.getUniformLocation(prog,'vp'),lc=gl.getUniformLocation(prog,'color'),le=gl.getUniformLocation(prog,'eye'),lm=gl.getUniformLocation(prog,'metallic');
function arr(i){const a=g.accessors[i],b=g.bufferViews[a.bufferView],o=base+b.byteOffset+(a.byteOffset||0);return a.componentType===5126?new Float32Array(data.buffer,o,a.count*3):new Uint32Array(data.buffer,o,a.count)}
function upload(kind,a){const b=gl.createBuffer();gl.bindBuffer(kind,b);gl.bufferData(kind,a,gl.STATIC_DRAW);return b}
const objects=g.nodes.filter(n=>n.mesh!==undefined).map(node=>{const q=g.meshes[node.mesh].primitives[0],a=g.accessors[q.attributes.POSITION],mat=g.materials[q.material].pbrMetallicRoughness,vao=gl.createVertexArray();gl.bindVertexArray(vao);upload(gl.ARRAY_BUFFER,arr(q.attributes.POSITION));gl.enableVertexAttribArray(lp);gl.vertexAttribPointer(lp,3,gl.FLOAT,false,0,0);upload(gl.ARRAY_BUFFER,arr(q.attributes.NORMAL));gl.enableVertexAttribArray(ln);gl.vertexAttribPointer(ln,3,gl.FLOAT,false,0,0);upload(gl.ELEMENT_ARRAY_BUFFER,arr(q.indices));const color=mat.baseColorFactor.slice(0,3).map(c=>c<=.0031308?12.92*c:1.055*c**(1/2.4)-.055);return{name:node.name,role:node.extras.role,vao,count:g.accessors[q.indices].count,min:a.min,max:a.max,color,metal:mat.metallicFactor}});
gl.bindVertexArray(null);gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.clearColor(.925,.95,.966,1);
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,t)=>a.map(x=>x*t),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>mul(a,1/Math.max(1e-10,Math.sqrt(dot(a,a))));
let az=.64,el=.49,dist=.6,target=[0,.065,0],rad=.2,active=objects;
function mm(a,b){let c=new Float32Array(16);for(let j=0;j<4;j++)for(let i=0;i<4;i++)for(let k=0;k<4;k++)c[i+4*j]+=a[i+4*k]*b[k+4*j];return c}
function eye(){return add(target,mul([Math.cos(el)*Math.cos(az),Math.sin(el),Math.cos(el)*Math.sin(az)],dist))}
function camera(){let e=eye(),f=norm(sub(target,e)),r=norm(cross(f,[0,1,0])),u=cross(r,f);return{e,r,u,view:[r[0],u[0],-f[0],0,r[1],u[1],-f[1],0,r[2],u[2],-f[2],0,-dot(r,e),-dot(u,e),dot(f,e),1]}}
let pending=false;function queue(){if(!pending){pending=true;requestAnimationFrame(render)}}
function render(){pending=false;let d=Math.min(devicePixelRatio||1,2),w=Math.max(1,Math.round(cv.clientWidth*d)),h=Math.max(1,Math.round(cv.clientHeight*d));if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h}gl.viewport(0,0,w,h);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);let f=1/Math.tan(35*Math.PI/360),near=Math.max(.0001,dist/1000),far=Math.max(5,dist+4*rad),proj=[f*h/w,0,0,0,0,f,0,0,0,0,(far+near)/(near-far),-1,0,0,2*far*near/(near-far),0],c=camera();gl.uniformMatrix4fv(lvp,false,mm(proj,c.view));gl.uniform3fv(le,c.e);for(let o of active){gl.bindVertexArray(o.vao);gl.uniform3fv(lc,o.color);gl.uniform1f(lm,o.metal);gl.drawElements(gl.TRIANGLES,o.count,gl.UNSIGNED_INT,0)}}
function fit(mode){active=objects.filter(o=>mode==='all'||mode==='imu'&&o.name.startsWith('IMU')||mode==='screen'&&(o.name.startsWith('Display')||o.name==='ScreenMount')||mode==='battery'&&o.name.startsWith('Battery')||mode==='deck'&&(['BaseChassis','PowerBusShelf','PowerBoardBay','BusBoardBay'].includes(o.name)||o.name.startsWith('IMU')||o.name.endsWith('ChassisWire'))||mode==='wire'&&['FLCoxa','FLKneeGuideWire','FLCheekWire'].includes(o.name)||mode==='print'&&o.role==='structure'||mode==='leg'&&o.name.startsWith('FL')&&!o.name.endsWith('ChassisWire')||mode==='coxa'&&o.name==='FLCoxa'||mode==='tibia'&&o.name==='FLTibia');let mi=[Infinity,Infinity,Infinity],ma=[-Infinity,-Infinity,-Infinity];active.forEach(o=>{for(let i=0;i<3;i++){mi[i]=Math.min(mi[i],o.min[i]);ma[i]=Math.max(ma[i],o.max[i])}});target=mul(add(mi,ma),.5);rad=.5*Math.sqrt(dot(sub(ma,mi),sub(ma,mi)));dist=rad*3.65*Math.max(1,cv.clientHeight/cv.clientWidth);az=.64;el=mode==='coxa'?-.37:.49;if(mode==='tibia')az=-.70;
document.getElementById('info').textContent=active.length+' chi tiết hiển thị · '+sub(ma,mi).map(v=>Math.round(v*1000)).join(' × ')+' mm (hệ CAD, Y hướng lên) · mô hình tĩnh';queue()}
const mode=document.getElementById('mode');mode.onchange=()=>fit(mode.value);
for(let [id,a,e] of [['iso',.64,.49],['front',0,0],['top',0,1.565],['side',Math.PI/2,0],['under',.64,-1.565]])document.getElementById(id).onclick=()=>{az=a;el=e;queue()};
function zoom(f){dist=Math.min(rad*18,Math.max(rad*.7,dist*f));queue()}
document.getElementById('plus').onclick=()=>zoom(.8);document.getElementById('minus').onclick=()=>zoom(1.25);
cv.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(e.deltaY*.001))},{passive:false});
let ps=new Map(),last=0;const separation=()=>{let [a,b]=ps.values();return Math.hypot(a.x-b.x,a.y-b.y)};
cv.addEventListener('pointerdown',e=>{cv.setPointerCapture(e.pointerId);ps.set(e.pointerId,{x:e.clientX,y:e.clientY});if(ps.size===2)last=separation()});
cv.addEventListener('pointermove',e=>{let p=ps.get(e.pointerId);if(!p)return;let dx=e.clientX-p.x,dy=e.clientY-p.y;ps.set(e.pointerId,{x:e.clientX,y:e.clientY});if(ps.size===2){let curr=separation();if(last>0&&curr>0)zoom(last/curr);last=curr;return}if(e.shiftKey||(e.buttons&2)){let c=camera(),s=dist*.0015;target=add(target,add(mul(c.r,-dx*s),mul(c.u,dy*s)))}else{az-=dx*.007;el=Math.max(-1.565,Math.min(1.565,el+dy*.007))}queue()});
for(let t of ['pointerup','pointercancel','lostpointercapture'])cv.addEventListener(t,e=>{ps.delete(e.pointerId);last=0});cv.addEventListener('contextmenu',e=>e.preventDefault());new ResizeObserver(queue).observe(cv);fit('all');
</script></html>'''
(H/'SpiderMech_V7_3D.html').write_text(page.replace('__GLB__',base64.b64encode(glb.read_bytes()).decode()))
print('Offline viewer generated')
