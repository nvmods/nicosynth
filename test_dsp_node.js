// Tests hors navigateur : stabilité numérique, signal initial, mode strict,
// mode paraphonique et patchs de modulation essentiels.
const fs=require('fs'),vm=require('vm');
global.sampleRate=48000;
global.AudioWorkletProcessor=class{constructor(){this.port={onmessage:null,postMessage(){}}}};
global.registerProcessor=(name,klass)=>global.Processor=klass;
vm.runInThisContext(fs.readFileSync(__dirname+'/synth-worklet.js','utf8'));

function render(processor, blocks=300){
  let energy=0,peak=0,count=0;
  for(let block=0;block<blocks;block++){
    const left=new Float32Array(128),right=new Float32Array(128);
    processor.process([],[[left,right]]);
    for(let i=0;i<left.length;i++){
      if(!Number.isFinite(left[i])||!Number.isFinite(right[i])) throw new Error('Échantillon non fini');
      energy+=left[i]*left[i]+right[i]*right[i];
      peak=Math.max(peak,Math.abs(left[i]),Math.abs(right[i]));count+=2;
    }
  }
  return {rms:Math.sqrt(energy/count),peak};
}
function send(p,msg){p.message(msg)}

const initial=new global.Processor();
const a=render(initial,400);
if(a.rms<1e-4)throw new Error('Le preset initial produit du silence');

const strict=new global.Processor();send(strict,{type:'model',value:'strict'});
const b=render(strict,260);
if(b.rms<1e-4)throw new Error('Le mode strict produit du silence');

const para=new global.Processor();send(para,{type:'para',value:true});send(para,{type:'stepModes',values:Array(16).fill(1)});
send(para,{type:'params',values:{SeqLength:1,MixVco2Level:.55,DelayMix:.25}});
const c=render(para,360);
if(c.rms<1e-4)throw new Error('Le mode paraphonique produit du silence');

const patched=new global.Processor();send(patched,{type:'model',value:'intended'});
send(patched,{type:'routes',values:{VcfCutoffMod:'Lfo1',RndTrigIn:'SeqGate',DelayTimeMod:'SlewOut'}});
send(patched,{type:'switches',values:{'RANDOM:Loop':true,'RANDOM:Quantize':true,'FX:Ping':true,'VCF:24 dB':true}});
const d=render(patched,360);
if(d.rms<1e-4)throw new Error('Le patch modulé produit du silence');

const drumParams={MixVco1Level:0,MixVco2Level:0,NoiseLevel:0,ExtLevel:0,Master:.9,
  VcaGain:1,VcaCvAmount:0,VcaOffset:1,Cutoff:1,FilterDryWet:0,
  EucKickLength:.47,EucKickFill:.25,EucKickRotate:0,
  EucSnareFill:0,EucHatFill:0,EucPercFill:0,DrumKickDrive:.45};
const drumSwitches={'RHYTHM:Run':true,'DRUM:Kick 909':true,'DRUM:Accent':true,
  'DRUM:Mute S':true,'DRUM:Mute H':true,'RHYTHM:Mute P':true};
const drums=new global.Processor();send(drums,{type:'params',values:drumParams});
send(drums,{type:'switches',values:drumSwitches});send(drums,{type:'stepModes',values:Array(16).fill(1)});
const e=render(drums,900);
if(e.rms<1e-4)throw new Error('DRUM + RHYTHM produit du silence');

// Une source patchée mais silencieuse sur Kick doit remplacer le rythme interne,
// pas s'y additionner. Le niveau résiduel doit donc s'effondrer.
const override=new global.Processor();send(override,{type:'params',values:drumParams});
send(override,{type:'switches',values:drumSwitches});send(override,{type:'stepModes',values:Array(16).fill(1)});
send(override,{type:'stepModes',values:Array(16).fill(0)});
send(override,{type:'routes',values:{DrumKickTrig:'SeqGate'}});
const f=render(override,900);
if(f.rms>e.rms*.12)throw new Error('Le trigger externe ne remplace pas RHYTHM');

console.log('DSP OK');
console.log({initial:a,strict:b,paraphonic:c,patched:d,drums:e,externalOverride:f});
