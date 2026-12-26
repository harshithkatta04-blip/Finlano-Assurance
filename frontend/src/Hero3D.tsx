import {useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {Pause,Play} from 'lucide-react';
function drawLogo(ctx:CanvasRenderingContext2D,x:number,y:number,s:number,color='#5147d8'){
 const polys=[[[4,5],[42,5],[30,17],[16,17],[16,42],[4,42]],[[19,22],[37,22],[26,33],[19,33]]];
 ctx.save();ctx.translate(x,y);ctx.scale(s/48,s/48);ctx.fillStyle=color;
 for(const poly of polys){ctx.beginPath();poly.forEach(([a,b],j)=>j?ctx.lineTo(a,b):ctx.moveTo(a,b));ctx.closePath();ctx.fill()}ctx.restore()

}
function texture(type:'device'|'evidence'|'review'|'brand'){
 const canvas=document.createElement('canvas');const phone=type==='device';canvas.width=phone?600:680;canvas.height=phone?1200:320;const c=canvas.getContext('2d')!;const w=canvas.width,h=canvas.height;
 function round(x:number,y:number,ww:number,hh:number,r:number,fill:string){c.beginPath();c.roundRect(x,y,ww,hh,r);c.fillStyle=fill;c.fill()}
 function text(t:string,x:number,y:number,size:number,color:string,weight='600'){c.fillStyle=color;c.font=weight+' '+size+'px Arial, sans-serif';c.fillText(t,x,y)}
 if(phone){
   const g=c.createLinearGradient(0,0,w,h);g.addColorStop(0,'#f8f9ff');g.addColorStop(.55,'#efedff');g.addColorStop(1,'#d8e4ff');c.beginPath();c.roundRect(0,0,w,h,60);c.fillStyle=g;c.fill();c.save();c.beginPath();c.roundRect(0,0,w,h,60);c.clip();
   round(255,25,90,15,10,'#1a213b');drawLogo(c,42,99,55);text('finlano.',112,145,49,'#141a35','700');text('ASSURANCE',115,177,16,'#5d6395','700');
   text('Control overview',42,255,42,'#181d38','700');text('Illustrative audit workspace',42,296,23,'#616987','400');
   round(36,335,528,240,28,'#171e41');text('Evidence integrity',64,385,25,'#aeb9ee');text('Traceable.',64,461,52,'#fff','700');text('Accountable.',64,509,30,'#b4c7ff','500');
   c.strokeStyle='#5965c7';c.lineWidth=6;c.beginPath();c.moveTo(66,540);c.lineTo(166,540);c.lineTo(204,518);c.lineTo(270,531);c.lineTo(340,510);c.lineTo(408,535);c.lineTo(532,535);c.stroke();
   round(36,606,528,158,22,'#ffffff');round(58,630,58,58,14,'#e5e7ff');text('✓',72,673,37,'#5856df','700');text('Scope authorized',137,659,29,'#242a4b','700');text('Ready for independent testing',137,698,20,'#727a97','400');
   round(36,784,528,158,22,'#ffffff');round(58,810,58,58,14,'#fdf0dd');text('↗',72,854,36,'#ad6c19','700');text('Report review',137,837,29,'#242a4b','700');text('Human decision required',137,876,20,'#727a97','400');
   round(36,963,528,104,24,'#5147d8');text('Evidence workspace',92,1028,30,'#ffffff','700');round(215,1157,170,10,5,'#6e7691');c.restore();
 }else{
   round(0,0,w,h,35,type==='brand'?'#5147d8':'#f9faff');
   if(type==='brand'){drawLogo(c,45,64,120,'#ffffff');text('finlano.',195,155,92,'#fff','700');text('GLOBAL PAYMENTS',202,212,23,'#dbe1ff','600')}
   else{const isE=type==='evidence';round(30,34,80,80,19,isE?'#e4eaff':'#fff0dc');text(isE?'✓':'↗',49,91,49,isE?'#525fe0':'#bd812a','700');text(isE?'Evidence record':'Independent review',130,83,36,'#232a4a','700');text(isE?'Traceable to source':'Human-controlled gate',130,126,24,'#69728f','400');round(32,166,616,3,1,'#e2e5f0');text(isE?'Source linked':'Decision required',34,232,29,'#424c73');round(475,196,170,60,30,isE?'#e9f6ef':'#fff0d7');text(isE?'Verified':'Pending',500,235,23,isE?'#20734e':'#9d6b1d','700')}
 }const t=new THREE.CanvasTexture(canvas);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;return t
}
export default function Hero3D({compact=false}:{compact?:boolean}){
 const el=useRef<HTMLDivElement>(null),enabled=useRef(true),[playing,setPlaying]=useState(()=>!matchMedia('(prefers-reduced-motion: reduce)').matches),[ready,setReady]=useState(false);
 useEffect(()=>{enabled.current=playing},[playing]);
 useEffect(()=>{
  const host=el.current;if(!host)return;let renderer:THREE.WebGLRenderer;try{renderer=new THREE.WebGLRenderer({alpha:true,antialias:true,powerPreference:'low-power'})}catch{return}
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));renderer.setClearColor(0,0);renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.2;host.appendChild(renderer.domElement);
  const scene=new THREE.Scene(),camera=new THREE.OrthographicCamera(-3.8,3.8,3.4,-3.4,.01,100);camera.position.set(0,.08,12);camera.lookAt(0,0,0);
  scene.add(new THREE.HemisphereLight(0xdce8ff,0x171733,3));const key=new THREE.DirectionalLight(0xffffff,4);key.position.set(-3,5,7);scene.add(key);const rim=new THREE.PointLight(0x7f85ff,90,18);rim.position.set(4,1,3);scene.add(rim);
  const rig=new THREE.Group();scene.add(rig);const phone=new THREE.Group();rig.add(phone);phone.position.set(.1,-.02,.2);phone.rotation.set(.10,-.23,-.23);
  const frame=new THREE.Mesh(new RoundedBoxGeometry(2.35,4.7,.20,6,.22),new THREE.MeshPhysicalMaterial({color:0x586387,metalness:.8,roughness:.25,clearcoat:1}));phone.add(frame);
  const inner=new THREE.Mesh(new RoundedBoxGeometry(2.23,4.58,.12,5,.18),new THREE.MeshPhysicalMaterial({color:0x12172e,metalness:.35,roughness:.3}));inner.position.z=.095;phone.add(inner);
  const deviceTex=texture('device'),screen=new THREE.Mesh(new THREE.PlaneGeometry(2.12,4.44),new THREE.MeshBasicMaterial({map:deviceTex,transparent:true,toneMapped:false}));screen.position.z=.163;phone.add(screen);
  // Generic unbranded device controls.
  const buttonMat=new THREE.MeshStandardMaterial({color:0x9ca6d0,metalness:.7,roughness:.3});const side=new THREE.Mesh(new RoundedBoxGeometry(.045,.52,.10,3,.02),buttonMat);side.position.set(1.18,.83,0);phone.add(side);for(let i=0;i<2;i++){const v=new THREE.Mesh(new RoundedBoxGeometry(.045,.32,.1,3,.02),buttonMat);v.position.set(-1.18,.72-i*.45,0);phone.add(v)}
  const cardData=[{type:'brand' as const,x:-1.48,y:.9,z:-.4,rot:.11,w:2.30,h:1.08},{type:'evidence' as const,x:1.43,y:1.38,z:.9,rot:.10,w:2.08,h:.98},{type:'review' as const,x:-1.37,y:-1.35,z:1.0,rot:-.06,w:2.25,h:1.06}];
  const cards=cardData.map(d=>{const g=new THREE.Group();g.position.set(d.x,d.y,d.z);g.rotation.set(.06,-.12,d.rot);rig.add(g);const mesh=new THREE.Mesh(new RoundedBoxGeometry(d.w,d.h,.075,4,.12),new THREE.MeshPhysicalMaterial({color:d.type==='brand'?0x605ae6:0xcbd2ee,metalness:.35,roughness:.25}));g.add(mesh);const tex=texture(d.type);const face=new THREE.Mesh(new THREE.PlaneGeometry(d.w-.035,d.h-.035),new THREE.MeshBasicMaterial({map:tex,transparent:true,toneMapped:false}));face.position.z=.047;g.add(face);return {g,d,tex}});
  const orbitmat=new THREE.MeshStandardMaterial({color:0xb0baff,emissive:0x565ce6,emissiveIntensity:.25,metalness:.65,roughness:.3});
  for(let i=0;i<2;i++){const ring=new THREE.Mesh(new THREE.TorusGeometry(2.61+i*.32,.012,8,96),orbitmat);ring.rotation.set(.5+i*.7,-.36+i*.64,.5);ring.position.z=-1.3;rig.add(ring)}
  let visible=true,rx=0,ry=0;const move=(e:PointerEvent)=>{const box=host.getBoundingClientRect();ry=(e.clientX-box.left-box.width/2)/box.width*.28;rx=-(e.clientY-box.top-box.height/2)/box.height*.18},leave=()=>{rx=ry=0};host.addEventListener('pointermove',move);host.addEventListener('pointerleave',leave);
  const resize=()=>{const w=host.clientWidth,h=host.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);const aspect=w/h,half=aspect<.78?4.4:3.25;camera.left=-half*aspect;camera.right=half*aspect;camera.top=half;camera.bottom=-half;camera.updateProjectionMatrix();renderer.render(scene,camera)};
  const ro=new ResizeObserver(resize);ro.observe(host);resize();setReady(true);const io=new IntersectionObserver(e=>visible=e[0].isIntersecting);io.observe(host);
  let frameId=0,t=0,last=performance.now();function tick(time:number){const dt=Math.min(.05,(time-last)/1000);last=time;if(visible&&!document.hidden&&enabled.current){t+=dt;phone.position.y=Math.sin(t*.85)*.10;rig.rotation.x+=(rx-rig.rotation.x)*.055;rig.rotation.y+=(ry-rig.rotation.y)*.055;phone.rotation.z=-.23+Math.sin(t*.65)*.035;cards.forEach(({g,d},i)=>{g.position.y=d.y+Math.sin(t*.95+i*1.9)*.085;g.rotation.z=d.rot+Math.sin(t*.6+i)*.028});renderer.render(scene,camera)}frameId=requestAnimationFrame(tick)}frameId=requestAnimationFrame(tick);
  return()=>{cancelAnimationFrame(frameId);ro.disconnect();io.disconnect();host.removeEventListener('pointermove',move);host.removeEventListener('pointerleave',leave);deviceTex.dispose();cards.forEach(c=>c.tex.dispose());scene.traverse(o=>{if(o instanceof THREE.Mesh){o.geometry.dispose();(Array.isArray(o.material)?o.material:[o.material]).forEach(m=>m.dispose())}});renderer.dispose();renderer.domElement.remove()}
 },[]);
 return <div className={'scene-wrapper device-scene '+(compact?'compact':'')}><div className={'scene-fallback device-fallback '+(ready?'rendered':'')} aria-hidden="true"><div className="fallback-phone"><b>finlano.</b><small>ASSURANCE</small><i/><i/><i/></div></div><div className="scene-canvas" ref={el} aria-hidden="true"/><button className="scene-control" type="button" aria-label={playing?'Pause animation':'Play animation'} title={playing?'Pause animation':'Play animation'} onClick={()=>setPlaying(x=>!x)}>{playing?<Pause size={15}/>:<Play size={15}/>}</button></div>
}
