// Cross-check UI, firmware, physical patch layout and strict-mode semantics.
const fs=require('fs'),vm=require('vm'),path=require('path'),assert=require('assert');
const root=path.resolve(__dirname,'../..'),read=f=>fs.readFileSync(path.join(root,f),'utf8');
const lines=f=>read(f).trim().split(/\r?\n/).slice(1).map(l=>l.split(';'));
let P;global.sampleRate=48000;global.AudioWorkletProcessor=class{constructor(){this.port={postMessage(){}}}};global.registerProcessor=(_,c)=>P=c;
vm.runInThisContext(read('jumeau_numerique/synth-worklet.js')+'\nglobal.contract={SOURCE,DEST,SOURCE_TYPES,DEST_TYPES,cvInput,cvOutput,compatibleRoute};');
const {SOURCE,DEST,SOURCE_TYPES,DEST_TYPES,cvInput,cvOutput,compatibleRoute}=global.contract;
const ui=vm.createContext({});vm.runInContext(read('jumeau_numerique/app.js').replace(/\binit\(\);\s*$/,'')+'\nglobalThis.uiContract={modules,sourceMeta,destMeta,DEFAULTS,state,hardwareParam};',ui);
const u=ui.uiContract;assert.equal(u.state.model,'strict');
const sources=lines('csv/source_ids.csv'),destinations=lines('csv/patch_destinations.csv');assert.equal(Object.keys(u.sourceMeta).length,36);assert.equal(Object.keys(u.destMeta).length,57);
for(const r of sources){assert.equal(u.sourceMeta[r[1]].id,+r[0]);assert.equal(u.sourceMeta[r[1]].type,r[4]);assert.equal(u.sourceMeta[r[1]].module,r[2]);}
for(const r of destinations){assert.equal(u.destMeta[r[1]].accepted,r[4]);assert.equal(u.destMeta[r[1]].module,r[2]);}
const controls=lines('csv/controls.csv'),switches=lines('csv/switches.csv');
for(const r of controls){assert(u.modules.find(m=>m.name===r[2]).controls.some(c=>c[1]===r[5]),r.join(' '));}
for(const r of switches){if(r[2]==='SEQ A'||r[2]==='SEQ B')continue;assert(u.modules.find(m=>m.name===r[2]).switches.includes(r[4]),r.join(' '));}
const layout=read('firmware/main/patch_layout_rc4.h');const srcBits=layout.match(/source_bits\s*=\s*\{([^}]+)\}/)[1].split(',').map(Number),dstBits=layout.match(/dest_bits\s*=\s*\{([^}]+)\}/)[1].split(',').map(Number);
for(const r of lines('docs/PATCH_MAPPING_RC4.csv')){const a=r[0]==='Source'?srcBits:dstBits;assert.equal(a[+r[1]],+r[2]*8+(+r[3]));}
assert.equal(new Set(srcBits).size,36);assert.equal(new Set(dstBits).size,57);
let p=new P();assert.equal(p.model,'strict');let combinations=0;
for(const [d,dt] of Object.entries(DEST_TYPES))for(const [s,st] of Object.entries(SOURCE_TYPES)){const expected=dt===st||dt==='AnySignal'||(dt==='GateOrAudio'&&['Gate','Audio'].includes(st));assert.equal(compatibleRoute(d,s),expected);p.message({type:'route',dest:d,source:s});assert.equal(p.routes[DEST[d]],expected?SOURCE[s]:0);combinations++;}
p.message({type:'routes',values:{DrumKickTrig:'Vco1Saw',VcfCutoffMod:'Lfo1',Bogus:'Lfo1'}});assert.equal(p.routes[DEST.DrumKickTrig],0);assert.equal(p.routes[DEST.VcfCutoffMod],SOURCE.Lfo1);
assert.equal(cvOutput(-1,.5,false).volts,-5);assert.equal(cvOutput(0,.5,false).volts,0);assert.equal(cvOutput(1,.5,false).volts,5);assert.equal(cvOutput(-1,.5,true).code,2000);assert(Math.abs(cvInput(.15/3.3,.5,false,false)+1)<1e-8);assert(Math.abs(cvInput(3.15/3.3,.5,true,false)-.5)<1e-8);
assert.equal(cvInput(.5,.5,false,true),0);assert(Math.abs(u.hardwareParam('CvInRawA',1)-3.15/3.3)<1/4095);assert.equal(u.hardwareParam('DelaySend',1),.5);
function render(p,n=4096){let out=[];for(let i=0;i<n;i+=64){const l=new Float32Array(64),r=new Float32Array(64);p.process([],[[l,r]]);assert(l.every(Number.isFinite));assert.deepEqual(l,r);out.push(...l);}return out;}
let a=new P(),b=new P();b.message({type:'switches',values:{'VCF:3 poles':true,'VCF:Analog':true,'FX:Ping':true,'FX:Sync':true,'MIX:Noise Col':true,'MIX:Ext Gain':true,'RANDOM:Loop':true,'ENV:Retrig':true}});b.message({type:'params',values:{RndRate:1,Vco1Sync:1}});b.message({type:'routes',values:{SeqLenCv:'Lfo1',SeqSlideCv:'Lfo2'}});assert.deepEqual(render(a),render(b));
p=new P();p.message({type:'switches',values:{'LOOPER:Piste 3':true}});p.message({type:'routes',values:{LoopRecTrig:'SeqGate'}});render(p,1024);assert.deepEqual(p.loopLast,{track:3,command:'Rec'});
p=new P();p.message({type:'routes',values:{CvOutSrcA:'CvInD'}});p.message({type:'params',values:{CvInRawD:.85}});render(p,64);assert(Math.abs(p.cvOut[0].normalized-.77)<1e-6);
console.log(`Contrat RC4 OK : 36 sources, 57 destinations, ${controls.length} commandes ADC, ${switches.length} contacts, ${combinations} combinaisons de patch, tests CV / commandes inactives / looper.`);
