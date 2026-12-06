const $ = (s, root=document) => root.querySelector(s);
const $$ = (s, root=document) => [...root.querySelectorAll(s)];
const clamp = (x,a=0,b=1)=>Math.min(b,Math.max(a,x));

const DEFAULTS = {
  Vco1Tune:.5,Vco1Fine:.5,Vco1Wave:.05,Vco1Pwm:.5,MixVco1Level:.68,Vco1Fm:0,Vco1Sync:.2,Vco1Glide:.03,
  Vco2Tune:.5,Vco2Fine:.5,Vco2Wave:.4,Vco2Pwm:.45,MixVco2Level:.32,Vco2Fm:0,Vco2Ring:0,Vco2Detune:.53,
  Cutoff:.42,Resonance:.22,FilterEnvAmount:.48,Drive:.12,Keytrack:.35,FilterMorph:0,
  VcfA:.02,VcfD:.22,VcfS:.18,VcfR:.22,VcaA:.01,VcaD:.15,VcaS:.65,VcaR:.18,VelToVcf:.18,VelToVca:.2,
  Lfo1Rate:.12,Lfo1ToPitch:.02,Lfo1ToFilter:.06,Lfo2Rate:.08,Lfo2ToPitch:0,Lfo2ToFilter:.03,
  NoiseLevel:.02,ExtLevel:.1,Master:.72,ChorusAmount:.12,DelayMix:.14,FilterDryWet:1,ChorusSend:.4,DelaySend:.5,
  DelayTime:.26,DelayFeedback:.24,ChorusRate:.18,ChorusDepth:.34,Tempo:.35,Swing:.5,GateLength:.5,
  SeqStep1:.20,SeqStep2:.26,SeqStep3:.32,SeqStep4:.38,SeqStep5:.44,SeqStep6:.32,SeqStep7:.26,SeqStep8:.14,
  SeqStep9:.20,SeqStep10:.26,SeqStep11:.32,SeqStep12:.38,SeqStep13:.44,SeqStep14:.32,SeqStep15:.26,SeqStep16:.14,
  SeqLength:.47,SeqDirection:.1,SeqSlide:.15,VcaGain:1,VcaCvAmount:1,VcaOffset:0,
  RndRate:.24,RndRange:.65,RndSlew:.15,RndProbability:.95,UtilAttenA:.75,UtilAttenB:.25,UtilOffset:.5,UtilCvMix:.5,
  DrumKickTune:.42,DrumKickDecay:.42,DrumKickDrive:.28,DrumSnareTune:.42,DrumSnareSnap:.68,DrumSnareDecay:.38,
  DrumHatTone:.58,DrumHatClosed:.22,DrumHatOpen:.58,DrumPercTone:.45,DrumPercDecay:.42,DrumPercType:.2,
  EucKickLength:.47,EucKickFill:.25,EucKickRotate:0,EucSnareLength:.47,EucSnareFill:.13,EucSnareRotate:.25,
  EucHatLength:.47,EucHatFill:.5,EucHatRotate:0,EucPercLength:.47,EucPercFill:.13,EucPercRotate:.5,
  LoopLevel1:.8,LoopLevel2:.8,LoopLevel3:.8,LoopLevel4:.8,LoopLength:.5,LoopInput:.5,LoopFade:.15,LoopSpeed:.333,
  CvOutOffsetA:.5,CvOutOffsetB:.5,CvOutOffsetC:.5,CvOutOffsetD:.5,CvInGainA:.5,CvInGainB:.5,CvInGainC:.5,CvInGainD:.5,
  CvInRawA:.5,CvInRawB:.5,CvInRawC:.5,CvInRawD:.5,
};

const modules = [
 {name:'VCO 1',subtitle:'Oscillateur 1',row:'top',width:170,cols:3,
  controls:[['Tune','Vco1Tune'],['Fine','Vco1Fine'],['Wave','Vco1Wave'],['PWM','Vco1Pwm'],['FM','Vco1Fm'],['Sync','Vco1Sync'],['Glide','Vco1Glide']],
  switches:['Oct -','Oct +','Ring','Sub'],
  inputs:[['Pitch','Vco1PitchMod','Modulation'],['PWM','Vco1PwmMod','Modulation'],['FM','Vco1FmMod','AnySignal'],['Sync','Vco1SyncIn','GateOrAudio']],
  outputs:[['Saw','Vco1Saw',1,'Audio'],['Pulse','Vco1Pulse',2,'Audio'],['Sub','Vco1Sub',17,'Audio']]},
 {name:'VCO 2',subtitle:'Oscillateur 2',row:'top',width:170,cols:3,
  controls:[['Tune','Vco2Tune'],['Fine','Vco2Fine'],['Wave','Vco2Wave'],['PWM','Vco2Pwm'],['FM','Vco2Fm'],['Ring','Vco2Ring'],['Detune','Vco2Detune']],
  switches:['Oct -','Oct +','Ring','Sync'],
  inputs:[['Pitch','Vco2PitchMod','Modulation'],['PWM','Vco2PwmMod','Modulation'],['FM','Vco2FmMod','AnySignal'],['Sync','Vco2SyncIn','GateOrAudio']],
  outputs:[['Saw','Vco2Saw',3,'Audio'],['Pulse','Vco2Pulse',4,'Audio']]},
 {name:'VCF',subtitle:'Filtre',row:'top',width:180,cols:3,
  controls:[['Cutoff','Cutoff'],['Reso','Resonance'],['Env Amt','FilterEnvAmount'],['Drive','Drive'],['Keytrack','Keytrack'],['Morph','FilterMorph']],
  switches:['LP / BP','HP','3 poles','Analog'],
  inputs:[['Audio','VcfAudioIn','Audio'],['Cutoff','VcfCutoffMod','Modulation'],['Reso','VcfResonanceMod','Modulation'],['Drive','VcfDriveMod','Modulation']],
  outputs:[['VCF','VcfOut',6,'Audio'],['Drive','DriveOut',8,'Audio']]},
 {name:'ENV',subtitle:'Enveloppes VCF / VCA',row:'top',width:300,cols:4,
  controls:[['VCF A','VcfA','fader'],['VCF D','VcfD','fader'],['VCF S','VcfS','fader'],['VCF R','VcfR','fader'],['VCA A','VcaA','fader'],['VCA D','VcaD','fader'],['VCA S','VcaS','fader'],['VCA R','VcaR','fader'],['Vel VCF','VelToVcf'],['Vel VCA','VelToVca']],
  switches:['Loop','Retrig','Expo'],
  inputs:[['Gate','EnvGateIn','Gate'],['Retrig','EnvRetrigIn','Gate'],['Velocity','EnvVelocityIn','Modulation']],
  outputs:[['Env VCF','EnvVcf',10,'Modulation'],['Env VCA','EnvVca',11,'Modulation'],['Velocity','Velocity',16,'Modulation']]},
 {name:'LFO',subtitle:'Modulations',row:'top',width:205,cols:3,
  controls:[['L1 Rate','Lfo1Rate'],['L1 Pitch','Lfo1ToPitch'],['L1 Filter','Lfo1ToFilter'],['L2 Rate','Lfo2Rate'],['L2 Pitch','Lfo2ToPitch'],['L2 Filter','Lfo2ToFilter']],
  switches:['L1 Wave','L1 Sync','L2 Wave','L2 Sync'],
  inputs:[['L1 Rate','Lfo1RateMod','Modulation'],['L2 Rate','Lfo2RateMod','Modulation'],['Reset','LfoResetIn','Gate'],['Clock','LfoClockIn','Gate']],
  outputs:[['LFO 1','Lfo1',12,'Modulation'],['LFO 2','Lfo2',13,'Modulation']]},
 {name:'MIX',subtitle:'Mélangeur',row:'top',width:190,cols:3,
  controls:[['VCO 1','MixVco1Level'],['VCO 2','MixVco2Level'],['Noise','NoiseLevel'],['Ext','ExtLevel'],['Master','Master'],['Chorus','ChorusAmount'],['Delay','DelayMix']],
  switches:['Noise Col','Ext Gain','Mono'],
  inputs:[['Mix A','MixInputA','Audio'],['Mix B','MixInputB','Audio'],['Mix C','MixInputC','Audio']],
  outputs:[['Noise','Noise',5,'Audio'],['Mix','MixOut',18,'Audio']]},
 {name:'VCA',subtitle:'Amplificateur',row:'top',width:150,cols:2,
  controls:[['Gain','VcaGain'],['CV Amt','VcaCvAmount'],['Offset','VcaOffset']],
  switches:['Lin / Exp','Drive','Bypass'],
  inputs:[['Audio','VcaAudioIn','Audio'],['CV','VcaCvIn','Modulation'],['Gain CV','VcaGainCv','Modulation']],
  outputs:[['VCA','VcaOut',7,'Audio']]},
 {name:'SEQ A',subtitle:'Séquenceur pas 1 à 8',row:'bottom',width:355,cols:8,sequenceStart:0,
  controls:[...Array.from({length:8},(_,i)=>[String(i+1),`SeqStep${i+1}`]),['Tempo','Tempo'],['Swing','Swing'],['Gate Len','GateLength']],
  switches:[],inputs:[['Clock','SeqClockIn','Gate'],['Reset','SeqResetIn','Gate'],['Transp.','SeqTransposeIn','Modulation']],
  outputs:[['Seq CV','SeqCv',14,'Modulation'],['Seq Gate','SeqGate',15,'Gate'],['Clock','ClockOut',28,'Gate']]},
 {name:'SEQ B',subtitle:'Séquenceur pas 9 à 16',row:'bottom',width:355,cols:8,sequenceStart:8,
  controls:[...Array.from({length:8},(_,i)=>[String(i+9),`SeqStep${i+9}`]),['Length','SeqLength'],['Dir','SeqDirection'],['Slide','SeqSlide']],
  switches:[],inputs:[['Len CV','SeqLenCv','Modulation'],['Slide','SeqSlideCv','Modulation'],['Transp. 2','SeqTranspose2In','Modulation']],
  outputs:[['CV 2','SeqCv2',25,'Modulation'],['Gate 2','SeqGate2',26,'Gate'],['Accent','SeqAccent',27,'Gate']]},
 {name:'FX',subtitle:'Delay / Chorus',row:'bottom',width:155,cols:2,
  controls:[['Time','DelayTime'],['Feedback','DelayFeedback'],['Ch Rate','ChorusRate'],['Ch Depth','ChorusDepth']],
  switches:['Sync','Ping','Bypass'],
  inputs:[['Audio','FxAudioIn','Audio'],['Time','DelayTimeMod','Modulation'],['Fdbk','DelayFeedbackMod','Modulation'],['Depth','ChorusDepthMod','Modulation']],
  outputs:[['FX','FxOut',9,'Audio']]},
 {name:'RANDOM',subtitle:'S&H / Aléatoire',row:'bottom',width:175,cols:3,
  controls:[['Rate','RndRate'],['Range','RndRange'],['Slew','RndSlew'],['Prob','RndProbability']],
  switches:['Source','Quantize','Loop'],
  inputs:[['Trig','RndTrigIn','Gate'],['S&H In','RndSampleIn','AnySignal'],['Slew In','RndSlewIn','Modulation']],
  outputs:[['S&H','SampleHold',19,'Modulation'],['Random','RandomOut',20,'Modulation'],['Slew','SlewOut',21,'Modulation']]},
 {name:'DRUM',subtitle:'Percussions',row:'bottom',width:330,cols:3,
  controls:[['Kick Tune','DrumKickTune'],['Kick Dec','DrumKickDecay'],['Kick Drive','DrumKickDrive'],['Snr Tune','DrumSnareTune'],['Snr Snap','DrumSnareSnap'],['Snr Dec','DrumSnareDecay'],['Hat Tone','DrumHatTone'],['Hat Cl','DrumHatClosed'],['Hat Op','DrumHatOpen'],['Perc Tone','DrumPercTone'],['Perc Dec','DrumPercDecay'],['Perc Type','DrumPercType']],
  switches:['Kick 909','Snr Noise','Hat Choke','Perc Alt','Accent','Mute K','Mute S','Mute H'],
  inputs:[['Kick','DrumKickTrig','Gate'],['Snare','DrumSnareTrig','Gate'],['Hats','DrumHatTrig','Gate'],['Perc','DrumPercTrig','Gate']],
  outputs:[['Kick','KickOut',29,'Audio'],['Snare','SnareOut',30,'Audio'],['Hats','HatsOut',31,'Audio'],['Perc','PercOut',32,'Audio']]},
 {name:'RHYTHM',subtitle:'Rythmes euclidiens',row:'bottom',width:330,cols:3,
  controls:[['K Len','EucKickLength'],['K Fill','EucKickFill'],['K Rot','EucKickRotate'],['S Len','EucSnareLength'],['S Fill','EucSnareFill'],['S Rot','EucSnareRotate'],['H Len','EucHatLength'],['H Fill','EucHatFill'],['H Rot','EucHatRotate'],['P Len','EucPercLength'],['P Fill','EucPercFill'],['P Rot','EucPercRotate']],
  switches:['Run','x2','/2','Swing','Mute K','Mute S','Mute H','Mute P'],
  inputs:[['Clock','EucClockIn','Gate'],['Reset','EucResetIn','Gate'],['Fill CV','EucFillCv','Modulation']],outputs:[]},
 {name:'LOOPER',subtitle:'4 pistes · RP2350B · TFT 3,5 pouces',row:'bottom',width:520,cols:4,looper:true,
  controls:[['Piste 1','LoopLevel1','fader'],['Piste 2','LoopLevel2','fader'],['Piste 3','LoopLevel3','fader'],['Piste 4','LoopLevel4','fader'],['Longueur','LoopLength'],['Entrée','LoopInput'],['Fondu','LoopFade'],['Vitesse','LoopSpeed']],
  switches:['Piste 1','Piste 2','Piste 3','Piste 4','Sync','Inverse','Demi-vitesse','Sauver'],
  inputs:[['Rec','LoopRecTrig','Gate'],['Play','LoopPlayTrig','Gate'],['Overdub','LoopOverdubTrig','Gate'],['Clear','LoopClearTrig','Gate']],outputs:[]},
 {name:'CV I/O',subtitle:'4 CV réels ±5 V · patch logique séparé',row:'bottom',width:470,cols:4,cvio:true,
  controls:[['Out A','CvOutOffsetA'],['Out B','CvOutOffsetB'],['Out C','CvOutOffsetC'],['Out D','CvOutOffsetD'],['In A','CvInGainA'],['In B','CvInGainB'],['In C','CvInGainC'],['In D','CvInGainD'],['CV A','CvInRawA'],['CV B','CvInRawB'],['CV C','CvInRawC'],['CV D','CvInRawD']],
  switches:['A uni/bi','B uni/bi','C uni/bi','D uni/bi','In A att','In B att','In C att','Quantize'],
  inputs:[['Vers Out A','CvOutSrcA','AnySignal'],['Vers Out B','CvOutSrcB','AnySignal'],['Vers Out C','CvOutSrcC','AnySignal'],['Vers Out D','CvOutSrcD','AnySignal']],
  outputs:[['In A → Patch','CvInA',33,'Modulation'],['In B → Patch','CvInB',34,'Modulation'],['In C → Patch','CvInC',35,'Modulation'],['In D → Patch','CvInD',36,'Modulation']],
  physicalInputs:['CV IN A','CV IN B','CV IN C','CV IN D'],physicalOutputs:['CV OUT A','CV OUT B','CV OUT C','CV OUT D']},
 {name:'UTIL',subtitle:'Atténuverseurs / Offset',row:'bottom',width:175,cols:3,
  controls:[['Att A','UtilAttenA'],['Att B','UtilAttenB'],['Offset','UtilOffset'],['CV Mix','UtilCvMix']],
  switches:['Inv A','Inv B','DC'],
  inputs:[['Att A','UtilAttenAIn','AnySignal'],['Att B','UtilAttenBIn','AnySignal'],['Mix A','UtilMixAIn','Modulation'],['Mix B','UtilMixBIn','Modulation']],
  outputs:[['Att A','AttenAOut',22,'Modulation'],['Att B','AttenBOut',23,'Modulation'],['CV Mix','CvMixOut',24,'Modulation']]},
 {name:'MASTER',subtitle:'Écran, transport, sortie',row:'bottom',width:430,cols:3,master:true,controls:[],switches:[],inputs:[],outputs:[]},
];

const sourceMeta = {};
for (const m of modules) for (const [label,key,id,type] of m.outputs||[]) sourceMeta[key]={label,module:m.name,id,type};
const destMeta = {};
for (const m of modules) for (const [label,key,accepted] of m.inputs||[]) destMeta[key]={label,module:m.name,accepted};

const state = {
  params:{...DEFAULTS}, switches:{}, routes:{}, stepModes:[1,1,0,2,1,0,3,1,0,0,0,0,0,0,0,0],
  running:true, para:false, model:'strict', selectedSource:null, currentStep:0,
};

const PRESETS = {
  'Basse de démonstration RC4': {params:{},switches:{'VCO 1:Sub':true},routes:{},modes:[1,1,0,2,1,0,3,1,0,0,0,0,0,0,0,0],para:false},
  'Paraphonie — deux têtes': {params:{Vco1Wave:.06,Vco2Wave:.72,Vco2Tune:.58,MixVco2Level:.48,Cutoff:.5,Resonance:.34,DelayMix:.24,DelayTime:.38,ChorusAmount:.22,SeqLength:1,SeqSlide:.3,Tempo:.29},switches:{'VCO 1:Sub':true,'FX:Ping':true},routes:{},modes:[1,1,2,1,3,1,2,1,1,3,1,2,1,1,3,2],para:true},
  'Mouvement aléatoire': {params:{Cutoff:.3,Resonance:.48,FilterEnvAmount:.22,RndRate:.32,RndRange:.34,RndSlew:.48,RndProbability:.72,Lfo1Rate:.18,DelayMix:.28,DelayFeedback:.42,ChorusAmount:.28,Tempo:.22},switches:{'RANDOM:Quantize':true,'RANDOM:Loop':true,'FX:Ping':true,'VCF:3 poles':true},routes:{Vco2PitchMod:'SampleHold',VcfCutoffMod:'Lfo1',DelayTimeMod:'SlewOut'},modes:[1,0,2,0,1,3,0,1,2,0,1,0,3,1,0,2],para:false},
  'Percussions bruitées': {params:{MixVco1Level:.15,MixVco2Level:.08,NoiseLevel:.72,Cutoff:.2,Resonance:.7,FilterEnvAmount:.9,VcfA:0,VcfD:.06,VcfS:0,VcfR:.04,VcaA:0,VcaD:.04,VcaS:0,VcaR:.03,Drive:.55,GateLength:.16,Tempo:.58,DelayMix:.12,RndRange:.7},switches:{'MIX:Noise Col':true,'VCF:3 poles':true,'VCA:Drive':true},routes:{RndTrigIn:'SeqGate',VcfCutoffMod:'RandomOut'},modes:[2,0,1,0,2,0,1,3,2,0,1,0,2,0,1,0],para:false},
  'Drone auto-modulé': {params:{Vco1Wave:.1,Vco2Wave:.12,MixVco1Level:.46,MixVco2Level:.42,Vco2Detune:.57,Cutoff:.36,Resonance:.6,Drive:.32,VcaGain:.72,VcaCvAmount:0,VcaOffset:.82,Lfo1Rate:.08,Lfo2Rate:.04,DelayMix:.36,DelayFeedback:.55,DelayTime:.55,ChorusAmount:.38,ChorusDepth:.65,Master:.55},switches:{'VCO 1:Sub':true,'FX:Ping':true,'VCF:3 poles':true,'VCA:Lin / Exp':true},routes:{VcfCutoffMod:'Lfo1',Vco1PitchMod:'Lfo2',DelayTimeMod:'SlewOut'},modes:Array(16).fill(0),para:false},
  'Boucle de filtre contrôlée': {params:{MixVco1Level:.4,MixVco2Level:.18,Cutoff:.28,Resonance:.72,Drive:.32,VcaGain:1,VcaCvAmount:1,DelayMix:.08,Master:.48},switches:{'VCF:3 poles':false},routes:{MixInputC:'VcfOut',VcfCutoffMod:'Lfo1'},modes:[1,0,1,0,2,0,3,0,1,0,1,0,2,0,3,0],para:false},
  'Groove DRUM + RHYTHM': {params:{MixVco1Level:0,MixVco2Level:0,NoiseLevel:0,Master:.7,Tempo:.46,DrumKickTune:.38,DrumKickDecay:.46,DrumKickDrive:.42,DrumSnareSnap:.72,DrumHatTone:.64,DrumHatClosed:.18,DrumHatOpen:.55,EucKickLength:.47,EucKickFill:.25,EucSnareLength:.47,EucSnareFill:.13,EucSnareRotate:.25,EucHatLength:.47,EucHatFill:.5,EucPercLength:.47,EucPercFill:.13,EucPercRotate:.5},switches:{'RHYTHM:Run':true,'RHYTHM:Swing':true,'DRUM:Kick 909':true,'DRUM:Hat Choke':true,'DRUM:Accent':true},routes:{},modes:[1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],para:false},
};

Object.assign(PRESETS,{
  'Clavier · basse ronde':{params:{MixVco1Level:.65,MixVco2Level:.22,Vco2Wave:.7,NoiseLevel:0,Cutoff:.30,Resonance:.25,FilterEnvAmount:.4,VcaA:.005,VcaD:.15,VcaS:.8,VcaR:.13,DelayMix:0,ChorusAmount:0,Vco1Glide:0,Master:.55},switches:{'VCO 1:Sub':true},routes:{},modes:Array(16).fill(0),para:false},
  'Clavier · lead vintage':{params:{Vco1Wave:.4,Vco2Wave:.05,MixVco1Level:.53,MixVco2Level:.36,Vco2Detune:.57,Cutoff:.48,Resonance:.35,FilterEnvAmount:.2,VcaA:.015,VcaS:.8,VcaR:.24,DelayMix:.20,ChorusAmount:.14,NoiseLevel:0,Vco1Glide:.035,Master:.5},switches:{},routes:{},modes:Array(16).fill(0),para:false},
  'Clavier · texture évolutive (mono)':{params:{Vco1Wave:.72,Vco2Wave:.05,Vco2Detune:.58,MixVco1Level:.52,MixVco2Level:.42,Cutoff:.38,Resonance:.35,VcfA:.46,VcfD:.50,VcfS:.5,VcfR:.5,VcaA:.42,VcaS:.8,VcaR:.5,Lfo1Rate:.16,FilterEnvAmount:.22,DelayMix:.26,DelayFeedback:.37,ChorusAmount:.35,Master:.48,NoiseLevel:.025},switches:{},routes:{VcfCutoffMod:'Lfo1'},modes:Array(16).fill(0),para:false},
});
const FIXED_RC4={FilterDryWet:1,ChorusSend:.4,DelaySend:.5};
const INACTIVE_RC4=new Set(['VCO 1:Vco1Sync','VCF:3 poles','VCF:Analog','ENV:Retrig','MIX:Noise Col','MIX:Ext Gain','FX:Sync','FX:Ping','RANDOM:RndRate','RANDOM:Loop','SEQ B:SeqLenCv','SEQ B:SeqSlideCv']);
function refreshModelWarnings(){
  for(const el of document.querySelectorAll('.switch,.control,.in-jack')){
    const mod=el.closest('[data-module]')?.dataset.module;
    const key=el.dataset.switch||(mod+':'+(el.dataset.dest||el.querySelector('input[data-param]')?.dataset.param));
    const inactive=state.model==='strict'&&INACTIVE_RC4.has(key)||key==='VCF:Analog'||key==='VCO 1:Vco1Sync';
    el.classList.toggle('not-implemented',inactive);if(inactive){el.title='Sans effet dans ce modèle du firmware';}else if(el.title==='Sans effet dans ce modèle du firmware')el.removeAttribute('title');
  }
}
let audioCtx=null, synthNode=null, analyser=null, recorder=null, recording=false, recL=[], recR=[];
let timeData, freqData;
let keyboardState=null, audioStarting=null;

function post(msg){ if(synthNode) synthNode.port.postMessage(msg); }
function hardwareParam(k,v){if(state.model==='strict'&&k in FIXED_RC4)return FIXED_RC4[k];const n=clamp(Number(v));return k.startsWith('CvInRaw')?Math.round((.5+(n-.5)*(3/3.3))*4095)/4095:n;}
function sendFullState(){
  post({type:'params',values:Object.fromEntries(Object.entries(state.params).map(([k,v])=>[k,hardwareParam(k,v)]))}); post({type:'switches',values:state.switches});
  post({type:'routes',values:state.routes}); post({type:'stepModes',values:state.stepModes});
  post({type:'model',value:state.model});
  post({type:'running',value:state.running});
  post({type:'para',value:state.para});
  if(keyboardState)post({type:'keyboard',values:keyboardState});
}

async function startAudio(){
  if(audioStarting)return audioStarting;
  if(audioCtx&&synthNode){await audioCtx.resume();return;}
  audioStarting=initializeAudio().catch(async e=>{if(audioCtx)await audioCtx.close().catch(()=>{});audioCtx=null;synthNode=null;analyser=null;$('#audioState').textContent='ERREUR AUDIO';$('#audioState').className='status-off';throw e;}).finally(()=>{audioStarting=null;});
  return audioStarting;
}
function startAudioSafe(){return startAudio().catch(e=>{ $('#midiStatus').textContent='Audio : '+e.message;console.error(e); });}
async function initializeAudio(){
  audioCtx=new AudioContext({latencyHint:'interactive',sampleRate:48000});
  if(audioCtx.sampleRate!==48000){await audioCtx.close();audioCtx=null;throw new Error('Le moteur RC4 exige 48 kHz.');}
  await audioCtx.audioWorklet.addModule('synth-worklet.js');
  synthNode=new AudioWorkletNode(audioCtx,'synth-v441-processor',{numberOfInputs:0,numberOfOutputs:1,outputChannelCount:[2]});
  analyser=audioCtx.createAnalyser(); analyser.fftSize=2048; analyser.smoothingTimeConstant=.72;
  const masterGain=audioCtx.createGain(); masterGain.gain.value=1;
  synthNode.connect(analyser); analyser.connect(masterGain); masterGain.connect(audioCtx.destination);
  setupRecorder();
  synthNode.port.onmessage=e=>handleWorkletMessage(e.data);
  sendFullState();
  await audioCtx.resume();
  $('#audioStart').textContent='AUDIO ACTIF'; $('#audioStart').classList.add('active');
  $('#audioState').textContent='AUDIO ACTIF'; $('#audioState').className='status-on';
  timeData=new Uint8Array(analyser.fftSize); freqData=new Uint8Array(analyser.frequencyBinCount);
  drawScope();
}

function setupRecorder(){
  recorder=audioCtx.createScriptProcessor(4096,2,2);
  const mute=audioCtx.createGain(); mute.gain.value=0;
  synthNode.connect(recorder); recorder.connect(mute); mute.connect(audioCtx.destination);
  recorder.onaudioprocess=e=>{
    if(!recording)return;
    recL.push(new Float32Array(e.inputBuffer.getChannelData(0)));
    recR.push(new Float32Array(e.inputBuffer.numberOfChannels>1?e.inputBuffer.getChannelData(1):e.inputBuffer.getChannelData(0)));
  };
}

function handleWorkletMessage(m){
  if(m.type==='meter'){
    state.currentStep=m.step; state.running=m.running; state.para=m.para;
    $('#bpmValue').textContent=m.bpm.toFixed(1); $('#stepValue').textContent=String(m.step+1);
    $('#paraButton').classList.toggle('active',m.para);
    updateStepLights(); updateMeters(m.taps,m.peak);
    if(m.cvOut)m.cvOut.forEach((v,i)=>{const el=document.querySelector(`[data-cv-out="${i}"]`);if(el)el.textContent=`${v.volts.toFixed(3)} V (nominal)`;});
    if(m.loopLast){const el=document.querySelector('.looper-screen small');if(el)el.textContent=`Dernière commande simulée : T${m.loopLast.track} ${m.loopLast.command} — sans accusé RP2350`;}
  }
}

function createRack(){
  for(const m of modules){
    const el=document.createElement('section'); el.className='module'; el.dataset.module=m.name; el.style.width=`${m.width}px`; el.style.setProperty('--cols',m.cols||3);
    el.innerHTML=`<h2>${m.name}</h2><div class="subtitle">${m.subtitle}</div>`;
    if(m.master) buildMaster(el); else {
      if(m.looper){const screen=document.createElement('div');screen.className='looper-screen';screen.innerHTML='<div class="looper-screen-title">LOOPER 4 PISTES <b>RC4</b></div>'+[1,2,3,4].map((n,i)=>`<div class="looper-track"><span>T${n}</span><i style="width:0%"></i><em>—</em></div>`).join('')+'<small>COMMANDES UART SIMULÉES — pas de retour RP2350</small>';el.append(screen);}
      const controls=document.createElement('div'); controls.className='controls';
      for(const c of m.controls) controls.append(buildControl(c[0],c[1],c[2]));
      el.append(controls);
      if(m.sequenceStart!==undefined) el.append(buildStepModes(m.sequenceStart));
      if(m.switches.length){ const sw=document.createElement('div'); sw.className='switches'; m.switches.forEach(label=>sw.append(buildSwitch(m.name,label))); el.append(sw); }
      if(m.cvio) el.append(buildPhysicalCvPorts(m));
      const io=document.createElement('div'); io.className='io-section';
      if(m.inputs.length) io.append(buildJacks('IN',m.inputs,m.name,false));
      if(m.outputs.length) io.append(buildJacks('OUT',m.outputs,m.name,true));
      el.append(io);
    }
    $(`#row${m.row==='top'?'Top':'Bottom'}`).append(el);
  }
}

function buildControl(label,param,type){
  if(type==='fader'){
    const wrap=document.createElement('div'); wrap.className='control fader-control';
    wrap.innerHTML=`<label>${label}</label><div class="fader-track"><input type="range" min="0" max="1" step="0.001" value="${state.params[param]}"></div><output></output>`;
    const input=$('input',wrap); input.dataset.param=param; input.addEventListener('input',()=>setParam(param,+input.value));
    updateControlDisplay(wrap,param,state.params[param]); return wrap;
  }
  const wrap=$('#knobTemplate').content.firstElementChild.cloneNode(true);
  $('label',wrap).textContent=label; const input=$('input',wrap),knob=$('.knob',wrap);
  input.value=state.params[param]; input.dataset.param=param; knob.dataset.param=param;
  let startY=0,startV=0;
  knob.addEventListener('pointerdown',e=>{startY=e.clientY;startV=+input.value;knob.setPointerCapture(e.pointerId);e.preventDefault()});
  knob.addEventListener('pointermove',e=>{if(!knob.hasPointerCapture(e.pointerId))return; input.value=clamp(startV+(startY-e.clientY)/170); setParam(param,+input.value)});
  knob.addEventListener('wheel',e=>{e.preventDefault();input.value=clamp(+input.value+(e.deltaY<0?.01:-.01));setParam(param,+input.value)},{passive:false});
  knob.addEventListener('dblclick',()=>{input.value=DEFAULTS[param]??.5;setParam(param,+input.value)});
  knob.addEventListener('keydown',e=>{if(['ArrowUp','ArrowRight','ArrowDown','ArrowLeft'].includes(e.key)){e.preventDefault();const d=['ArrowUp','ArrowRight'].includes(e.key)?.01:-.01;input.value=clamp(+input.value+d);setParam(param,+input.value)}});
  updateControlDisplay(wrap,param,+input.value); return wrap;
}

function setParam(param,value){
  state.params[param]=clamp(value); post({type:'param',name:param,value:hardwareParam(param,state.params[param])});
  $$(`[data-param="${CSS.escape(param)}"]`).forEach(el=>{
    if(el.tagName==='INPUT')el.value=state.params[param];
    const wrap=el.closest('.control'); if(wrap)updateControlDisplay(wrap,param,state.params[param]);
  });
}
function updateControlDisplay(wrap,param,v){
  const ptr=$('.knob-pointer',wrap); if(ptr)ptr.style.transform=`translateX(-50%) rotate(${-135+270*v}deg)`;
  const out=$('output',wrap); if(out)out.textContent=formatParam(param,v);
  const knob=$('.knob',wrap); if(knob){knob.setAttribute('aria-valuenow',v.toFixed(3));knob.setAttribute('aria-valuetext',formatParam(param,v));}
}
function formatParam(p,v){
  if(p==='Tempo')return `${(40+200*v).toFixed(0)} BPM`;
  if(p==='SeqLength')return `${Math.max(1,Math.min(16,Math.floor(v*15+1.5)))} pas`;
  if(p==='SeqDirection')return ['AV','ARR','P-P','RND'][Math.min(3,Math.floor(v*4))];
  if(p.startsWith('SeqStep'))return `${Math.round(v*36)} st`;
  if(p==='Cutoff')return `${Math.round(20*Math.pow(900,v))} Hz`;
  if(p.includes('Rate')&&p.startsWith('Lfo'))return `${(.03+v*v*30).toFixed(2)} Hz`;
  if(p==='DelayTime')return `${Math.round((.02+v*.7)*1000)} ms`;
  if(p==='LoopLength')return `${1<<Math.min(6,Math.round(v*6))}/16`;
  if(p==='LoopSpeed')return `${(.5+v*1.5).toFixed(2)}×`;
  if(p.startsWith('CvInRaw'))return `${((v*2-1)*5).toFixed(2)} V`;
  if(p.startsWith('CvInGain'))return `${(v*2).toFixed(2)}×`;
  if(p.startsWith('CvOutOffset'))return `${((v*2-1)*5).toFixed(2)} V`;
  return `${Math.round(v*100)}%`;
}

function buildSwitch(module,label){
  const b=document.createElement('button');b.className='switch';b.dataset.switch=`${module}:${label}`;
  b.innerHTML=`<span class="switch-lamp"></span><span>${label}</span>`;
  b.addEventListener('click',()=>{const key=b.dataset.switch;state.switches[key]=!state.switches[key];b.classList.toggle('active',state.switches[key]);post({type:'switch',key,value:state.switches[key]});if(key==='VCO 1:Sub'||key==='VCA:Bypass')drawCables()});
  return b;
}
function buildStepModes(start){
  const box=document.createElement('div');box.className='step-modes';
  for(let i=0;i<8;i++){const idx=start+i,b=document.createElement('button');b.className='step-mode';b.dataset.step=idx;b.addEventListener('click',()=>{state.stepModes[idx]=(state.stepModes[idx]+1)%4;post({type:'stepMode',index:idx,mode:state.stepModes[idx]});updateStepLights()});box.append(b)}
  updateStepLightsSoon(); return box;
}
function updateStepLightsSoon(){requestAnimationFrame(updateStepLights)}
function updateStepLights(){
  const names=['OFF','ON','ACC','SLD'];
  $$('.step-mode').forEach(b=>{const i=+b.dataset.step,m=state.stepModes[i];b.dataset.mode=m;b.textContent=`${i+1} ${names[m]}`;b.classList.toggle('current',state.currentStep===i)});
}


function buildPhysicalCvPorts(module){
  const section=document.createElement('div');section.className='physical-cv-section';
  const title=document.createElement('div');title.className='physical-cv-title';title.textContent='PORTS CV RÉELS — HORS MATRICE';section.append(title);
  const grid=document.createElement('div');grid.className='physical-cv-grid';
  for(let i=0;i<4;i++){
    const col=document.createElement('div');col.className='physical-cv-channel';
    col.innerHTML=`<span class="physical-cv-jack in" title="Entrée analogique réelle −5…+5 V"></span><b>${module.physicalInputs[i]}</b><small>tension réelle</small><span class="physical-cv-jack out" title="Sortie analogique réelle"></span><b>${module.physicalOutputs[i]}</b><small data-cv-out="${i}">— V</small>`;
    grid.append(col);
  }
  section.append(grid);return section;
}

function buildJacks(title,items,module,isOutput){
  const frag=document.createDocumentFragment();
  const h=document.createElement('div');h.className=`io-title ${isOutput?'out-title':'in-title'}`;h.textContent=title;frag.append(h);
  const box=document.createElement('div');box.className='jacks';box.style.setProperty('--jackcols',Math.min(4,items.length));
  for(const item of items){
    const w=document.createElement('div');w.className='jack-wrap';const b=document.createElement('button');b.className=`jack ${isOutput?'out-jack':'in-jack'}`;
    if(isOutput){const [label,key,id,type]=item;b.dataset.source=key;b.dataset.type=type;b.title=`${module} ${label} — ID ${id}`;b.addEventListener('click',()=>selectSource(key,b));w.innerHTML='';w.append(b);const lab=document.createElement('span');lab.className='jack-label';lab.innerHTML=`${label}<span class="source-id">${id}</span>`;w.append(lab)}
    else {const [label,key,accepted]=item;b.dataset.dest=key;b.dataset.accepted=accepted;b.title=`${module} ${label}`;b.addEventListener('click',()=>selectDestination(key,b));w.append(b);const lab=document.createElement('span');lab.className='jack-label';lab.textContent=label;w.append(lab)}
    box.append(w);
  }
  frag.append(box);return frag;
}
function selectSource(key,b){
  $$('.jack.selected').forEach(x=>x.classList.remove('selected'));
  state.selectedSource=key;b.classList.add('selected');
  const s=sourceMeta[key];$('#patchHint').textContent=`Sortie sélectionnée : ${s.module} / ${s.label}. Choisissez une entrée compatible.`;
}
function compatible(sourceType,accepted){return accepted==='AnySignal'||accepted===sourceType||(accepted==='GateOrAudio'&&(sourceType==='Gate'||sourceType==='Audio'))}
function selectDestination(key,b){
  if(!state.selectedSource){ if(state.routes[key])disconnectRoute(key); else $('#patchHint').textContent='Sélectionnez d’abord une sortie jaune.'; return; }
  const s=sourceMeta[state.selectedSource],d=destMeta[key];
  if(!compatible(s.type,d.accepted)){ $('#patchHint').textContent=`Incompatible : ${s.type} ne peut pas alimenter ${d.accepted}.`; return; }
  state.routes[key]=state.selectedSource;post({type:'route',dest:key,source:state.selectedSource});state.selectedSource=null;
  $$('.jack.selected').forEach(x=>x.classList.remove('selected'));$('#patchHint').textContent=`Câble posé : ${s.module} ${s.label} → ${d.module} ${d.label}`;
  updateRoutes();drawCables();
}
function disconnectRoute(dest){delete state.routes[dest];post({type:'route',dest,source:'None'});updateRoutes();drawCables()}
function updateRoutes(){
  const list=$('#routeList');list.innerHTML='';
  for(const [d,s] of Object.entries(state.routes)){
    const sm=sourceMeta[s],dm=destMeta[d];if(!sm||!dm)continue;
    const item=document.createElement('div');item.className='route-item';item.innerHTML=`<div><b>${sm.module} · ${sm.label}</b> → <span>${dm.module} · ${dm.label}</span></div><button>×</button>`;
    $('button',item).addEventListener('click',()=>disconnectRoute(d));list.append(item);
  }
  if(!list.children.length)list.innerHTML='<div class="route-item"><div>Aucun câble — chemin interne normalisé actif.</div></div>';
  $$('.in-jack').forEach(j=>j.classList.toggle('connected',!!state.routes[j.dataset.dest]));
  $$('.out-jack').forEach(j=>j.classList.toggle('connected',Object.values(state.routes).includes(j.dataset.source)));
}

/* Read-only map of DSP fallback paths. These are not entries in state.routes. */
const NORMAL_LINKS = [
  {
    "from": "VCO 1 · onde sélectionnée",
    "to": "MIX · A",
    "module": "VCO 1",
    "dest": "MixInputA",
    "type": "audio",
    "group": "core",
    "note": "Le sélecteur Wave détermine la forme ; niveau VCO 1 dans MIX."
  },
  {
    "from": "VCO 2 · onde sélectionnée",
    "to": "MIX · B",
    "module": "VCO 2",
    "dest": "MixInputB",
    "type": "audio",
    "group": "core",
    "note": "Le sélecteur Wave détermine la forme ; niveau VCO 2 dans MIX."
  },
  {
    "from": "MIX · Noise",
    "to": "MIX · C",
    "source": "Noise",
    "dest": "MixInputC",
    "type": "audio",
    "group": "core",
    "note": "Dosé par Noise."
  },
  {
    "from": "VCO 1 · Sub",
    "to": "MIX · Ext",
    "source": "Vco1Sub",
    "targetParam": "ExtLevel",
    "type": "audio",
    "group": "core",
    "condition": "sub",
    "note": "Sous-oscillateur activé par Sub ; dosé par Ext."
  },
  {
    "from": "DRUM · somme des percussions",
    "to": "MIX",
    "module": "DRUM",
    "targetModule": "MIX",
    "type": "audio",
    "group": "extra",
    "note": "Les quatre percussions rejoignent le mix avant le filtre."
  },
  {
    "from": "MIX · Mix",
    "to": "VCF · Audio",
    "source": "MixOut",
    "dest": "VcfAudioIn",
    "type": "audio",
    "group": "core",
    "note": "Entrée du filtre et de son drive."
  },
  {
    "from": "VCF · sortie après filtre",
    "to": "VCA · Audio",
    "source": "VcfOut",
    "dest": "VcaAudioIn",
    "type": "audio",
    "group": "core",
    "note": "RC4 : signal filtré ; expérimental : mélange sec/filtré selon le modèle."
  },
  {
    "from": "ENV · Env VCF",
    "to": "VCF · Cutoff",
    "source": "EnvVcf",
    "dest": "VcfCutoffMod",
    "type": "cv",
    "group": "core",
    "note": "Modulation dosée par Env Amt. Un patch ici remplace cette enveloppe."
  },
  {
    "from": "ENV · enveloppe amplitude",
    "to": "VCA · CV",
    "source": "EnvVca",
    "dest": "VcaCvIn",
    "type": "cv",
    "group": "core",
    "condition": "amp",
    "note": "Contrôle du volume ; en PARA, maximum des deux enveloppes d’amplitude."
  },
  {
    "from": "VCA · VCA",
    "to": "FX · Audio",
    "source": "VcaOut",
    "dest": "FxAudioIn",
    "type": "audio",
    "group": "core",
    "note": "Signal envoyé au chorus et au delay."
  },
  {
    "from": "FX · sortie",
    "to": "MASTER",
    "source": "FxOut",
    "targetModule": "MASTER",
    "type": "audio",
    "group": "core",
    "note": "Sortie audio finale, niveau Master."
  },
  {
    "from": "SEQ A · Seq Gate",
    "to": "ENV · Gate",
    "source": "SeqGate",
    "dest": "EnvGateIn",
    "type": "gate",
    "group": "core",
    "condition": "seq",
    "note": "En mode séquenceur. Le clavier et la note de test prennent priorité sur cette entrée."
  },
  {
    "from": "SEQ · hauteur interne",
    "to": "VCO 1 · hauteur",
    "module": "SEQ A",
    "targetParam": "Vco1Tune",
    "type": "cv",
    "group": "extra",
    "condition": "seq",
    "note": "Fréquence de base du séquenceur, distincte de l’entrée de modulation Pitch."
  },
  {
    "from": "SEQ A · hauteur interne",
    "to": "VCO 2 · hauteur",
    "module": "SEQ A",
    "targetParam": "Vco2Tune",
    "type": "cv",
    "group": "extra",
    "condition": "seqShared",
    "note": "Hors PARA, VCO 2 suit la même hauteur de base que VCO 1."
  },
  {
    "from": "SEQ B · seconde hauteur",
    "to": "VCO 2 · hauteur",
    "module": "SEQ B",
    "targetParam": "Vco2Tune",
    "type": "cv",
    "group": "extra",
    "condition": "seqPara",
    "note": "En PARA, VCO 2 reçoit la seconde ligne du séquenceur, même en mode clavier."
  },
  {
    "from": "LFO 1",
    "to": "VCO 1 · pitch",
    "source": "Lfo1",
    "targetParam": "Vco1Tune",
    "type": "cv",
    "group": "extra",
    "note": "Dosé par L1 Pitch ; s’ajoute aux autres modulations des deux VCO."
  },
  {
    "from": "LFO 1",
    "to": "VCO 2 · pitch",
    "source": "Lfo1",
    "targetParam": "Vco2Tune",
    "type": "cv",
    "group": "extra",
    "note": "Dosé par L1 Pitch ; s’ajoute aux autres modulations des deux VCO."
  },
  {
    "from": "LFO 2",
    "to": "VCO 1 · pitch",
    "source": "Lfo2",
    "targetParam": "Vco1Tune",
    "type": "cv",
    "group": "extra",
    "note": "Dosé par L2 Pitch ; s’ajoute aux autres modulations des deux VCO."
  },
  {
    "from": "LFO 2",
    "to": "VCO 2 · pitch",
    "source": "Lfo2",
    "targetParam": "Vco2Tune",
    "type": "cv",
    "group": "extra",
    "note": "Dosé par L2 Pitch ; s’ajoute aux autres modulations des deux VCO."
  },
  {
    "from": "LFO 1",
    "to": "VCF · cutoff",
    "source": "Lfo1",
    "targetParam": "Cutoff",
    "type": "cv",
    "group": "extra",
    "note": "Dosé par L1 Filter, indépendant du câble Cutoff."
  },
  {
    "from": "LFO 2",
    "to": "VCF · cutoff",
    "source": "Lfo2",
    "targetParam": "Cutoff",
    "type": "cv",
    "group": "extra",
    "note": "Dosé par L2 Filter, indépendant du câble Cutoff."
  },
  {
    "from": "SEQ A · Clock",
    "to": "RHYTHM · Clock",
    "source": "ClockOut",
    "dest": "EucClockIn",
    "type": "gate",
    "group": "extra",
    "note": "Horloge interne, le rythme doit être lancé."
  },
  {
    "from": "RHYTHM · Kick",
    "to": "DRUM · Kick",
    "module": "RHYTHM",
    "dest": "DrumKickTrig",
    "type": "gate",
    "group": "extra",
    "note": "Déclenchement euclidien."
  },
  {
    "from": "RHYTHM · Snare",
    "to": "DRUM · Snare",
    "module": "RHYTHM",
    "dest": "DrumSnareTrig",
    "type": "gate",
    "group": "extra",
    "note": "Déclenchement euclidien."
  },
  {
    "from": "RHYTHM · Hats",
    "to": "DRUM · Hats",
    "module": "RHYTHM",
    "dest": "DrumHatTrig",
    "type": "gate",
    "group": "extra",
    "note": "Déclenchement euclidien."
  },
  {
    "from": "RHYTHM · Perc",
    "to": "DRUM · Perc",
    "module": "RHYTHM",
    "dest": "DrumPercTrig",
    "type": "gate",
    "group": "extra",
    "note": "Déclenchement euclidien."
  },
  {
    "from": "RANDOM · S&H",
    "to": "RANDOM · Slew In",
    "source": "SampleHold",
    "dest": "RndSlewIn",
    "type": "cv",
    "group": "extra",
    "note": "Lissage du signal échantillonné."
  }
];
function normalStatus(link,context){
  if(link.condition==='seq'&&context.keys)return 'clavier';
  if(link.condition==='seqShared'&&context.para)return 'PARA';
  if(link.condition==='seqShared'&&context.keys)return 'clavier';
  if(link.condition==='seqPara'&&!context.para)return 'inactif';
  if(link.condition==='sub'&&!context.sub)return 'inactif';
  if(link.condition==='amp'&&context.bypass)return 'bypass';
  if(link.dest&&context.routes[link.dest])return 'remplacé';
  return 'interne';
}
function normalContext(){
  return {keys:!!keyboardState?.active,para:state.para,sub:!!state.switches['VCO 1:Sub'],bypass:!!state.switches['VCA:Bypass'],routes:state.routes};
}
const normalColors={audio:'#57c9f5',cv:'#f1ba55',gate:'#66e5a1'};
function normalAnchor(link,output){
  if(output){
    if(link.source)return $(`.out-jack[data-source="${CSS.escape(link.source)}"]`);
    return $(`.module[data-module="${CSS.escape(link.module)}"] h2`);
  }
  if(link.dest)return $(`.in-jack[data-dest="${CSS.escape(link.dest)}"]`);
  if(link.targetParam)return $(`input[data-param="${CSS.escape(link.targetParam)}"]`)?.closest('.control')?.querySelector('label');
  return $(`.module[data-module="${CSS.escape(link.targetModule)}"] h2`);
}
function renderNormalGuide(context){
  const list=$('#normalRouteList');if(!list)return;
  list.replaceChildren();
  $('#normalNoteSource').textContent=context.keys
    ? 'Clavier : hauteur et gate internes vers VCO 1 / ENV ; '+(context.para?'VCO 2 sur séquenceur (PARA).':'VCO 2 suit aussi le clavier.')
    : 'Séquenceur : hauteur interne vers les VCO et gate vers ENV, sauf patch Gate. La note de test prend temporairement priorité.';
  for(const link of NORMAL_LINKS){
    const status=normalStatus(link,context);
    const li=document.createElement('li');li.className='normal-route';li.dataset.status=status;
    const type=document.createElement('span');type.className='signal-tag '+link.type;type.textContent={audio:'Audio',cv:'CV',gate:'Gate'}[link.type];
    const label=document.createElement('span');label.textContent=link.from+' → '+link.to;
    const badge=document.createElement('small');badge.textContent=status;
    if(status==='remplacé'){const source=sourceMeta[context.routes[link.dest]];if(source)badge.textContent='remplacé par '+source.module+' · '+source.label;}
    const note=document.createElement('small');note.className='normal-note';note.textContent=link.note;
    li.append(type,label,badge,note);list.append(li);
  }
}
function drawNormalLinks(svg,rr){
  const context=normalContext();renderNormalGuide(context);
  const mode=$('#normalCableMode')?.value||'core';if(mode==='off')return;
  for(const link of NORMAL_LINKS){
    if(mode==='core'&&link.group!=='core'||normalStatus(link,context)!=='interne')continue;
    const a=normalAnchor(link,true),b=normalAnchor(link,false);if(!a||!b)continue;
    const ar=a.getBoundingClientRect(),br=b.getBoundingClientRect();
    const x1=ar.left-rr.left+ar.width/2,y1=ar.top-rr.top+ar.height/2,x2=br.left-rr.left+br.width/2,y2=br.top-rr.top+br.height/2;
    const mid=(x1+x2)/2, bend=Math.abs(y2-y1)<18?Math.min(y1,y2)-20:(y1+y2)/2;
    const path=document.createElementNS('http://www.w3.org/2000/svg','path');
    path.setAttribute('d',`M ${x1} ${y1} C ${mid} ${bend}, ${mid} ${bend}, ${x2} ${y2}`);
    path.setAttribute('class','normal-cable');path.setAttribute('stroke',normalColors[link.type]);svg.append(path);
    const dot=document.createElementNS('http://www.w3.org/2000/svg','circle');dot.setAttribute('cx',x2);dot.setAttribute('cy',y2);dot.setAttribute('r','3');dot.setAttribute('fill',normalColors[link.type]);dot.setAttribute('opacity','.8');svg.append(dot);
  }
}

function drawCables(){
  const svg=$('#cableLayer'),rack=$('#rack'),rr=rack.getBoundingClientRect();
  const w=rack.scrollWidth,h=rack.scrollHeight;svg.setAttribute('width',w);svg.setAttribute('height',h);svg.setAttribute('viewBox',`0 0 ${w} ${h}`);svg.innerHTML='';
  drawNormalLinks(svg,rr);
  const palette=['#ff4e5b','#f4a900','#34d399','#22b8f0','#b072ff','#ff7bd5','#e5ec5b','#ff8b45'];
  for(const [dest,source] of Object.entries(state.routes)){
    const a=$(`.out-jack[data-source="${CSS.escape(source)}"]`),b=$(`.in-jack[data-dest="${CSS.escape(dest)}"]`);if(!a||!b)continue;
    const ar=a.getBoundingClientRect(),br=b.getBoundingClientRect();
    const x1=ar.left-rr.left+ar.width/2,y1=ar.top-rr.top+ar.height/2,x2=br.left-rr.left+br.width/2,y2=br.top-rr.top+br.height/2;
    const sag=Math.max(55,Math.abs(x2-x1)*.16+Math.abs(y2-y1)*.12),cy=Math.max(y1,y2)+sag;
    const d=`M ${x1} ${y1} C ${x1} ${cy}, ${x2} ${cy}, ${x2} ${y2}`;
    const shadow=document.createElementNS('http://www.w3.org/2000/svg','path');shadow.setAttribute('d',d);shadow.setAttribute('class','cable-shadow');svg.append(shadow);
    const path=document.createElementNS('http://www.w3.org/2000/svg','path');path.setAttribute('d',d);path.setAttribute('class','cable');path.setAttribute('stroke',palette[(sourceMeta[source]?.id||0)%palette.length]);svg.append(path);
  }
}

function buildMaster(el){
  el.innerHTML+=`<div class="master-display"><div><div id="masterScreen">SYNTHÉ RC4</div><small>FFT · PATCH · SÉQUENCEUR</small></div></div>
  <div class="master-buttons"><button data-master="run">RUN</button><button data-master="stop">STOP</button><button data-master="rec">REC</button><button data-master="page">PAGE</button><button data-master="reset">SHIFT</button><button data-master="para">F1</button><button data-master="f2">F2</button></div>`;
  const volume=buildControl('Volume','Master');el.append(volume);
  $$('.master-buttons button',el).forEach(b=>b.addEventListener('click',()=>masterAction(b.dataset.master)));
}
function masterAction(a){
  if(a==='run'||a==='stop'||a==='reset'||a==='para')transport(a);
  else if(a==='rec')toggleRecording();
  else if(a==='page')$('#masterScreen').textContent=['SYNTHÉ RC4','PATCH MATRIX','ANALYSEUR','SÉQUENCEUR'][Math.floor(Math.random()*4)];
}
function transport(action){post({type:'transport',action});if(action==='run')state.running=true;if(action==='stop')state.running=false;if(action==='para')state.para=!state.para;if(action==='reset')state.currentStep=0;updateStepLights();$('#paraButton').classList.toggle('active',state.para);drawCables()}

function applyPreset(name){
  const pr=PRESETS[name];if(!pr)return;
  state.params={...DEFAULTS,...pr.params};state.switches={...pr.switches};state.routes={...pr.routes};state.stepModes=[...pr.modes];state.para=!!pr.para;state.running=!(keyboardState?.active);
  $$('input[data-param]').forEach(i=>{i.value=state.params[i.dataset.param];updateControlDisplay(i.closest('.control'),i.dataset.param,+i.value)});
  $$('.switch').forEach(b=>b.classList.toggle('active',!!state.switches[b.dataset.switch]));
  sendFullState();post({type:'transport',action:state.running?'run':'stop'});updateRoutes();updateStepLights();drawCables();
  $('#patchHint').textContent=`Patch « ${name} » chargé.`;
}
function varyPreset(){
  const targets=['Cutoff','Resonance','Drive','DelayTime','DelayFeedback','ChorusDepth','Lfo1Rate','Lfo2Rate','Swing','GateLength'];
  for(const p of targets)setParam(p,clamp(state.params[p]+(Math.random()-.5)*.16));
  for(let i=0;i<16;i++)if(Math.random()<.25)setParam(`SeqStep${i+1}`,clamp(state.params[`SeqStep${i+1}`]+(Math.random()-.5)*.18));
}

function updateMeters(taps,peak){
  const db=peak>1e-6?20*Math.log10(peak):-Infinity;$('#peakText').textContent=Number.isFinite(db)?`${db.toFixed(1)} dBFS`:'−∞ dBFS';
  $$('.tap-fill').forEach((el,i)=>el.style.width=`${clamp(Math.abs(taps[i]||0))*100}%`);
}
function setupMeters(){const names=['VCO1','VCO2','MIX','DRIVE','VCF','VCA','FX','MASTER'];$('#tapMeters').innerHTML=names.map(n=>`<div class="tap">${n}<div class="tap-bar"><div class="tap-fill"></div></div></div>`).join('')}
function drawScope(){
  if(!analyser)return;requestAnimationFrame(drawScope);analyser.getByteTimeDomainData(timeData);analyser.getByteFrequencyData(freqData);
  const c=$('#scope'),ctx=c.getContext('2d'),w=c.width,h=c.height,mid=w*.53;ctx.fillStyle='#05080c';ctx.fillRect(0,0,w,h);
  ctx.strokeStyle='#18232d';ctx.lineWidth=1;for(let y=0;y<h;y+=35){ctx.beginPath();ctx.moveTo(0,y+.5);ctx.lineTo(w,y+.5);ctx.stroke()}for(let x=0;x<w;x+=92){ctx.beginPath();ctx.moveTo(x+.5,0);ctx.lineTo(x+.5,h);ctx.stroke()}
  ctx.strokeStyle='#18b7ef';ctx.lineWidth=2;ctx.beginPath();for(let i=0;i<timeData.length;i++){const x=i/(timeData.length-1)*(mid-10),y=(timeData[i]/255)*h;i?ctx.lineTo(x,y):ctx.moveTo(x,y)}ctx.stroke();
  ctx.strokeStyle='#f4a900';ctx.beginPath();const bins=Math.floor(freqData.length*.62);for(let i=0;i<bins;i++){const x=mid+i/(bins-1)*(w-mid),y=h-(freqData[i]/255)*h*.92;i?ctx.lineTo(x,y):ctx.moveTo(x,y)}ctx.stroke();
  ctx.fillStyle='#70808f';ctx.font='12px Segoe UI';ctx.fillText('OSCILLOSCOPE',10,17);ctx.fillText('SPECTRE',mid+8,17);
}

function toggleRecording(){
  if(!audioCtx){startAudio().then(()=>toggleRecording());return}
  recording=!recording;const b=$('#recordButton');b.classList.toggle('danger',recording);b.textContent=recording?'■ ARRÊTER ET SAUVER':'● ENREGISTRER WAV';
  if(recording){recL=[];recR=[]}else exportWav();
}
function exportWav(){
  const left=concatFloat32(recL),right=concatFloat32(recR);if(!left.length)return;
  const buffer=new ArrayBuffer(44+left.length*4),view=new DataView(buffer);writeStr(view,0,'RIFF');view.setUint32(4,36+left.length*4,true);writeStr(view,8,'WAVE');writeStr(view,12,'fmt ');view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,2,true);view.setUint32(24,audioCtx.sampleRate,true);view.setUint32(28,audioCtx.sampleRate*4,true);view.setUint16(32,4,true);view.setUint16(34,16,true);writeStr(view,36,'data');view.setUint32(40,left.length*4,true);
  let o=44;for(let i=0;i<left.length;i++){view.setInt16(o,Math.max(-32768,Math.min(32767,left[i]*32767)),true);o+=2;view.setInt16(o,Math.max(-32768,Math.min(32767,right[i]*32767)),true);o+=2}
  download(new Blob([view],{type:'audio/wav'}),`synthe_rc4_${new Date().toISOString().replace(/[:.]/g,'-')}.wav`);
}
function concatFloat32(chunks){const n=chunks.reduce((a,c)=>a+c.length,0),out=new Float32Array(n);let o=0;for(const c of chunks){out.set(c,o);o+=c.length}return out}
function writeStr(v,o,s){for(let i=0;i<s.length;i++)v.setUint8(o+i,s.charCodeAt(i))}
function download(blob,name){const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}

function exportState(){download(new Blob([JSON.stringify({...state,selectedSource:null,currentStep:0},null,2)],{type:'application/json'}),'patch_synthe_rc4.json')}
async function importState(file){
  const data=JSON.parse(await file.text());state.params={...DEFAULTS};for(const [k,v] of Object.entries(data.params||{}))if(k in DEFAULTS&&Number.isFinite(Number(v)))state.params[k]=clamp(Number(v));state.switches={...data.switches};if('VCF:24 dB' in state.switches){state.switches['VCF:3 poles']=!!state.switches['VCF:24 dB'];delete state.switches['VCF:24 dB'];}state.routes=Object.fromEntries(Object.entries(data.routes||{}).filter(([d,s])=>destMeta[d]&&sourceMeta[s]&&compatible(sourceMeta[s].type,destMeta[d].accepted)));state.stepModes=(data.stepModes||state.stepModes).slice(0,16);state.para=!!data.para;state.model='strict';
  $$('input[data-param]').forEach(i=>{i.value=state.params[i.dataset.param];updateControlDisplay(i.closest('.control'),i.dataset.param,+i.value)});$$('.switch').forEach(b=>b.classList.toggle('active',!!state.switches[b.dataset.switch]));$('#modelSelect').value=state.model;sendFullState();refreshModelWarnings();updateRoutes();updateStepLights();drawCables();
}

function setupKeyboard(){
  const {Keyboard}=globalThis.PatchcoreMidi;
  const names=['Do','Do♯','Ré','Ré♯','Mi','Fa','Fa♯','Sol','Sol♯','La','La♯','Si'];
  const noteName=n=>`${names[n%12]}${Math.floor(n/12)-1}`;
  const keyboard=new Keyboard(v=>{
    const sourceChanged=!!keyboardState?.active!==!!v.active;
    keyboardState=v;post({type:'keyboard',values:v});if(sourceChanged)drawCables();
    $('#midiReadout').textContent=`${v.gate?noteName(v.note)+' · '+v.freq.toFixed(2)+' Hz · vélocité '+Math.round(v.velocity*127):'Aucune note active'} · ${v.held.length} touche(s) · Pitch ${v.expressive?(v.bend*2).toFixed(2)+' demi-tons':'RC4'} · Mod ${Math.round(v.mod*127)}${v.sustain?' · Sustain':''}`;
    for(const key of $$('.piano-key'))key.classList.toggle('playing',v.held.includes(+key.dataset.note));
  });
  let access=null,input=null,selectedId='',connecting=false;
  const channel=$('#midiChannel'),source=$('#keyboardSource'),profile=$('#keyboardProfile');
  for(let i=0;i<16;i++)channel.add(new Option(String(i+1),String(i)));
  function selectKeyboard(){if(source.value!=='keys'){source.value='keys';activate();}}
  function activate(){const active=source.value==='keys';keyboard.setActive(active);$('#testGate').disabled=active;if(active){post({type:'manual',values:{active:false,gate:false}});transport('stop');if(state.para)transport('para');} }
  source.addEventListener('change',()=>{activate();if(keyboard.active)startAudioSafe();});
  profile.addEventListener('change',()=>{keyboard.setExpressive(profile.value==='expressive');$('#midiHint').textContent=keyboard.expressive?'Prototype expressif : vélocité, molette ±2 demi-tons, modulation LFO1 jusqu’à ±1 demi-ton, sustain. Extension logicielle non portée sur ESP32.':'RC4 : hauteur/gate selon le chemin manuel du firmware. Vélocité, pitch bend, modulation et sustain non utilisés. RUN : rythmes/séquenceur ; PARA : VCO 2 au séquenceur.';});
  channel.addEventListener('change',()=>keyboard.setChannel(+channel.value));
  $('#midiPanic').addEventListener('click',()=>keyboard.reset());
  function selectInput(id){if(input)input.onmidimessage=null;input=null;keyboard.reset();selectedId=id;const candidate=access?.inputs.get(id);if(candidate?.state==='connected'){input=candidate;input.onmidimessage=e=>{if(input!==candidate)return;keyboard.message(e.data);};$('#midiStatus').textContent='Connecté : '+(candidate.name||candidate.id);}else $('#midiStatus').textContent='Aucun clavier sélectionné';}
  function refreshInputs(auto=false){if(!access)return;const list=[...access.inputs.values()].filter(p=>p.state==='connected');const sel=$('#midiInput');sel.replaceChildren(new Option('— Choisir un clavier —',''));for(const p of list)sel.add(new Option([p.manufacturer,p.name].filter(Boolean).join(' · ')||p.id,p.id));if(selectedId&&list.some(p=>p.id===selectedId)){sel.value=selectedId;if(!input||input.state!=='connected')selectInput(selectedId);}else{if(input)selectInput('');if(auto&&list.length===1){sel.value=list[0].id;selectInput(sel.value);}else{sel.value='';$('#midiStatus').textContent=list.length?'Choisir le clavier MIDI':'Aucun périphérique MIDI détecté';}}}
  $('#midiInput').addEventListener('change',e=>{selectInput(e.target.value);if(input){selectKeyboard();startAudioSafe();}});
  $('#midiConnect').addEventListener('click',async()=>{if(connecting)return;if(!navigator.requestMIDIAccess){$('#midiStatus').textContent='Web MIDI indisponible : ouvrir Chrome ou Edge sur localhost';return;}connecting=true;try{selectKeyboard();const audio=startAudioSafe();access=await navigator.requestMIDIAccess({sysex:false});access.onstatechange=()=>refreshInputs();refreshInputs(true);await audio;}catch(e){$('#midiStatus').textContent='MIDI refusé ou indisponible : '+e.message;}finally{connecting=false;}});
  const piano=$('#virtualKeys'),black=n=>[1,3,6,8,10].includes(n%12),whiteCount=29;let whites=0;
  for(let n=36;n<=84;n++){const key=document.createElement('button');const isBlack=black(n);key.type='button';key.className='piano-key '+(isBlack?'black':'white');key.dataset.note=n;key.setAttribute('aria-label',noteName(n));key.style.width=(100/whiteCount*(isBlack?.62:1))+'%';key.style.left=(100/whiteCount*(isBlack?whites-.31:whites))+'%';if(!isBlack)whites++;key.textContent=n%12===0?noteName(n):'';let pointerIds=new Set();key.addEventListener('pointerdown',e=>{if(e.button!==0)return;e.preventDefault();key.setPointerCapture(e.pointerId);pointerIds.add(e.pointerId);selectKeyboard();keyboard.on(n,100,0,'virtual:'+e.pointerId);startAudioSafe();});const off=e=>{if(pointerIds.delete(e.pointerId))keyboard.off(n,0,'virtual:'+e.pointerId);};key.addEventListener('pointerup',off);key.addEventListener('pointercancel',off);key.addEventListener('lostpointercapture',off);piano.append(key);}
  const pcMap={KeyQ:0,Digit2:1,KeyW:2,Digit3:3,KeyE:4,KeyR:5,Digit5:6,KeyT:7,Digit6:8,KeyY:9,Digit7:10,KeyU:11,KeyI:12,Digit9:13,KeyO:14,Digit0:15,KeyP:16};const pcHeld=new Map();
  window.addEventListener('keydown',e=>{if(!$('#pcKeys').checked||e.repeat||e.ctrlKey||e.altKey||e.metaKey||e.shiftKey||e.target?.closest?.('input,select,textarea,button,[contenteditable=true],[role=slider]')||!(e.code in pcMap))return;e.preventDefault();const n=+$('#pcOctave').value+pcMap[e.code];selectKeyboard();pcHeld.set(e.code,n);keyboard.on(n,100,0,'pc');startAudioSafe();});
  window.addEventListener('keyup',e=>{if(pcHeld.has(e.code)){keyboard.off(pcHeld.get(e.code),0,'pc');pcHeld.delete(e.code);}});
  $('#pcKeys').addEventListener('change',()=>{pcHeld.clear();keyboard.releaseSource('pc');});
  window.addEventListener('blur',()=>{pcHeld.clear();keyboard.reset();});document.addEventListener('visibilitychange',()=>{if(document.hidden){pcHeld.clear();keyboard.reset();}});
  keyboard.emit();
}

function init(){
  createRack();refreshModelWarnings();setupMeters();updateRoutes();updateStepLights();
  const sel=$('#presetSelect');Object.keys(PRESETS).forEach(n=>sel.add(new Option(n,n)));
  $('#normalCableMode').addEventListener('change',drawCables);
  $('#audioStart').addEventListener('click',startAudioSafe);$('#loadPreset').addEventListener('click',()=>applyPreset(sel.value));$('#randomizePreset').addEventListener('click',varyPreset);
  $('#clearPatch').addEventListener('click',()=>{for(const d of Object.keys(state.routes))post({type:'route',dest:d,source:'None'});state.routes={};updateRoutes();drawCables()});
  $('#cancelCable').addEventListener('click',()=>{state.selectedSource=null;$$('.jack.selected').forEach(x=>x.classList.remove('selected'));$('#patchHint').textContent='Cliquez une sortie jaune, puis une entrée bleue.'});
  $$('[data-transport]').forEach(b=>b.addEventListener('click',()=>transport(b.dataset.transport)));
  $('#modelSelect').addEventListener('change',e=>{state.model=e.target.value;sendFullState();refreshModelWarnings()});
  $('#saveState').addEventListener('click',exportState);$('#loadState').addEventListener('change',e=>e.target.files[0]&&importState(e.target.files[0]));$('#recordButton').addEventListener('click',toggleRecording);
  const gate=$('#testGate');const note=()=>+$('#testNote').value;let testHeld=false,testTimer=null;const down=()=>{if(keyboardState?.active)return;clearTimeout(testTimer);testHeld=true;gate.classList.add('active');startAudio().then(()=>{if(testHeld&&!keyboardState?.active)post({type:'manual',values:{active:true,gate:true,freq:note(),velocity:1}})}).catch(console.error)};const up=()=>{testHeld=false;post({type:'manual',values:{gate:false}});clearTimeout(testTimer);testTimer=setTimeout(()=>post({type:'manual',values:{active:false}}),500);gate.classList.remove('active')};gate.addEventListener('pointerdown',down);gate.addEventListener('pointerup',up);gate.addEventListener('pointercancel',up);gate.addEventListener('pointerleave',e=>{if(e.buttons)up()});window.addEventListener('blur',up);
  addEventListener('resize',drawCables);$('#rackViewport').addEventListener('scroll',drawCables,{passive:true});
  applyPreset('Basse de démonstration RC4');setupKeyboard();setTimeout(drawCables,100);
}

init();
