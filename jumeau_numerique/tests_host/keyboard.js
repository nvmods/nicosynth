// Run with Node; test MIDI byte decoding, note state, and actual DSP audio.
const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm'),path=require('path');
const {Keyboard,hz}=require('../midi-core.js');
let s;const k=new Keyboard(v=>s=v);let count=0;
function test(name,fn){fn();count++;console.log('PASS '+name);}
const msg=(...a)=>k.message(Uint8Array.from(a));
test('inactive / channel filter',()=>{k.reset();msg(0x90,69,100);assert(!s.gate);k.setActive(true);k.setChannel(2);msg(0x90,69,100);assert(!s.gate);msg(0x92,69,100);assert(s.gate);assert.equal(s.freq,440);k.setChannel(-1);assert(!s.gate);});
test('last-note priority and legato fallback',()=>{msg(0x90,60,90);msg(0x90,67,110);assert.equal(s.note,67);msg(0x80,67,0);assert.equal(s.note,60);assert(s.gate);msg(0x90,60,0);assert(!s.gate);assert.equal(s.freq,hz(60));});
test('RC4 note/gate ignores expressive events',()=>{msg(0x90,69,10);msg(0xe0,127,127);msg(0xb0,1,127);msg(0xb0,64,127);assert.equal(s.freq,440);assert.equal(s.mod,0);msg(0x80,69,0);assert(!s.gate);});
test('expressive pitch bend, velocity, modulation',()=>{k.setExpressive(true);msg(0x90,69,64);assert.equal(s.velocity,64/127);msg(0xe0,127,127);assert.equal(s.freq,hz(71));msg(0xe0,0,0);assert.equal(s.freq,hz(67));msg(0xe0,0,64);assert.equal(s.freq,440);msg(0xb0,1,127);assert.equal(s.mod,1);});
test('sustain release, re-strike and channel independence',()=>{k.reset();msg(0x90,60,80);msg(0xb0,64,127);msg(0x80,60,0);assert(s.gate);msg(0x90,60,90);msg(0xb0,64,0);assert(s.gate);msg(0x80,60,0);assert(!s.gate);msg(0x91,60,70);msg(0xb0,64,127);msg(0x81,60,0);assert(!s.gate);});
test('CC123, reset controllers, panic, virtual and PC independence',()=>{k.reset();msg(0x90,60,90);k.on(60,100,0,'pc');msg(0xb0,123,0);assert(s.gate);k.releaseSource('pc');assert(!s.gate);msg(0x90,65,90);msg(0xb0,64,127);msg(0x80,65,0);msg(0xb0,121,0);assert(!s.gate);k.on(62,100,0,'virtual:1');k.reset();assert(!s.gate);k.setActive(false);assert(!s.active);});
global.sampleRate=48000;global.AudioWorkletProcessor=class{constructor(){this.port={postMessage(){}}}};let P;global.registerProcessor=(_,c)=>P=c;vm.runInThisContext(fs.readFileSync(path.join(__dirname,'../synth-worklet.js'),'utf8'));
const create=()=>{const p=new P();p.message({type:'running',value:false});p.message({type:'params',values:{Vco1Glide:0,NoiseLevel:0,DelayMix:0,ChorusAmount:0,VcaR:.01,VcaS:.8,VelToVca:1,VelToVcf:0,Lfo1ToPitch:0,Lfo2ToPitch:0}});return p;};
function render(p,blocks=200){let sum=0;for(let i=0;i<blocks;i++){const l=new Float32Array(128),r=new Float32Array(128);p.process([],[[l,r]]);assert(l.every(Number.isFinite));assert.deepEqual(l,r);for(const n of l)sum+=n*n;}return Math.sqrt(sum/(blocks*128));}
const event=(p,v)=>p.message({type:'keyboard',values:v});
test('strict keyboard PCM equals manual RC4 path exactly',()=>{const a=create(),b=create();a.message({type:'manual',values:{active:true,gate:true,freq:440,velocity:.1}});event(b,{active:true,gate:true,freq:440,velocity:.1,expressive:false});for(let i=0;i<200;i++){const x=[new Float32Array(128),new Float32Array(128)],y=[new Float32Array(128),new Float32Array(128)];a.process([], [x]);b.process([], [y]);assert.deepEqual(x,y);}assert.equal(a.o1.freq,b.o1.freq);assert(a.o1.freq>430&&a.o1.freq<450);});
test('note produces audio and releases, no sequencer fallback',()=>{const p=create();event(p,{active:true,gate:true,freq:440});assert(render(p)>0.01);event(p,{gate:false});render(p,400);assert(p.ampEnv.idle());assert(render(p,100)<.001);});
test('expression changes actual DSP output, not merely UI',()=>{const a=create(),b=create();event(a,{active:true,gate:true,freq:440,velocity:1,expressive:true});event(b,{active:true,gate:true,freq:440,velocity:.1,expressive:true});assert(render(a)>render(b)*4);event(a,{freq:hz(71)});render(a,100);assert(Math.abs(a.o1.freq-hz(71))<.1);});
test('return to sequencer',()=>{const p=create();event(p,{active:true,gate:true,freq:440});render(p,10);event(p,{active:false,gate:false});p.message({type:'running',value:true});assert(render(p,400)>0.01);});
console.log(`${count} tests MIDI + DSP OK`);
