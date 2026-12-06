// Run actual firmware render() on host, then compare against browser worklet.
const fs=require('fs'),vm=require('vm'),path=require('path'),os=require('os'),cp=require('child_process'),assert=require('assert');
const root=path.resolve(__dirname,'../..'),fw=path.join(root,'firmware/main');
let P,S,D,T,ST,DT;
global.sampleRate=48000; global.AudioWorkletProcessor=class{constructor(){this.port={postMessage(){}}}};global.registerProcessor=(_,c)=>P=c;
vm.runInThisContext(fs.readFileSync(path.join(root,'jumeau_numerique/synth-worklet.js'),'utf8')+'\nglobal.maps={SOURCE,DEST,SOURCE_TYPES,DEST_TYPES,DEFAULT_PARAMS,cvInput,cvOutput,compatibleRoute};');
({SOURCE:S,DEST:D,SOURCE_TYPES:ST,DEST_TYPES:DT,DEFAULT_PARAMS:T}=global.maps);
const paramNames=fs.readFileSync(path.join(fw,'parameters.h'),'utf8').match(/enum class Param[^\{]*\{([\s\S]*?)\bCount\b/)[1].split(',').map(s=>s.trim()).filter(Boolean);
assert.equal(paramNames.length,Object.keys(T).length);for(const n of paramNames)assert(n in T,n);
const switchLines=fs.readFileSync(path.join(root,'csv/switches.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(l=>l.split(';'));
const switches=Object.fromEntries(switchLines.map(r=>[r[2]+':'+r[4],[+r[0],+r[3]]]));
const sourceLines=fs.readFileSync(path.join(root,'csv/source_ids.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(l=>l.split(';'));
const destLines=fs.readFileSync(path.join(root,'csv/patch_destinations.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(l=>l.split(';'));
for(const r of sourceLines){assert.equal(S[r[1]],+r[0]);assert.equal(ST[r[1]],r[4]);}
for(const r of destLines){assert.equal(D[r[1]],+r[0]);assert.equal(DT[r[1]],r[4]);}
const bindings=[...fs.readFileSync(path.join(fw,'patch_matrix.cpp'),'utf8').matchAll(/\{patch::DestinationId::(\w+),patch::AcceptedType::(\w+)\}/g)];assert.equal(bindings.length,57);for(const [,d,t] of bindings)assert.equal(DT[d],t);
const patchTypes=fs.readFileSync(path.join(fw,'patch_types.cpp'),'utf8');let matches=[];for(const line of patchTypes.split('\n')){let m=line.match(/case SourceId::(\w+):/);if(m)matches.push(m[1]);m=line.match(/return SignalType::(\w+);/);if(m){for(const k of matches)if(k!=='None')assert.equal(ST[k],m[1]);matches=[];}}
const modes=[1,1,0,2,1,0,3,1,0,0,0,0,0,0,0,0];
const base={...T,Vco1Glide:0,NoiseLevel:0,DelayMix:0,ChorusAmount:0};
const scenarios=[
 {name:'VCO/VCF/VCA',params:base,n:4096},
 {name:'FM/PWM/VCF patché',params:{...base,Vco1Fm:.3},routes:{Vco1FmMod:'Vco2Saw',Vco1PwmMod:'Lfo1',VcfCutoffMod:'Lfo2'},n:4096},
 {name:'Paraphonie',params:base,para:true,n:4096},
 {name:'CV in/out',params:{...base,CvInRawA:.85,CvInRawB:.15,CvInGainA:.5,CvInGainB:.8,CvOutOffsetC:.8},sw:{'CV I/O:In B att':true,'CV I/O:Quantize':true,'CV I/O:D uni/bi':true},routes:{CvOutSrcA:'CvInA',CvOutSrcB:'CvInB',CvOutSrcD:'CvInB'},n:4096},
 {name:'FX double mono',params:{...base,DelayMix:.4,DelayTime:.01,ChorusAmount:.3},sw:{'FX:Ping':true},n:8192},
 {name:'DRUM/RHYTHM',params:{...base,Tempo:1,MixVco1Level:0,MixVco2Level:0,FilterDryWet:0,VcaCvAmount:0,VcaOffset:1},sw:{'RHYTHM:Run':true,'DRUM:Kick 909':true,'DRUM:Accent':true,'DRUM:Mute S':true,'DRUM:Mute H':true,'RHYTHM:Mute P':true},n:8192},
 {name:'SEQ tempo',params:{...base,Tempo:1},n:8192},
 {name:'Clavier RC4 La4',params:base,manual:[69,.25],n:8192},
 {name:'Clavier RC4 Do3 + PARA séquenceur',params:base,manual:[48,.8],para:true,n:8192},
];
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'patchcore-compare-'));try{
 const exe=path.join(dir,'reference');cp.execFileSync('bash',[path.join(__dirname,'build_reference.sh'),exe],{stdio:'inherit'});
 for(const c of scenarios){const p=new P();p.message({type:'params',values:c.params});p.message({type:'switches',values:c.sw||{}});p.message({type:'routes',values:c.routes||{}});p.message({type:'stepModes',values:modes});p.message({type:'para',value:!!c.para});if(c.manual)p.message({type:'keyboard',values:{active:true,gate:true,freq:440*Math.pow(2,(c.manual[0]-69)/12),velocity:c.manual[1],expressive:false}});
 let input=paramNames.map((k,i)=>`p ${i} ${c.params[k]}`).join('\n')+'\n';const bits=Array(16).fill(255);
 for(const k of Object.keys(c.sw||{})){const x=switches[k];assert(x,k);if(c.sw[k])bits[x[0]]&=~(1<<x[1]);}bits.forEach((v,i)=>input+=`s ${i} ${v}\n`);
 for(const [d,s] of Object.entries(c.routes||{}))input+=`r ${D[d]} ${S[s]}\n`;modes.forEach((m,i)=>input+=`m ${i} ${m}\n`);if(c.para)input+='para\n';if(c.manual)input+=`manual ${c.manual[0]} ${c.manual[1]}\n`;input+=`n ${c.n}\n`;
 const pcm=path.join(dir,'out.pcm');const cv=cp.execFileSync(exe,[pcm],{input,encoding:'utf8'}).trim().split(/\s+/).map(Number);const ref=fs.readFileSync(pcm);assert.equal(ref.length,c.n*4);
 let se=0,energy=0,ej=0,dot=0,max=0;for(let off=0;off<c.n;off+=64){const l=new Float32Array(64),r=new Float32Array(64);p.process([],[[l,r]]);for(let i=0;i<64;i++){const x=ref.readInt16LE((off+i)*4)/32767,y=l[i];assert(Number.isFinite(y));assert.equal(l[i],r[i]);assert.equal(ref.readInt16LE((off+i)*4),ref.readInt16LE((off+i)*4+2));se+=(x-y)**2;energy+=x*x;ej+=y*y;dot+=x*y;max=Math.max(max,Math.abs(x-y));}}
 const nr=Math.sqrt(se/Math.max(energy,1e-20)), corr=dot/Math.sqrt(Math.max(energy*ej,1e-20));const cvErr=Math.max(...cv.map((v,i)=>Math.abs(v-p.cvOut[i].normalized)));
 console.log(`${c.name}: NRMSE=${(nr*100).toFixed(3)}% corr=${corr.toFixed(6)} max=${max.toFixed(6)} CVerr=${cvErr.toExponential(2)}`);
 assert(nr<.04,`${c.name}: erreur relative >4%`);assert(cvErr<.002,`${c.name}: CV`);
 }
}finally{fs.rmSync(dir,{recursive:true,force:true})}
console.log('Comparaison RC4 native OK');
