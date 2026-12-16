import * as T from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
const $=x=>document.querySelector(x),stage=$('#stage'),canvas=$('canvas'),scene=new T.Scene(),camera=new T.PerspectiveCamera(32,1,.1,100);
const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,preserveDrawingBuffer:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
const controls=new OrbitControls(camera,canvas);controls.enableDamping=true;controls.enablePan=false;controls.minDistance=2.8;controls.maxDistance=22;controls.maxPolarAngle=Math.PI*.495;
scene.add(new T.HemisphereLight(0xfff9eb,0xb7aa9f,1.85));
const sun=new T.DirectionalLight(0xfff1da,2.25);sun.position.set(-5,9,7);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-5,right:5,top:6,bottom:-5});sun.shadow.normalBias=.012;sun.shadow.bias=-.00015;scene.add(sun);
const floor=new T.Mesh(new T.PlaneGeometry(200,200),new T.ShadowMaterial({opacity:.14}));floor.rotation.x=-Math.PI/2;floor.position.y=-.06;floor.receiveShadow=true;scene.add(floor);
const views={Front:[.03,4.2,10],Corner:[5.5,5,10],Back:[-.03,4.1,-10],Chimney:[-10,4.1,1.0]};
let group,materials={},inputs={},saved={},active='Corner';try{saved=JSON.parse(localStorage.cottagePaint||'{}')||{}}catch{}
function view(n){active=n;const dir=new T.Vector3(...views[n]).sub(new T.Vector3(0,2.23,0)).normalize();controls.target.set(0,2.23,0);camera.position.copy(controls.target).addScaledVector(dir,Math.max(12.4,12.9/camera.aspect));controls.update();document.querySelectorAll('#views button').forEach(b=>b.classList.toggle('on',b.textContent===n))}
for(const n in views){const b=document.createElement('button');b.textContent=n;b.onclick=()=>{clearPart();view(n)};$('#views').append(b)}
function size(){let w=stage.clientWidth,h=stage.clientHeight;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()}size();view('Corner');new ResizeObserver(size).observe(stage);
const schemes={'Ceramic':['e8dfd4','dfd5c8','e6dbcd','efe7dc','ded3c5','faf6ed','e2d8cb','dbd0c2','514941'],'Holly red':['d3bf99','938777','833c3c','f7e6c8','773432','f6f3e9','46614d','a4824b','342e2a'],'Pine green':['abba9f','9f9381','3f6055','efe2c7','8f5744','faf6ec','385546','987951','322e2a'],'Blue dusk':['adc1c7','999199','47566d','f1e6d6','536a7c','f7f4ee','657b70','96826a','32303c']};
const names=['Siding','Stone','Roof','Trim','Door','Snow','Evergreens','Metal','Recesses'];
Object.assign(schemes,{
 'Arcade neon':['1ba7a5','716683','513579','fac747','ed4291','efe6f8','267d73','e78e37','272137'],
 'Mall pastels':['a7d7d0','b9a7b8','a48ebc','f5d1bc','e796ae','fff4ed','82aaa0','ccaa75','453947'],
 '90s holiday':['e4cfaa','a3927d','22554d','f2ddad','8b2c46','f7f0dc','364d3b','b08a47','372b31'],
 'Old & rundown':['a39779','83796d','716356','c8bd9e','757e6b','d3cfbf','62694c','926a50','322e29']
});
const collections={
 'Aurora':['304354','78879b','285166','a2ebca','9363b2','e4f2ff','407d73','b9a1c7','182731'],
 'Gingerbread':['aa633b','906f58','814332','fff0d8','b73342','fff8eb','496947','c59355','482b25'],
 'Midnight manor':['484657','75717a','312d42','bdacb8','703950','dad7e1','475057','9e805a','201d29'],
 'Coastal fog':['b8cdcb','8f9995','56737d','ede6cf','c27458','f0efea','728775','9e896b','364752'],
 'Pumpkin patch':['c78046','9e8873','48453c','e8d2a2','723f32','f3e5d1','637050','aa7748','322e29'],
 'Cherry blossom':['eccad1','ac99a5','846979','fff1e4','a94f6c','fbf2f2','869782','b88f6c','48343e'],
 'Northern lodge':['986949','8f8278','294f51','dec79a','9d4236','f4f1e6','475f4d','a78653','382d26'],
 'Moonlit frost':['8097b2','9096aa','465977','d2d9ed','696293','edf3ff','526978','b5bcd2','252c42']
};
Object.assign(schemes,collections);
let selected=null,flight=null,weather={value:0},buttons={},paletteButtons={},currentPalette='';
try{weather.value=localStorage.cottageWeather==='1'?1:0}catch{}
const focuses={
 Siding:[-.96,1.84,1.48,-.4, .16,1,5.8],Stone:[2.01,1.98,-.09,1,.20,.13,5.9],
 Roof:[0,3.25,-.65,.35,.91,-1,7.6],Trim:[-.63,2.71,1.72,-.18,.22,1,5.5],
 Door:[-.29,1.39,1.84,.12,.10,1,4.4],Snow:[0,3.76,-.73,.36,1,-1,7.1],
 Evergreens:[-2.04,1.52,1.24,-.86,.20,.83,4.9],Metal:[-1.31,1.43,1.69,-.55,.25,1,4.0],Recesses:[1.96,1.44,1.56,.85,.21,.8,4.4]
};
function clearPart(){
 if(selected){materials[selected].emissive.setHex(0);buttons[selected].setAttribute('aria-pressed','false')}
 selected=null;flight=null;$('#focusState').hidden=true;
}
function focus(n){
 clearPart();selected=n;buttons[n].setAttribute('aria-pressed','true');materials[n].emissive.setHex(0x139cc1);
 const [x,y,z,dx,dy,dz,r]=focuses[n],target=new T.Vector3(x,y,z);
 const end=target.clone().addScaledVector(new T.Vector3(dx,dy,dz).normalize(),r*Math.max(1,.89/camera.aspect));
 flight={start:performance.now(),from:camera.position.clone(),aim:controls.target.clone(),target,end};
 $('#views').querySelectorAll('button').forEach(b=>b.classList.remove('on'));$('#focusState').textContent=n+' highlighted';$('#focusState').hidden=false;
}
controls.addEventListener('start',()=>{flight=null});
function paint(n,v){materials[n].color.set(v);inputs[n].value=v;saved[n]=v}
function persist(){try{localStorage.cottagePaint=JSON.stringify(saved);localStorage.cottageWeather=String(weather.value)}catch{}}
function markPalette(label){currentPalette=label;for(const [name,b] of Object.entries(paletteButtons))b.setAttribute('aria-pressed',String(name===label))}
function palette(label){
 clearPart();names.forEach((n,i)=>paint(n,'#'+schemes[label][i]));weather.value=+(label==='Old & rundown');markPalette(label);persist()
}
function addPalette(label){
 const b=document.createElement('button');b.textContent=label;b.className='palette';b.disabled=true;const strip=document.createElement('span');strip.className='chips';
 for(const i of [0,2,3,4]){const chip=document.createElement('i');chip.style.background='#'+schemes[label][i];strip.append(chip)}
 b.append(strip);b.onclick=()=>palette(label);paletteButtons[label]=b;
 const parent=label in collections?'#collection':['Arcade neon','Mall pastels','90s holiday'].includes(label)?'#retro':label==='Old & rundown'?'#aged':'#palettes';$(parent).append(b)
}
for(const label in schemes)addPalette(label);
$('#reset').onclick=()=>palette('Ceramic');
function agedMaterial(mat,n){
 const exterior=({Roof:1,Door:1,Trim:.92,Siding:.86,Metal:.88,Stone:.56,Snow:.19,Evergreens:.4,Recesses:.18})[n];
 mat.onBeforeCompile=s=>{
  s.uniforms.uWear=weather;s.vertexShader='varying vec3 vSurface;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvSurface=position;');
  s.fragmentShader=`varying vec3 vSurface; uniform float uWear;
  float h3(vec3 p){p=fract(p*.3183099+vec3(.11,.21,.33));p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
  float grain(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1)),f.x),f.y),f.z);}
  `+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
  if(uWear>.5){vec3 p=vSurface;float g=grain(p*3.9)*.50+grain(p*11.)*.32+grain(p*32.)*.18;
  float flake=smoothstep(.53,.60,g+grain(p*91.)*.058);
  float runs=grain(p*vec3(14.,1.4,14.))*.67+grain(p*vec3(31.,2.,31.))*.33;
  vec3 weathered=mix(diffuseColor.rgb,vec3(.15,.095,.055),flake*.70);
  weathered*=1.-.50*smoothstep(.45,.76,runs);weathered+=vec3(.037)*smoothstep(.37,.64,grain(p*49.));
  diffuseColor.rgb=mix(diffuseColor.rgb,weathered,${exterior.toFixed(2)});}`);
 };
 mat.customProgramCacheKey=()=>n;
}
const raw=Uint8Array.from(atob($('#model').textContent.trim()),c=>c.charCodeAt(0)).buffer;
new GLTFLoader().parse(raw,'',g=>{
 group=g.scene;scene.add(group);group.traverse(o=>{if(o.isMesh){o.castShadow=o.receiveShadow=true;materials[o.material.name]=o.material;agedMaterial(o.material,o.material.name)}});
 for(const [i,n] of names.entries()){
  const row=document.createElement('div'),b=document.createElement('button'),inp=document.createElement('input');
  b.textContent=n;b.className='part';b.setAttribute('aria-pressed','false');b.onclick=()=>focus(n);buttons[n]=b;inp.type='color';inp.setAttribute('aria-label',n+' paint color');row.append(b,inp);$('#colors').append(row);inputs[n]=inp;
  paint(n,/^#[a-f0-9]{6}$/i.test(saved[n])?saved[n]:'#'+schemes.Ceramic[i]);inp.oninput=()=>{clearPart();paint(n,inp.value);markPalette('');persist()}
 }
 for(const b of Object.values(paletteButtons))b.disabled=false;
 $('#reset').disabled=false;const match=Object.keys(schemes).find(label=>(label==='Old & rundown')===Boolean(weather.value)&&names.every((n,i)=>inputs[n].value==='#'+schemes[label][i]));markPalette(match||'');$('#loading').hidden=true
},e=>{$('#loading').textContent='Could not load model: '+e});
renderer.setAnimationLoop(now=>{
 if(flight){const a=Math.min(1,(now-flight.start)/650),v=a*a*(3-2*a);camera.position.lerpVectors(flight.from,flight.end,v);controls.target.lerpVectors(flight.aim,flight.target,v);if(a===1)flight=null}
 if(selected)materials[selected].emissiveIntensity=.48+.13*Math.sin(now*.003);
 controls.update();renderer.render(scene,camera)
});
$('#ref').onclick=()=>$('#photos').showModal();$('#close').onclick=()=>$('#photos').close();
