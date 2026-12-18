/* NicoSynth Performance: deterministic pitch/pattern logic shared by contract
 * with firmware/main/performance.hpp. No audio or DOM dependency. */
(function(root){
  'use strict';
  const RIFF=[0,0,12,7,0,3,7,99,0,12,7,3,0,99,10,7];
  const MASKS=[0xfff,0xab5,0x5ad,0x4a9];
  const MODES=['direct','scale','arp','chord','riff','sequence','random'];
  const clamp=(n,lo,hi)=>Math.min(hi,Math.max(lo,n));
  const integer=(n,lo,hi,def)=>Number.isFinite(Number(n))?clamp(Math.round(Number(n)),lo,hi):def;
  const defaults=()=>({mode:'direct',scale:2,tonic:0,order:0,octaves:2,length:16,gate:55,swing:0,bpm:120,hold:false,pattern:RIFF.slice()});
  function normalize(v={}){
    const c=defaults();
    c.mode=MODES.includes(v.mode)?v.mode:c.mode;
    for(const [k,lo,hi] of [['scale',0,3],['tonic',0,11],['order',0,2],['octaves',1,3],['length',1,16],['gate',5,95],['swing',0,50],['bpm',30,300]])c[k]=integer(v[k],lo,hi,c[k]);
    c.hold=v.hold===true;
    if(Array.isArray(v.pattern))c.pattern=c.pattern.map((n,i)=>Number(v.pattern[i])===99?99:integer(v.pattern[i],-24,24,n));
    return c;
  }
  function quantize(n,c){
    n=clamp(n,0,127);
    const valid=p=>p>=0&&p<=127&&((MASKS[c.scale]>>( (p+12-c.tonic)%12))&1);
    for(let d=0;d<12;d++){if(valid(n-d))return n-d;if(valid(n+d))return n+d;}return n;
  }
  function mix(x){x^=x>>>16;x=Math.imul(x,0x7feb352d);x^=x>>>15;x=Math.imul(x,0x846ca68b);x^=x>>>16;return x>>>0;}
  function stepNote(c,held,root,step){
    if(root<0)return -1;
    if(c.mode==='direct')return clamp(root,0,127);
    if(c.mode==='scale')return quantize(root,c);
    if(c.mode==='arp'||c.mode==='chord'){
      let notes=new Set(),add=n=>{if(n>=0&&n<=127)notes.add(quantize(n,c));};
      for(let o=0;o<c.octaves;o++){
        if(c.mode==='chord'){
          let base=quantize(root,c),third=base,fifth;
          for(let d=0;d<2;d++)do{third++;}while(third<=127&&quantize(third,c)!==third);
          fifth=third;for(let d=0;d<2;d++)do{fifth++;}while(fifth<=127&&quantize(fifth,c)!==fifth);
          for(let n of [base,third,fifth])add(n+12*o);
        }else for(let n of held.length?held:[root])add(n+12*o);
      }
      notes=[...notes].sort((a,b)=>a-b);let len=notes.length;if(!len)return -1;
      let i=step%len;if(c.order===1)i=len-1-i;
      if(c.order===2&&len>1){let p=2*(len-1);i=step%p;if(i>=len)i=p-i;}return notes[i];
    }
    if(c.mode==='random')return quantize(root+mix((step+0x9e3779b9)>>>0)%(c.octaves*12),c);
    const off=c.mode==='riff'?RIFF[step%RIFF.length]:c.pattern[step%c.length];
    return off===99?-1:quantize(root+off,c);
  }
  function stepUs(c,step){let base=Math.floor(15000000/c.bpm),d=Math.floor(base*c.swing/100);return step%2?base-d:base+d;}
  const gateUs=(c,d)=>Math.floor(d*c.gate/100);
  const cvCode=v=>Math.floor((clamp(v,0,127)*4095+63)/127);
  // Scheduler: one sounding note; never catch up in bursts after a suspended tab.
  class Player{
    constructor(emit=()=>{},onStep=()=>{}){this.emit=emit;this.onStep=onStep;this.config=defaults();this.input=null;this.reset();}
    reset(){this.root=-1;this.held=[];this.step=0;this.next=null;this.off=null;this.note=-1;this.input=null;}
    setConfig(v){this.stop();this.config=normalize(v);}
    stop(){if(this.input)this.emit({...this.input,gate:false});this.reset();this.onStep(-1);}
    update(v,now){
      const c=this.config,prev=this.input;this.input=v;
      if(c.mode==='direct'){this.emit(v);return;}
      if(!v.active){this.stop();this.emit(v);return;}
      if(c.mode==='scale'){this.emit({...v,note:quantize(v.note,c),freq:440*2**((quantize(v.note,c)+2*(v.bend||0)-69)/12)});return;}
      if(v.held.length){this.root=v.note;this.held=v.held.slice();if(this.next===null){this.step=0;this.next=now;}}
      else if(!c.hold){this.stop();this.emit({...v,gate:false});return;}
      // Preserve current note while expression changes or a new root transposes the next step.
      if(prev&&this.off!==null&&this.note>=0)this.output(true);
      this.tick(now);
    }
    output(gate){if(!this.input)return;const v=this.input,n=this.note>=0?this.note:v.note;
      this.emit({...v,note:n,gate,freq:440*2**((n+2*(v.bend||0)-69)/12)});
    }
    tick(now){
      if(this.off!==null&&now>=this.off){this.output(false);this.off=null;}
      if(this.next===null||now<this.next||this.root<0)return;
      if(this.off!==null){this.output(false);this.off=null;}
      let duration=stepUs(this.config,this.step);
      this.note=stepNote(this.config,this.held,this.root,this.step);
      this.onStep(this.step,this.note);this.step=(this.step+1)>>>0;
      if(this.note>=0){this.output(true);this.off=now+gateUs(this.config,duration);}
      else this.output(false);
      this.next=Math.max(this.next+duration,now+1);
      if(this.next-now<duration/2)this.next=now+duration;
    }
  }
  root.NicoPerformance={RIFF,MASKS,MODES,defaults,normalize,quantize,stepNote,stepUs,gateUs,cvCode,Player};
  if(typeof module!=='undefined')module.exports=root.NicoPerformance;
})(globalThis);
