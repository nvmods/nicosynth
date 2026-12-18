/*
 * Jumeau numérique PATCHCORE RC4.1
 * Moteur AudioWorklet inspiré du firmware ESP32-S3 fourni dans le projet.
 * Le moteur ne dépend d'aucune bibliothèque externe.
 */

const SOURCE_TYPES = Object.freeze({"Vco1Saw": "Audio", "Vco1Pulse": "Audio", "Vco2Saw": "Audio", "Vco2Pulse": "Audio", "Noise": "Audio", "VcfOut": "Audio", "VcaOut": "Audio", "DriveOut": "Audio", "FxOut": "Audio", "EnvVcf": "Modulation", "EnvVca": "Modulation", "Lfo1": "Modulation", "Lfo2": "Modulation", "SeqCv": "Modulation", "SeqGate": "Gate", "Velocity": "Modulation", "Vco1Sub": "Audio", "MixOut": "Audio", "SampleHold": "Modulation", "RandomOut": "Modulation", "SlewOut": "Modulation", "AttenAOut": "Modulation", "AttenBOut": "Modulation", "CvMixOut": "Modulation", "SeqCv2": "Modulation", "SeqGate2": "Gate", "SeqAccent": "Gate", "ClockOut": "Gate", "KickOut": "Audio", "SnareOut": "Audio", "HatsOut": "Audio", "PercOut": "Audio", "CvInA": "Modulation", "CvInB": "Modulation", "CvInC": "Modulation", "CvInD": "Modulation"});
const DEST_TYPES = Object.freeze({"Vco1PitchMod": "Modulation", "Vco1PwmMod": "Modulation", "Vco1FmMod": "AnySignal", "Vco1SyncIn": "GateOrAudio", "Vco2PitchMod": "Modulation", "Vco2PwmMod": "Modulation", "Vco2FmMod": "AnySignal", "Vco2SyncIn": "GateOrAudio", "VcfAudioIn": "Audio", "VcfCutoffMod": "Modulation", "VcfResonanceMod": "Modulation", "VcfDriveMod": "Modulation", "EnvGateIn": "Gate", "EnvRetrigIn": "Gate", "EnvVelocityIn": "Modulation", "Lfo1RateMod": "Modulation", "Lfo2RateMod": "Modulation", "LfoResetIn": "Gate", "LfoClockIn": "Gate", "MixInputA": "Audio", "MixInputB": "Audio", "MixInputC": "Audio", "VcaAudioIn": "Audio", "VcaCvIn": "Modulation", "VcaGainCv": "Modulation", "SeqClockIn": "Gate", "SeqResetIn": "Gate", "SeqTransposeIn": "Modulation", "SeqLenCv": "Modulation", "SeqSlideCv": "Modulation", "SeqTranspose2In": "Modulation", "FxAudioIn": "Audio", "DelayTimeMod": "Modulation", "DelayFeedbackMod": "Modulation", "ChorusDepthMod": "Modulation", "RndTrigIn": "Gate", "RndSampleIn": "AnySignal", "RndSlewIn": "Modulation", "DrumKickTrig": "Gate", "DrumSnareTrig": "Gate", "DrumHatTrig": "Gate", "DrumPercTrig": "Gate", "EucClockIn": "Gate", "EucResetIn": "Gate", "EucFillCv": "Modulation", "LoopRecTrig": "Gate", "LoopPlayTrig": "Gate", "LoopOverdubTrig": "Gate", "LoopClearTrig": "Gate", "CvOutSrcA": "AnySignal", "CvOutSrcB": "AnySignal", "CvOutSrcC": "AnySignal", "CvOutSrcD": "AnySignal", "UtilAttenAIn": "AnySignal", "UtilAttenBIn": "AnySignal", "UtilMixAIn": "Modulation", "UtilMixBIn": "Modulation"});
const compatibleRoute = (d,s) => !!DEST_TYPES[d] && (s === "None" || (!!SOURCE_TYPES[s] && (DEST_TYPES[d] === "AnySignal" || DEST_TYPES[d] === SOURCE_TYPES[s] || (DEST_TYPES[d] === "GateOrAudio" && ["Gate","Audio"].includes(SOURCE_TYPES[s])))));
const cppRound = x => Math.sign(x)*Math.floor(Math.abs(x)+.5);
const finite01 = (v, fallback) => Number.isFinite(Number(v)) ? clamp(Number(v)) : fallback;
const cvInput = (raw,gain,attenuate,quantize) => { let v=clamp((clamp(raw)-.5)*2.2*clamp(gain)*2*(attenuate?.5:1),-1,1); return quantize?cppRound(v*60)/60:v; };
const cvOutput = (signal,offset,unipolar) => {const normalized=clamp(signal+bipolar(offset),unipolar?0:-1,1); const code=cppRound((normalized*.5+.5)*4000);return {normalized,code,volts:code*.0025-5}; };
const TAU = Math.PI * 2;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const bipolar = (x) => x * 2 - 1;

const SOURCE = Object.freeze({
  None: 0, Vco1Saw: 1, Vco1Pulse: 2, Vco2Saw: 3, Vco2Pulse: 4,
  Noise: 5, VcfOut: 6, VcaOut: 7, DriveOut: 8, FxOut: 9,
  EnvVcf: 10, EnvVca: 11, Lfo1: 12, Lfo2: 13, SeqCv: 14,
  SeqGate: 15, Velocity: 16, Vco1Sub: 17, MixOut: 18,
  SampleHold: 19, RandomOut: 20, SlewOut: 21, AttenAOut: 22,
  AttenBOut: 23, CvMixOut: 24, SeqCv2: 25, SeqGate2: 26,
  SeqAccent: 27, ClockOut: 28, KickOut: 29, SnareOut: 30,
  HatsOut: 31, PercOut: 32, CvInA:33, CvInB:34, CvInC:35, CvInD:36,
});

const DEST = Object.freeze({
  Vco1PitchMod: 1, Vco1PwmMod: 2, Vco1FmMod: 3, Vco1SyncIn: 4,
  Vco2PitchMod: 5, Vco2PwmMod: 6, Vco2FmMod: 7, Vco2SyncIn: 8,
  VcfAudioIn: 9, VcfCutoffMod: 10, VcfResonanceMod: 11, VcfDriveMod: 12,
  EnvGateIn: 13, EnvRetrigIn: 14, EnvVelocityIn: 15,
  Lfo1RateMod: 16, Lfo2RateMod: 17, LfoResetIn: 18, LfoClockIn: 19,
  MixInputA: 20, MixInputB: 21, MixInputC: 22,
  VcaAudioIn: 23, VcaCvIn: 24, VcaGainCv: 25,
  SeqClockIn: 26, SeqResetIn: 27, SeqTransposeIn: 28,
  SeqLenCv: 29, SeqSlideCv: 30, SeqTranspose2In: 31,
  FxAudioIn: 32, DelayTimeMod: 33, DelayFeedbackMod: 34, ChorusDepthMod: 35,
  RndTrigIn: 36, RndSampleIn: 37, RndSlewIn: 38,
  DrumKickTrig: 39, DrumSnareTrig: 40, DrumHatTrig: 41, DrumPercTrig: 42,
  EucClockIn: 43, EucResetIn: 44, EucFillCv: 45,
  LoopRecTrig:46, LoopPlayTrig:47, LoopOverdubTrig:48, LoopClearTrig:49,
  CvOutSrcA:50, CvOutSrcB:51, CvOutSrcC:52, CvOutSrcD:53,
  UtilAttenAIn:54, UtilAttenBIn:55, UtilMixAIn:56, UtilMixBIn:57,
});

class Rng {
  constructor() { this.s = 0x2545f491 | 0; }
  next() {
    let s = this.s | 0;
    s ^= s << 13; s ^= s >>> 17; s ^= s << 5;
    this.s = s | 0;
    return s >>> 0;
  }
  uni() { return (this.next() >>> 8) / 16777216; }
  bi() { return this.uni() * 2 - 1; }
}

class GateDetect {
  constructor() { this.high = false; }
  rising(x) {
    if (!this.high && x > 0.6) { this.high = true; return true; }
    if (this.high && x < 0.3) this.high = false;
    return false;
  }
}

class Slew {
  constructor(value = 0) { this.y = value; }
  process(target, seconds, sr) {
    if (seconds <= 1e-4) return (this.y = target);
    const step = 1 / (seconds * sr);
    const d = target - this.y;
    if (Math.abs(d) <= step) this.y = target;
    else this.y += d > 0 ? step : -step;
    return this.y;
  }
}

class OnePole {
  constructor(value = 0) { this.y = value; }
  process(x, k) { this.y += (x - this.y) * k; return this.y; }
}

class Osc {
  constructor() { this.phase = 0; this.freq = 110; this.pw = 0.5; }
  advance(sr) {
    this.phase += this.freq / sr;
    if (this.phase >= 1) { this.phase -= Math.floor(this.phase); return true; }
    return false;
  }
  hardSync() { this.phase = 0; }
  blep(t, dt) {
    if (t < dt) { t /= dt; return t + t - t * t - 1; }
    if (t > 1 - dt) { t = (t - 1) / dt; return t * t + t + t + 1; }
    return 0;
  }
  saw(sr) {
    const dt = clamp(this.freq / sr, 1e-7, 0.49);
    return (2 * this.phase - 1) - this.blep(this.phase, dt);
  }
  pulse(sr) {
    const dt = clamp(this.freq / sr, 1e-7, 0.49);
    let p = this.phase < this.pw ? 1 : -1;
    p += this.blep(this.phase, dt);
    let t2 = this.phase - this.pw; if (t2 < 0) t2 += 1;
    p -= this.blep(t2, dt);
    return p;
  }
  tri() { return 1 - 4 * Math.abs(this.phase - 0.5); }
  selected(wave, sr) { return wave < 0.333 ? this.saw(sr) : wave < 0.666 ? this.pulse(sr) : this.tri(); }
}

class ADSR {
  constructor() { this.state = 0; this.y = 0; }
  gate(on) { this.state = on ? 1 : 4; }
  retrigger() { this.state = 1; }
  idle() { return this.state === 0; }
  tick(a, d, s, r, sr, expo) {
    const aa = 0.001 + a * a * 2;
    const dd = 0.005 + d * d * 3;
    const rr = 0.005 + r * r * 4;
    switch (this.state) {
      case 1:
        this.y += ((expo ? 1.6 : 1) - this.y) / (aa * sr);
        if (this.y > 0.999) { this.y = 1; this.state = 2; }
        break;
      case 2:
        this.y += (s - this.y) / (dd * sr);
        if (Math.abs(this.y - s) < 1e-4) { this.y = s; this.state = 3; }
        break;
      case 3: this.y = s; break;
      case 4:
        this.y += -this.y / (rr * sr);
        if (this.y < 1e-5) { this.y = 0; this.state = 0; }
        break;
      default: break;
    }
    return this.y;
  }
}

class SVF {
  constructor() { this.ic1 = 0; this.ic2 = 0; this.lp = 0; this.bp = 0; this.hp = 0; }
  process(x, cutoff, res, sr) {
    cutoff = clamp(cutoff, 20, sr * 0.45);
    const g = Math.tan(Math.PI * cutoff / sr);
    const k = 2 - 1.9 * clamp(res);
    const a = 1 / (1 + k * g + g * g);
    this.hp = (x - this.ic2 - (k + g) * this.ic1) * a;
    const v1 = g * this.hp;
    this.bp = v1 + this.ic1; this.ic1 = this.bp + v1;
    const v2 = g * this.bp;
    this.lp = v2 + this.ic2; this.ic2 = this.lp + v2;
  }
  morph(m) {
    m = clamp(m);
    if (m < 0.5) { const t = m * 2; return this.lp * (1 - t) + this.bp * t; }
    const t = (m - 0.5) * 2;
    return this.bp * (1 - t) + this.hp * t;
  }
}

class DelayLine {
  constructor(size) { this.buf = new Float32Array(size); this.size = size; this.write = 0; }
  push(x) { this.buf[this.write] = x; this.write = (this.write + 1) % this.size; }
  read(delaySamples) {
    delaySamples = clamp(delaySamples, 1, this.size - 2);
    let pos = this.write - delaySamples;
    while (pos < 0) pos += this.size;
    const i0 = pos | 0, frac = pos - i0, i1 = (i0 + 1) % this.size;
    return this.buf[i0] * (1 - frac) + this.buf[i1] * frac;
  }
}

class Lfo {
  constructor() {
    this.phase = 0; this.clock = new GateDetect(); this.reset = new GateDetect();
    this.clockPeriod = 0; this.clockCount = 0; this.sh = 0;
  }
  tick(rate, wave, sync, clockIn, clocked, resetIn, rng, sr) {
    if (this.reset.rising(resetIn)) this.phase = 0;
    let hz = 0.03 + rate * rate * 30;
    if (clocked) {
      this.clockCount++;
      if (this.clock.rising(clockIn)) {
        if (this.clockCount > 4 && this.clockCount < sr * 4) this.clockPeriod = this.clockCount;
        this.clockCount = 0;
        if (sync) this.phase = 0;
      }
      if (this.clockPeriod > 1) hz = sr / this.clockPeriod;
    }
    this.phase += hz / sr;
    if (this.phase >= 1) { this.phase -= Math.floor(this.phase); this.sh = rng.bi(); }
    if (wave < 0.25) return Math.sin(TAU * this.phase);
    if (wave < 0.5) return 1 - 4 * Math.abs(this.phase - 0.5);
    if (wave < 0.75) return this.phase < 0.5 ? 1 : -1;
    return 1 - 2 * this.phase;
  }
}


class PercEnv {
  constructor(){this.y=0}
  trigger(level=1){this.y=level}
  tick(decay,sr){this.y-=this.y/Math.max(1,decay*sr)*6;if(this.y<1e-6)this.y=0;return this.y}
}
class KickDrum {
  constructor(){this.phase=0;this.amp=new PercEnv();this.pitch=new PercEnv();this.click=0}
  trigger(level=1){this.amp.trigger(level);this.pitch.trigger(Math.min(1.25,level));this.click=level;this.phase=0}
  tick(tune,decay,drive,mode909,sr){const base=35+tune*60,sweep=mode909?5:3,p=this.pitch.tick(mode909?.020:.045,sr);this.phase=(this.phase+base*(1+sweep*p)/sr)%1;const a=this.amp.tick(.08+decay*1.2,sr);this.click-=this.click/(.002*sr);if(this.click<0)this.click=0;return Math.tanh((Math.sin(TAU*this.phase)*a+this.click*.6)*(1+drive*6))}
}
class SnareDrum {
  constructor(){this.p1=0;this.p2=0;this.body=new PercEnv();this.noise=new PercEnv();this.band=new SVF()}
  trigger(level=1){this.body.trigger(level);this.noise.trigger(level)}
  tick(tune,snap,decay,bright,rng,sr){const f1=140+tune*180;this.p1=(this.p1+f1/sr)%1;this.p2=(this.p2+f1*1.47/sr)%1;const be=this.body.tick(.04+decay*.25,sr),ne=this.noise.tick(.03+decay*.45,sr);const tone=(Math.sin(TAU*this.p1)+Math.sin(TAU*this.p2)*.7)*be;this.band.process(rng.bi(),bright?4500:2200,.35,sr);return tone*(1-snap)+this.band.bp*ne*snap*2}
}
class HiHatDrum {
  constructor(){this.phase=new Float32Array(6);this.closed=new PercEnv();this.open=new PercEnv();this.hp=new SVF();this.r=[1,1.4471,1.617,1.9265,2.5028,2.6637]}
  trigger(isOpen,level=1){(isOpen?this.open:this.closed).trigger(level)}
  choke(){this.open.y*=.08}
  tick(tone,closedDec,openDec,sr){const base=260+tone*340;let sum=0;for(let i=0;i<6;i++){this.phase[i]=(this.phase[i]+base*this.r[i]/sr)%1;sum+=this.phase[i]<.5?1:-1}const e=this.closed.tick(.012+closedDec*.12,sr)+this.open.tick(.15+openDec*1.4,sr);this.hp.process(sum/6,6000+tone*3000,.1,sr);return this.hp.hp*e}
}
class PercDrum {
  constructor(){this.env=new PercEnv();this.burst=new PercEnv();this.band=new SVF();this.p1=0;this.p2=0;this.bursts=0;this.timer=0;this.level=1}
  trigger(level=1){this.env.trigger(level);this.burst.trigger(level);this.level=level;this.bursts=3;this.timer=0}
  tick(tone,decay,type,rng,sr){if(type<.5){this.timer++;if(this.bursts>0&&this.timer>.009*sr){this.burst.trigger(this.level);this.bursts--;this.timer=0}const tail=this.env.tick(.08+decay*.4,sr),b=this.burst.tick(.004,sr);this.band.process(rng.bi(),900+tone*1600,.55,sr);return this.band.bp*Math.max(tail*.45,b)}this.p1=(this.p1+(540+tone*260)/sr)%1;this.p2=(this.p2+(800+tone*380)/sr)%1;const e=this.env.tick(.05+decay*.5,sr),sq=((this.p1<.5?1:-1)+(this.p2<.5?1:-1))*.5;this.band.process(sq,2400,.6,sr);return this.band.bp*e}
}
class RhythmClock {
  constructor(){this.input=new GateDetect();this.reset()}
  reset(){this.input.high=false;this.since=0;this.period=0;this.pending=-1;this.inputEdges=0;this.events=0;this.have=false}
  tick(clock,x2,div2,swing,sr){let fire=false;if(this.pending>=0&&--this.pending<=0){this.pending=-1;fire=true}this.since++;if(!this.input.rising(clock))return fire;if(this.have&&this.since>8&&this.since<sr*8)this.period=this.since;this.have=true;this.since=0;if(x2&&div2){x2=false;div2=false}const schedule=d=>{this.events++;if(d<=1)fire=true;else this.pending=d};if(div2){const selected=(this.inputEdges++&1)===0;if(selected)schedule(swing&&(this.events&1)&&this.period>1?this.period/3:0);return fire}if(x2){schedule(0);if(this.period>1)this.pending=this.period*(swing?2/3:.5);this.events++;this.inputEdges++;return fire}schedule(swing&&(this.events&1)&&this.period>1?this.period/6:0);this.inputEdges++;return fire}
}
const euclid=(step,length,fill,rotate)=>{if(length<=0||fill<=0)return false;const i=((step-rotate)%length+length)%length;return ((i*fill)%length)<fill};

class Sequencer {
  constructor(sr, p) {
    this.sr = sr; this.p = p; this.modes = new Uint8Array(16);
    [1,1,0,2,1,0,3,1].forEach((v, i) => this.modes[i] = v);
    this.cursor = 0; this.direction = 1; this.phase = 0; this.running = true;
    this.para = false; this.resetReq = false; this.prevGate = false;
    this.clockIn = new GateDetect(); this.resetIn = new GateDetect();
    this.sinceEdge = 0; this.clockPeriod = 0; this.clockPulse = 0;
    this.glide = new Slew(0); this.glide2 = new Slew(0); this.rng = new Rng();
  }
  length(lenCv = 0) {
    const raw = clamp(this.p.SeqLength + lenCv * 0.25);
    return clamp(Math.floor(raw * 15 + 1.5), 1, 16);
  }
  directionMode() { return Math.min(3, Math.floor(clamp(this.p.SeqDirection) * 4)); }
  stepSemi(index, transpose) { return Math.round(this.p[`SeqStep${index + 1}`] * 36) + cppRound(transpose * 12); }
  hz(semi) { return 55 * Math.pow(2, semi / 12); }
  advance(c, len, dir) {
    if (dir === 0) return (c + 1) % len;
    if (dir === 1) return (c + len - 1) % len;
    if (dir === 2) {
      if (len <= 1) return 0;
      if (c + this.direction >= len) { this.direction = -1; return c - 1; }
      if (c + this.direction < 0) { this.direction = 1; return c + 1; }
      return c + this.direction;
    }
    return Math.floor(this.rng.uni() * len) % len;
  }
  tick(extClock, clocked, extReset, transpose, transpose2, lenCv = 0, slideCv = 0) {
    const len = this.length(lenCv);
    const bpm = 40 + 200 * this.p.Tempo;
    if (this.resetIn.rising(extReset) || this.resetReq) {
      this.cursor = 0; this.phase = 0; this.direction = 1; this.resetReq = false;
    }
    let edge = false;
    if (clocked) {
      this.sinceEdge++;
      if (this.clockIn.rising(extClock)) {
        if (this.sinceEdge > 8 && this.sinceEdge < this.sr * 8) this.clockPeriod = this.sinceEdge;
        this.sinceEdge = 0; edge = true;
      }
      this.phase = this.clockPeriod > 1 ? Math.min(this.sinceEdge / this.clockPeriod, 1) : 0;
    } else {
      const swing = (this.p.Swing - 0.5) * 0.66;
      const shape = (this.cursor & 1) ? (1 - swing) : (1 + swing);
      const sps = bpm / 60 * 2;
      this.phase += sps / (this.sr * Math.max(0.1, shape));
      if (this.phase >= 1) { this.phase -= 1; edge = true; }
    }
    if (edge && this.running) {
      this.cursor = this.advance(this.cursor, len, this.directionMode());
      this.clockPulse = 0.005 * this.sr;
    }
    const idx = this.cursor;
    const idx2 = (idx + Math.floor(len / 2)) % len;
    const mode = this.modes[idx], mode2 = this.modes[idx2];
    const gateLen = 0.05 + 0.9 * this.p.GateLength;
    const on = mode !== 0 && this.running, slide = mode === 3;
    const gate = on && (slide || this.phase < gateLen);
    const semi = this.stepSemi(idx, transpose);
    const slideAmount = clamp(this.p.SeqSlide + slideCv * 0.25);
    const hz = this.glide.process(this.hz(semi), slide ? 0.005 + slideAmount * 0.25 : 0, this.sr);
    const on2 = mode2 !== 0 && this.running, slide2 = mode2 === 3;
    const semi2 = this.stepSemi(idx2, transpose2);
    const hz2 = this.glide2.process(this.hz(semi2), slide2 ? 0.005 + slideAmount * 0.25 : 0, this.sr);
    let clock = 0; if (this.clockPulse > 0) { clock = 1; this.clockPulse--; }
    const out = {
      cv: clamp(semi / 60), gate: gate ? 1 : 0, accent: gate && mode === 2 ? 1 : 0,
      velocity: mode === 2 ? 1 : 0.72, frequency: hz,
      cv2: clamp(semi2 / 60), gate2: on2 && (slide2 || this.phase < gateLen) ? 1 : 0,
      frequency2: hz2, clock, step: idx, step2: idx2, bpm,
    };
    this.prevGate = gate;
    return out;
  }
}

const DEFAULT_PARAMS = {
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

class SynthV441Processor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.sr = sampleRate;
    this.p = {...DEFAULT_PARAMS};
    this.sw = {};
    this.routes = new Int16Array(58);
    this.frame = new Float32Array(37);
    this.rng = new Rng();
    this.seq = new Sequencer(this.sr, this.p);
    this.o1 = new Osc(); this.o2 = new Osc(); this.subFlip = false;
    this.ampEnv = new ADSR(); this.ampEnv2 = new ADSR(); this.filterEnv = new ADSR();
    this.filter = new SVF(); this.filter2 = new SVF();
    this.porta1 = new Slew(0); this.porta2 = new Slew(0); this.rndSlew = new Slew(0);
    this.cutSmooth = new OnePole(0);
    this.lfo1 = new Lfo(); this.lfo2 = new Lfo();
    this.envGate = new GateDetect(); this.envRetrig = new GateDetect(); this.panelRetrig = new GateDetect(); this.rndTrig = new GateDetect();
    this.sync1 = new GateDetect(); this.sync2 = new GateDetect();
    this.kick = new KickDrum(); this.snare = new SnareDrum(); this.hats = new HiHatDrum(); this.perc = new PercDrum();
    this.kickTrig = new GateDetect(); this.snareTrig = new GateDetect(); this.hatTrig = new GateDetect(); this.percTrig = new GateDetect();
    this.eucReset = new GateDetect(); this.rhythmClock = new RhythmClock(); this.eucStep = 0;
    this.delayL = new DelayLine(Math.floor(this.sr * .75));
    this.delayR = new DelayLine(Math.floor(this.sr * .75));
    this.chorusL = new DelayLine(4096); this.chorusR = new DelayLine(4096);
    this.chorusPhase = 0;
    // Filtre passe-haut à deux étages sur le départ chorus (option expérimentale).
    this.chorusHp1 = new OnePole(0); this.chorusHp2 = new OnePole(0);
    this.chorusHpK = 1-Math.exp(-TAU*180/this.sr);
    this.sampleHold = 0; this.randomValue = 0;
    this.prevGate = false; this.prevGate2 = false; this.rndPhase = 0;
    this.manual = {active:false, gate:false, freq:110, velocity:1};
    this.keyboard = {active:false,gate:false,freq:440,velocity:1,expressive:false,mod:0};
    this.model = 'strict';
    this.cvOut = Array.from({length:4},()=>cvOutput(0,.5,false));
    this.loopEdges = Array.from({length:4},()=>new GateDetect()); this.loopCommands = Array(4).fill(null); this.loopPreviousSave=false; this.loopLast=null; this.loopDispatch=0;
    this.perf={pattern:[0,0,0,0],accent:[0,0,0,0],enabled:true,fill:false,overrides:{}};
    this.meterCount = 0; this.meterPeak = 0; this.lastTaps = new Float32Array(8);
    this.port.onmessage = (e) => this.message(e.data);
  }

  message(m) {
    if (!m || typeof m !== 'object') return;
    if (m.type === 'param' && m.name in this.p) this.p[m.name] = finite01(m.value,this.p[m.name]);
    else if (m.type === 'params') Object.entries(m.values || {}).forEach(([k,v]) => { if (k in this.p) this.p[k] = finite01(v,this.p[k]); });
    else if (m.type === 'switch') this.sw[m.key] = !!m.value;
    else if (m.type === 'switches') this.sw = {...m.values};
    else if (m.type === 'route') {if(DEST[m.dest]) this.routes[DEST[m.dest]]=compatibleRoute(m.dest,m.source)?SOURCE[m.source]:0;}
    else if (m.type === 'routes') { this.routes.fill(0); Object.entries(m.values || {}).forEach(([d,s]) => {if(DEST[d] && compatibleRoute(d,s))this.routes[DEST[d]]=SOURCE[s];}); }
    else if (m.type === 'stepMode') this.seq.modes[clamp(m.index|0,0,15)] = clamp(m.mode|0,0,3);
    else if (m.type === 'stepModes') (m.values || []).slice(0,16).forEach((v,i)=>this.seq.modes[i]=clamp(v|0,0,3));
    else if (m.type === 'transport') {
      if (m.action === 'run') this.seq.running = true;
      if (m.action === 'stop') { this.seq.running = false; this.manual.gate = false; }
      if (m.action === 'reset') this.seq.resetReq = true;
      if (m.action === 'toggle') this.seq.running = !this.seq.running;
      if (m.action === 'para') this.seq.para = !this.seq.para;
    }
    else if (m.type === 'manual') {const v=m.values||{};for(const k of ['active','gate'])if(k in v)this.manual[k]=!!v[k];if(Number.isFinite(v.freq)&&v.freq>0)this.manual.freq=v.freq;if(Number.isFinite(v.velocity))this.manual.velocity=clamp(v.velocity);}
    else if(m.type==='keyboard'){const v=m.values||{};for(const k of ['active','gate','expressive'])if(k in v)this.keyboard[k]=!!v[k];if(Number.isFinite(v.freq)&&v.freq>0)this.keyboard.freq=clamp(v.freq,1,20000);if(Number.isFinite(v.velocity))this.keyboard.velocity=clamp(v.velocity);if(Number.isFinite(v.mod))this.keyboard.mod=clamp(v.mod);}
    else if(m.type==='performance'){const v=m.values||{};for(const k of ['pattern','accent'])if(Array.isArray(v[k]))this.perf[k]=Array.from({length:4},(_,i)=>(Number(v[k][i])|0)&65535);for(const k of ['enabled','fill'])if(k in v)this.perf[k]=!!v[k];if(v.overrides)this.perf.overrides={...v.overrides};}
    else if (m.type === 'running') this.seq.running = !!m.value;
    else if (m.type === 'para') this.seq.para = !!m.value;
    else if (m.type === 'model') this.model = m.value === 'intended' ? 'intended' : 'strict';
    else if (m.type === 'requestState') this.sendState();
  }

  swOn(module, label) { const key=`${module}:${label}`; const v=this.perf.overrides[key];return typeof v==='boolean'?v:!!this.sw[key]; }
  resolve(destName, fallback = 0) {
    const sid = this.routes[DEST[destName] || 0];
    return sid ? this.frame[sid] : fallback;
  }
  connected(destName) { return this.routes[DEST[destName] || 0] !== 0; }
  mapCutoff(x) { return 20 * Math.pow(900, clamp(x)); }
  sendState() {
    this.port.postMessage({type:'state', running:this.seq.running, para:this.seq.para,
      step:this.seq.cursor, bpm:40+200*this.p.Tempo, modes:Array.from(this.seq.modes)});
  }

  process(_inputs, outputs) {
    const out = outputs[0]; if (!out || !out[0]) return true;
    const left = out[0], right = out[1] || out[0];
    const p = this.p, f = this.frame, sr = this.sr;
    const strict = this.model === 'strict';
    const clockPatched = this.connected('LfoClockIn');
    const seqClockPatched = this.connected('SeqClockIn');
    const gatePatched = this.connected('EnvGateIn');
    const vcaAudioPatched = this.connected('VcaAudioIn');

    const expoEnv = this.swOn('ENV','Expo');
    const panelRetrig = this.swOn('ENV','Retrig');
    const envLoop = this.swOn('ENV','Loop');
    const oct1 = (this.swOn('VCO 1','Oct -')?-1:0)+(this.swOn('VCO 1','Oct +')?1:0);
    const oct2 = (this.swOn('VCO 2','Oct -')?-1:0)+(this.swOn('VCO 2','Oct +')?1:0);
    const ringOn = this.swOn('VCO 2','Ring');
    const subOn = this.swOn('VCO 1','Sub');
    const sync1On = this.swOn('VCO 1','Ring') || this.swOn('VCO 1','Sync'); // incohérence de façade conservée en mode strict
    const sync2On = this.swOn('VCO 2','Sync');
    const lpBp = this.swOn('VCF','LP / BP'), hp = this.swOn('VCF','HP');
    const vcf24 = this.swOn('VCF','3 poles') || this.swOn('VCF','24 dB');
    const vcfMode = lpBp ? 1 : hp ? 2 : 0;
    const lfo1Wave = this.swOn('LFO','L1 Wave') ? .6 : .1;
    const lfo2Wave = this.swOn('LFO','L2 Wave') ? .8 : .3;
    const lfo1Sync = this.swOn('LFO','L1 Sync'), lfo2Sync = this.swOn('LFO','L2 Sync');
    const monoMix = this.swOn('MIX','Mono');
    const noiseColor = this.swOn('MIX','Noise Col'), extGain = this.swOn('MIX','Ext Gain');
    const vcaExpo = !this.swOn('VCA','Lin / Exp'), vcaDrive = this.swOn('VCA','Drive'), vcaBypass = this.swOn('VCA','Bypass');
    const rndExt = this.swOn('RANDOM','Source'), rndQuant = this.swOn('RANDOM','Quantize'), rndLoop = this.swOn('RANDOM','Loop');
    const invA = this.swOn('UTIL','Inv A'), invB = this.swOn('UTIL','Inv B'), utilDc = this.swOn('UTIL','DC');
    const fxSync = this.swOn('FX','Sync'), fxPing = this.swOn('FX','Ping'), fxBypass = this.swOn('FX','Bypass');
    const chorusHP = !strict && this.swOn('FX','Chorus HP (exp.)');
    const kick909=this.swOn('DRUM','Kick 909'),snareBright=this.swOn('DRUM','Snr Noise'),hatChoke=this.swOn('DRUM','Hat Choke'),percAlt=this.swOn('DRUM','Perc Alt'),drumAccent=this.swOn('DRUM','Accent');
    const muteKick=this.swOn('DRUM','Mute K'),muteSnare=this.swOn('DRUM','Mute S'),muteHats=this.swOn('DRUM','Mute H');
    const eucRun=this.swOn('RHYTHM','Run'),rhythmX2=this.swOn('RHYTHM','x2'),rhythmDiv2=this.swOn('RHYTHM','/2'),rhythmSwing=this.swOn('RHYTHM','Swing');
    const morphOverride = vcfMode === 0 ? -1 : vcfMode === 1 ? .5 : 1;
    const glideTime = .001 + p.Vco1Glide * .4;

    for (let i=0;i<left.length;i++) {
      const l1r = clamp(p.Lfo1Rate + this.resolve('Lfo1RateMod')*.5);
      const l2r = clamp(p.Lfo2Rate + this.resolve('Lfo2RateMod')*.5);
      const lreset = this.resolve('LfoResetIn'), lclock = this.resolve('LfoClockIn');
      f[SOURCE.Lfo1] = this.lfo1.tick(l1r,lfo1Wave,lfo1Sync,lclock,clockPatched,lreset,this.rng,sr);
      f[SOURCE.Lfo2] = this.lfo2.tick(l2r,lfo2Wave,lfo2Sync,lclock,clockPatched,lreset,this.rng,sr);

      const seqOut = this.seq.tick(this.resolve('SeqClockIn'),seqClockPatched,this.resolve('SeqResetIn'),
        this.resolve('SeqTransposeIn'),this.resolve('SeqTranspose2In'),strict?0:this.resolve('SeqLenCv'),strict?0:this.resolve('SeqSlideCv'));
      f[SOURCE.SeqCv]=seqOut.cv; f[SOURCE.SeqGate]=seqOut.gate; f[SOURCE.SeqCv2]=seqOut.cv2;
      f[SOURCE.SeqGate2]=seqOut.gate2; f[SOURCE.SeqAccent]=seqOut.accent; f[SOURCE.ClockOut]=seqOut.clock; f[SOURCE.Velocity]=seqOut.velocity;

      let gateNow, baseHz;
      if (this.keyboard.active) { gateNow=this.keyboard.gate; baseHz=this.keyboard.freq; if(this.keyboard.expressive)f[SOURCE.Velocity]=this.keyboard.velocity; }
      else if (this.manual.active) { gateNow=!!this.manual.gate; baseHz=this.manual.freq; if(!strict)f[SOURCE.Velocity]=this.manual.velocity; }
      else { const eg=this.resolve('EnvGateIn',seqOut.gate); gateNow=gatePatched ? (this.envGate.rising(eg)||this.envGate.high) : seqOut.gate>.5; baseHz=seqOut.frequency; }
      if (envLoop && this.ampEnv.idle()) { this.ampEnv.retrigger(); this.filterEnv.retrigger(); }
      if (gateNow!==this.prevGate) { this.ampEnv.gate(gateNow); this.filterEnv.gate(gateNow); this.prevGate=gateNow; }
      if (this.envRetrig.rising(this.resolve('EnvRetrigIn')) || (!strict && panelRetrig && this.panelRetrig.rising(seqOut.clock))) { this.ampEnv.retrigger(); this.filterEnv.retrigger(); }
      f[SOURCE.Velocity]=this.resolve('EnvVelocityIn',f[SOURCE.Velocity]);
      const smoothHz=this.porta1.process(baseHz,glideTime,sr);
      const gate2=this.seq.para && seqOut.gate2>.5;
      if (gate2!==this.prevGate2) { this.ampEnv2.gate(gate2); this.prevGate2=gate2; }
      const smoothHz2=this.seq.para?this.porta2.process(seqOut.frequency2,glideTime,sr):smoothHz;

      const lfoPitch=f[SOURCE.Lfo1]*p.Lfo1ToPitch*.5+f[SOURCE.Lfo2]*p.Lfo2ToPitch*.5+(this.keyboard.active&&this.keyboard.expressive?f[SOURCE.Lfo1]*this.keyboard.mod/12:0);
      this.o1.freq=clamp(smoothHz*Math.pow(2,oct1+(p.Vco1Tune-.5)*2+(p.Vco1Fine-.5)/12+this.resolve('Vco1PitchMod')*.25+lfoPitch+this.resolve('Vco1FmMod')*p.Vco1Fm*2),1,sr*.45);
      this.o2.freq=clamp(smoothHz2*Math.pow(2,oct2+(p.Vco2Tune-.5)*2+(p.Vco2Fine-.5)/12+(p.Vco2Detune-.5)/24+this.resolve('Vco2PitchMod')*.25+lfoPitch+this.resolve('Vco2FmMod')*p.Vco2Fm*2),1,sr*.45);
      this.o1.pw=clamp(.05+.9*p.Vco1Pwm+this.resolve('Vco1PwmMod')*.25,.05,.95);
      this.o2.pw=clamp(.05+.9*p.Vco2Pwm+this.resolve('Vco2PwmMod')*.25,.05,.95);
      const wrap1=this.o1.advance(sr); this.o2.advance(sr);
      if (sync1On&&this.sync1.rising(this.resolve('Vco1SyncIn'))) this.o1.hardSync();
      if (sync2On&&this.sync2.rising(this.resolve('Vco2SyncIn'))) this.o2.hardSync();
      f[SOURCE.Vco1Saw]=this.o1.saw(sr); f[SOURCE.Vco1Pulse]=this.o1.pulse(sr);
      f[SOURCE.Vco2Saw]=this.o2.saw(sr); f[SOURCE.Vco2Pulse]=this.o2.pulse(sr);
      if (wrap1) this.subFlip=!this.subFlip;
      f[SOURCE.Vco1Sub]=(this.subFlip?1:-1)*(subOn?1:0);
      let noise=this.rng.bi();
      if (!strict&&noiseColor) noise=this.noiseLp ? (this.noiseLp += (noise-this.noiseLp)*.04) : (this.noiseLp=noise);
      f[SOURCE.Noise]=noise;

      const fe=this.filterEnv.tick(p.VcfA,p.VcfD,p.VcfS,p.VcfR,sr,expoEnv);
      const ae=this.ampEnv.tick(p.VcaA,p.VcaD,p.VcaS,p.VcaR,sr,expoEnv);
      const ae2=this.ampEnv2.tick(p.VcaA,p.VcaD,p.VcaS,p.VcaR,sr,expoEnv);
      f[SOURCE.EnvVcf]=fe; f[SOURCE.EnvVca]=ae;
      const voiceEnv=this.seq.para?Math.max(ae,ae2):ae;

      let trig=this.resolve('RndTrigIn',seqOut.clock);
      if (!strict && !this.connected('RndTrigIn')) {
        this.rndPhase += (.03+p.RndRate*p.RndRate*18)/sr;
        if (this.rndPhase>=1) { this.rndPhase-=1; trig=1; } else trig=0;
      }
      if (!strict && rndLoop && this.rndPhase<.002) trig=1;
      if (this.rndTrig.rising(trig) && this.rng.uni()<=p.RndProbability+.05) {
        let held=(rndExt?this.resolve('RndSampleIn',f[SOURCE.Noise]):this.rng.bi())*p.RndRange;
        if(rndQuant) held=cppRound(held*24)/24;
        this.sampleHold=held; this.randomValue=this.rng.bi()*p.RndRange;
      }
      f[SOURCE.SampleHold]=this.sampleHold; f[SOURCE.RandomOut]=this.randomValue;
      f[SOURCE.SlewOut]=this.rndSlew.process(this.resolve('RndSlewIn',this.sampleHold),.001+p.RndSlew*1.5,sr);

      const off=utilDc?bipolar(p.UtilOffset):0;
      const ga=bipolar(p.UtilAttenA)*(invA?-1:1), gb=bipolar(p.UtilAttenB)*(invB?-1:1);
      f[SOURCE.AttenAOut]=this.resolve('UtilAttenAIn')*ga+off;
      f[SOURCE.AttenBOut]=this.resolve('UtilAttenBIn')*gb+off;
      const mx=this.resolve('UtilMixAIn',f[SOURCE.AttenAOut]), my=this.resolve('UtilMixBIn',f[SOURCE.AttenBOut]);
      f[SOURCE.CvMixOut]=mx*(1-p.UtilCvMix)+my*p.UtilCvMix;

      const eucClock=this.resolve('EucClockIn',seqOut.clock),eucReset=this.resolve('EucResetIn'),eucFill=this.resolve('EucFillCv')+(this.perf.fill?1:0);
      if(this.eucReset.rising(eucReset)){this.eucStep=0;this.rhythmClock.reset()}
      const rhythmEdge=this.rhythmClock.tick(eucClock,rhythmX2,rhythmDiv2,rhythmSwing,sr);
      const ep=[false,false,false,false];const eucAccent=[false,false,false,false];
      if(rhythmEdge&&eucRun){const st=this.eucStep;const l=['EucKickLength','EucSnareLength','EucHatLength','EucPercLength'],fi=['EucKickFill','EucSnareFill','EucHatFill','EucPercFill'],ro=['EucKickRotate','EucSnareRotate','EucHatRotate','EucPercRotate'];for(let v=0;v<4;v++){const n=1+Math.floor(p[l[v]]*15+.5),k=Math.floor(clamp(p[fi[v]]+eucFill*.5)*n+.5),r=Math.floor(p[ro[v]]*n),muted=this.swOn('RHYTHM',['Mute K','Mute S','Mute H','Mute P'][v]);ep[v]=!muted&&(euclid(st,n,k,r)||(this.perf.enabled&&!!(this.perf.pattern[v]&(1<<(st&15)))));eucAccent[v]=drumAccent&&(((st&3)===0)||(!!(this.perf.accent[v]&(1<<(st&15)))))}this.eucStep=(this.eucStep+1)&0x3fffffff}
      const kt=this.resolve('DrumKickTrig',ep[0]?1:0),st=this.resolve('DrumSnareTrig',ep[1]?1:0),ht=this.resolve('DrumHatTrig',ep[2]?1:0),pt=this.resolve('DrumPercTrig',ep[3]?1:0),acc=1.35;
      if(this.kickTrig.rising(kt))this.kick.trigger(drumAccent&&(this.connected('DrumKickTrig')||eucAccent[0])?acc:1);
      if(this.snareTrig.rising(st))this.snare.trigger(drumAccent&&(this.connected('DrumSnareTrig')||eucAccent[1])?acc:1);
      if(this.hatTrig.rising(ht)){const a=drumAccent&&(this.connected('DrumHatTrig')||eucAccent[2]);if(hatChoke&&!a)this.hats.choke();this.hats.trigger(a,a?acc:1)}
      if(this.percTrig.rising(pt))this.perc.trigger(drumAccent&&(this.connected('DrumPercTrig')||eucAccent[3])?acc:1);
      f[SOURCE.KickOut]=muteKick?0:this.kick.tick(p.DrumKickTune,p.DrumKickDecay,p.DrumKickDrive,kick909,sr);
      f[SOURCE.SnareOut]=muteSnare?0:this.snare.tick(p.DrumSnareTune,p.DrumSnareSnap,p.DrumSnareDecay,snareBright,this.rng,sr);
      f[SOURCE.HatsOut]=muteHats?0:this.hats.tick(p.DrumHatTone,p.DrumHatClosed,p.DrumHatOpen,sr);
      f[SOURCE.PercOut]=this.swOn('DRUM','Mute P')?0:this.perc.tick(p.DrumPercTone,p.DrumPercDecay,percAlt?1:p.DrumPercType,this.rng,sr);

      // RC4: CV after DRUM/RHYTHM, before MIX (same feedback ordering as C++).
      const qcv=this.swOn('CV I/O','Quantize');
      for(let ci=0;ci<4;ci++){
        const ch='ABCD'[ci];
        f[SOURCE.CvInA+ci]=cvInput(p['CvInRaw'+ch],p['CvInGain'+ch],ci<3&&this.swOn('CV I/O',`In ${ch} att`),qcv);
      }
      for(let ci=0;ci<4;ci++){const ch='ABCD'[ci];this.cvOut[ci]=cvOutput(this.resolve('CvOutSrc'+ch),p['CvOutOffset'+ch],this.swOn('CV I/O',`${ch} uni/bi`));}
      // Only commands toward the RP2350 are modeled; no fictitious audio or ack.
      let track=0; for(let t=0;t<4;t++)if(this.swOn('LOOPER',`Piste ${t+1}`)){track=t;break;}
      for(let t=0;t<4;t++)if(this.loopEdges[t].rising(this.resolve(['LoopRecTrig','LoopPlayTrig','LoopOverdubTrig','LoopClearTrig'][t])))this.loopCommands[track]=t+1;
      const save=this.swOn('LOOPER','Sauver');if(save&&!this.loopPreviousSave)this.loopCommands[track]=5;this.loopPreviousSave=save;
      if(++this.loopDispatch>=Math.round(sr*.005)){
        for(let t=0;t<4;t++)if(this.loopCommands[t]!==null){this.loopLast={track:t+1,command:['Stop','Rec','Play','Overdub','Clear','Save'][this.loopCommands[t]]};this.loopCommands[t]=null;}
        this.loopDispatch=0;
      }

      const w1=this.o1.selected(p.Vco1Wave,sr), w2=this.o2.selected(p.Vco2Wave,sr);
      const ring=ringOn?w1*w2*p.Vco2Ring:0;
      const g1=this.seq.para?ae:1,g2=this.seq.para?ae2:1;
      const extMul=!strict&&extGain?2:1;
      let src=this.resolve('MixInputA',w1)*p.MixVco1Level*g1+this.resolve('MixInputB',w2)*p.MixVco2Level*g2+
        this.resolve('MixInputC',f[SOURCE.Noise])*p.NoiseLevel+f[SOURCE.Vco1Sub]*p.ExtLevel*extMul*g1+ring*g1+
        (f[SOURCE.KickOut]+f[SOURCE.SnareOut]+f[SOURCE.HatsOut]+f[SOURCE.PercOut])*.8;
      if(monoMix) src*=.7;
      f[SOURCE.MixOut]=src;

      src=this.resolve('VcfAudioIn',src);
      const drive=clamp(p.Drive+this.resolve('VcfDriveMod')*.25);
      const driven=Math.tanh(src*(1+8*drive)); f[SOURCE.DriveOut]=driven;
      const keytrack=p.Keytrack*(Math.log2(Math.max(20,smoothHz)/110)/5);
      const lfoFilter=f[SOURCE.Lfo1]*p.Lfo1ToFilter*.5+f[SOURCE.Lfo2]*p.Lfo2ToFilter*.5;
      const cutoffTarget=this.mapCutoff(p.Cutoff+keytrack+lfoFilter+this.resolve('VcfCutoffMod',fe)*p.FilterEnvAmount+f[SOURCE.Velocity]*p.VelToVcf*.3);
      const cutoff=this.cutSmooth.process(cutoffTarget,.05), res=clamp(p.Resonance+.25*this.resolve('VcfResonanceMod'));
      this.filter.process(driven,cutoff,res,sr);
      let wet=this.filter.morph(morphOverride>=0?morphOverride:p.FilterMorph);
      if(!strict&&vcf24){ this.filter2.process(wet,cutoff,res,sr); wet=this.filter2.morph(morphOverride>=0?morphOverride:p.FilterMorph); }
      f[SOURCE.VcfOut]=wet;
      const post=(1-p.FilterDryWet)*driven+p.FilterDryWet*wet;

      const vcaIn=vcaAudioPatched?this.resolve('VcaAudioIn',post):post;
      const vcaCv=this.resolve('VcaCvIn',voiceEnv), gainCv=this.resolve('VcaGainCv');
      let gain=clamp(p.VcaGain+gainCv*.5)*clamp(p.VcaOffset+vcaCv*p.VcaCvAmount+1e-4);
      if(vcaExpo) gain*=gain; if(vcaDrive) gain*=1.8;
      const velocityGain=1-p.VelToVca*(1-f[SOURCE.Velocity]);
      const vca=vcaBypass?vcaIn:vcaIn*gain*velocityGain; f[SOURCE.VcaOut]=vca;

      const fxIn=this.resolve('FxAudioIn',vca);
      let delayS=.02+clamp(p.DelayTime+this.resolve('DelayTimeMod')*.3)*.7;
      if(!strict&&fxSync){ const stepSec=60/seqOut.bpm/2; delayS=Math.max(.02,Math.min(.7,Math.round(delayS/stepSec)*stepSec)); }
      const feedback=clamp(p.DelayFeedback+this.resolve('DelayFeedbackMod')*.3)*.92;
      const delayedL=this.delayL.read(delayS*sr), delayedR=this.delayR.read(delayS*sr);
      if(!strict&&fxPing){ this.delayL.push(fxIn+delayedR*feedback); this.delayR.push(fxIn+delayedL*feedback); }
      else { this.delayL.push(fxIn+delayedL*feedback); this.delayR.push(fxIn+delayedR*feedback); }
      this.chorusPhase=(this.chorusPhase+(.05+p.ChorusRate*6)/sr)%1;
      const chDepth=clamp(p.ChorusDepth+this.resolve('ChorusDepthMod')*.3);
      const chDL=(.004+.004*chDepth*Math.sin(TAU*this.chorusPhase))*sr;
      const chDR=(strict ? (.004+.004*chDepth*Math.sin(TAU*this.chorusPhase)) : (.004+.004*chDepth*Math.sin(TAU*(this.chorusPhase+.25))))*sr;
      const chorL=this.chorusL.read(chDL), chorR=this.chorusR.read(chDR);
      let chorusIn=fxIn;
      if(chorusHP){
        const high1=fxIn-this.chorusHp1.process(fxIn,this.chorusHpK);
        chorusIn=high1-this.chorusHp2.process(high1,this.chorusHpK);
      }
      this.chorusL.push(chorusIn); this.chorusR.push(chorusIn);
      const fxL=fxBypass?fxIn:fxIn+delayedL*p.DelayMix*p.DelaySend+chorL*p.ChorusAmount*p.ChorusSend;
      const fxR=fxBypass?fxIn:fxIn+delayedR*p.DelayMix*p.DelaySend+chorR*p.ChorusAmount*p.ChorusSend;
      f[SOURCE.FxOut]=(fxL+fxR)*.5;
      const l=Math.tanh(fxL*p.Master*.9)*.85, r=Math.tanh(fxR*p.Master*.9)*.85;
      left[i]=strict?Math.trunc(clamp(l,-1,1)*32767)/32767:l; right[i]=strict?left[i]:r;
      const peak=Math.max(Math.abs(l),Math.abs(r)); if(peak>this.meterPeak)this.meterPeak=peak;
      this.lastTaps[0]=f[SOURCE.Vco1Saw];this.lastTaps[1]=f[SOURCE.Vco2Saw];this.lastTaps[2]=src;this.lastTaps[3]=driven;
      this.lastTaps[4]=wet;this.lastTaps[5]=vca;this.lastTaps[6]=f[SOURCE.FxOut];this.lastTaps[7]=(l+r)*.5;
    }
    this.meterCount += left.length;
    if(this.meterCount>=2048){
      this.port.postMessage({type:'meter',peak:this.meterPeak,taps:Array.from(this.lastTaps),cvOut:this.cvOut,loopLast:this.loopLast,step:this.seq.cursor,bpm:40+200*p.Tempo,running:this.seq.running,para:this.seq.para});
      this.meterCount=0;this.meterPeak=0;
    }
    return true;
  }
}

registerProcessor('synth-v441-processor', SynthV441Processor);
