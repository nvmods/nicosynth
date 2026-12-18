// Test the actual presets in the UI against the actual DSP (no audio files).
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const root=path.join(__dirname,'..'),read=name=>fs.readFileSync(path.join(root,name),'utf8');
const ui=vm.createContext({});
vm.runInContext(read('app.js').replace(/\binit\(\);\s*$/,'')+'\nglobalThis.presets={PRESETS,DEFAULTS};',ui);
const {PRESETS,DEFAULTS}=ui.presets;
global.sampleRate=48000;
global.AudioWorkletProcessor=class{constructor(){this.port={postMessage(){}}}};
let P;global.registerProcessor=(_,c)=>P=c;
vm.runInThisContext(read('synth-worklet.js'));
const names=['Clavier · électro vintage — basse mono','Clavier · électro vintage — chorus stéréo (exp.)'];
function load(name,modelOverride=null,hpOverride=null){
  const pr=PRESETS[name];assert(pr,name);assert(pr.keyboardOnly);assert(!pr.para);assert(pr.modes.every(n=>n===0));
  const p=new P();const model=modelOverride??pr.model;
  const switches={...pr.switches};if(hpOverride!==null)switches['FX:Chorus HP (exp.)']=hpOverride;
  const params={...DEFAULTS,...pr.params};
  if(model==='strict')Object.assign(params,{FilterDryWet:1,ChorusSend:.4,DelaySend:.5});
  p.message({type:'params',values:params});p.message({type:'switches',values:switches});
  p.message({type:'routes',values:pr.routes});p.message({type:'stepModes',values:pr.modes});
  p.message({type:'model',value:model});p.message({type:'running',value:false});p.message({type:'para',value:false});
  p.message({type:'keyboard',values:{active:true,gate:true,freq:55,velocity:1,expressive:true}});
  return p;
}
function render(p,blocks){
  const l=new Float32Array(blocks*128),r=new Float32Array(blocks*128);
  for(let i=0;i<blocks;i++){const a=l.subarray(i*128,(i+1)*128),b=r.subarray(i*128,(i+1)*128);p.process([],[[a,b]]);}
  assert(l.every(Number.isFinite)&&r.every(Number.isFinite));return {l,r};
}
const rms=a=>Math.sqrt(a.reduce((s,x)=>s+x*x,0)/a.length);
function amplitude(l,r,f,side=false){
  let x=0,y=0,w=0;const k=2*Math.PI*f/48000;
  for(let i=0;i<l.length;i++){const win=.5-.5*Math.cos(2*Math.PI*i/(l.length-1)),v=(l[i]+(side?-r[i]:r[i]))*.5*win;x+=v*Math.cos(k*i);y+=v*Math.sin(k*i);w+=win;}
  return 2*Math.hypot(x,y)/w;
}
// Integrate a band around the note (including chorus modulation sidebands).
function bandAmplitude(l,r,lo,hi,side=false){
  const n=l.length,x=new Float64Array(n);
  for(let i=0;i<n;i++)x[i]=(l[i]+(side?-r[i]:r[i]))*.5*(.5-.5*Math.cos(2*Math.PI*i/(n-1)));
  let sum=0;
  for(let f=lo;f<=hi;f+=.5){
    const c=2*Math.cos(2*Math.PI*f/48000);
    let z1=0,z2=0;
    for(const v of x){const z=v+c*z1-z2;z2=z1;z1=z;}
    sum+=Math.max(0,z1*z1+z2*z2-c*z1*z2);
  }
  return Math.sqrt(sum)*4/n;
}
const db=(a,b)=>20*Math.log10(Math.max(a,1e-12)/Math.max(b,1e-12));
const summary={};
for(const name of names){
  const p=load(name);
  render(p,500);const {l,r}=render(p,1500);
  assert(Math.abs(p.o1.freq-110)<.01);assert(Math.abs(p.o2.freq-55)<.01);
  const a=amplitude(l,r,55),b=amplitude(l,r,110),ratio=db(b,a),sideLow=db(bandAmplitude(l,r,48,62,true),bandAmplitude(l,r,48,62));
  const partials=Array.from({length:8},(_,i)=>+db(amplitude(l,r,55*(i+1)),a).toFixed(1));
  assert(Math.abs(ratio)<5,'octave stack balance');
  assert(rms(l)>.01&&l.every(v=>Math.abs(v)<.8),'audible and headroom');
  if(p.model==='strict')assert.deepEqual(l,r);
  else {assert(l.some((v,i)=>v!==r[i]),'stereo chorus');assert(sideLow< -25,'low fundamental stays centred');}
  p.message({type:'keyboard',values:{gate:false}});render(p,1500);const tail=render(p,128);assert(rms(tail.l)<.001,'release');
  summary[name]={fundamentalHz:55,octaveHz:110,octaveDb:+ratio.toFixed(1),sideBassBandDb:p.model==='strict'?'mono':+sideLow.toFixed(1),harmonicsDb:partials,rms:+rms(l).toFixed(4)};
}
const hp=load(names[1],null,true),noHp=load(names[1],null,false);
render(hp,500);render(noHp,500);
const a=render(hp,1500),b=render(noHp,1500);
const reduction=db(bandAmplitude(a.l,a.r,48,62,true),bandAmplitude(b.l,b.r,48,62,true));assert(reduction< -12,'HP should reduce lateral fundamental');
const strictA=load(names[1],'strict',true),strictB=load(names[1],'strict',false);
assert.deepEqual(render(strictA,300),render(strictB,300),'HP must be inert in strict RC4');
console.log(JSON.stringify({summary,sideReductionDb:+reduction.toFixed(1)},null,2));
console.log('PASS 2 timbres clavier, hauteurs, spectre, stéréo, grave centré, release, option inerte en RC4.');
