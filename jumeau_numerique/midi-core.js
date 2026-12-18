/* MIDI 1.0 keyboard adapter, independent of DOM and audio engine. */
(function(root){
  'use strict';
  const hz=n=>440*Math.pow(2,(n-69)/12);
  class Keyboard {
    constructor(change=()=>{}){this.change=change;this.active=false;this.expressive=false;this.channel=-1;this.notes=new Map();this.pedals=new Array(16).fill(false);this.bends=new Array(16).fill(0);this.mods=new Array(16).fill(0);this.last={note:60,velocity:1,ch:0};}
    snapshot(){const held=[...this.notes.values()];const n=held.at(-1)||this.last;const bend=this.expressive?this.bends[n.ch]:0;return {active:this.active,gate:held.length>0,note:n.note,freq:hz(n.note+2*bend),velocity:n.velocity,mod:this.expressive?this.mods[n.ch]:0,expressive:this.expressive,held:held.map(x=>x.note),bend,sustain:this.pedals.some(Boolean)};}
    emit(){this.change(this.snapshot());}
    reset(){this.notes.clear();this.pedals.fill(false);this.bends.fill(0);this.mods.fill(0);this.emit();}
    setActive(v){this.active=!!v;this.reset();}
    setExpressive(v){this.expressive=!!v;this.reset();}
    setChannel(v){this.channel=v;this.reset();}
    on(note,vel,ch=0,source='midi'){if(!this.active||note<0||note>127||vel<=0)return;const key=`${source}:${ch}:${note}`;const n={note,velocity:Math.min(1,vel/127),ch,source,down:true};this.notes.delete(key);this.notes.set(key,n);this.last=n;this.emit();}
    off(note,ch=0,source='midi'){const key=`${source}:${ch}:${note}`,n=this.notes.get(key);if(!n)return;if(this.expressive&&source==='midi'&&this.pedals[ch])n.down=false;else this.notes.delete(key);const last=[...this.notes.values()].at(-1);if(last)this.last=last;this.emit();}
    releaseSource(source){for(const [k,n] of this.notes)if(n.source===source)this.notes.delete(k);const last=[...this.notes.values()].at(-1);if(last)this.last=last;this.emit();}
    message(data){if(!this.active||!data||data.length<3)return;const [status,a,b]=data;if(status<0x80||status>=0xf0||a>127||b>127)return;const ch=status&15;if(this.channel!==-1&&ch!==this.channel)return;switch(status&0xf0){
      case 0x90: b?this.on(a,b,ch):this.off(a,ch);break;
      case 0x80: this.off(a,ch);break;
      case 0xe0: if(this.expressive){const n=(b<<7)|a;this.bends[ch]=(n-8192)/(n>=8192?8191:8192);this.emit();}break;
      case 0xb0:
        if(a===120||a===123){for(const [k,n] of this.notes)if(n.source==='midi'&&n.ch===ch)this.notes.delete(k);this.pedals[ch]=false;const last=[...this.notes.values()].at(-1);if(last)this.last=last;this.emit();}
        else if(a===121){this.pedals[ch]=false;this.bends[ch]=0;this.mods[ch]=0;for(const [k,n] of this.notes)if(n.source==='midi'&&n.ch===ch&&!n.down)this.notes.delete(k);const last=[...this.notes.values()].at(-1);if(last)this.last=last;this.emit();}
        else if(this.expressive&&a===1){this.mods[ch]=b/127;this.emit();}
        else if(this.expressive&&a===64){this.pedals[ch]=b>=64;if(!this.pedals[ch])for(const [k,n] of this.notes)if(n.source==='midi'&&n.ch===ch&&!n.down)this.notes.delete(k);const last=[...this.notes.values()].at(-1);if(last)this.last=last;this.emit();}break;
    }}
  }
  root.PatchcoreMidi={Keyboard,hz};
  if(typeof module!=='undefined')module.exports=root.PatchcoreMidi;
})(globalThis);
