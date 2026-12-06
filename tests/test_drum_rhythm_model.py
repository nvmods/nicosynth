from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class Gate:
    def __init__(self): self.high = False
    def rising(self, x):
        if not self.high and x > .6:
            self.high = True; return True
        if self.high and x < .3: self.high = False
        return False

class RhythmClock:
    def __init__(self): self.input=Gate(); self.reset()
    def reset(self):
        self.input.high=False; self.since=0; self.period=0; self.pending=-1
        self.input_edges=0; self.events=0; self.have=False
    def tick(self, clock, x2=False, div2=False, swing=False, sr=48000):
        fire=False
        if self.pending >= 0:
            self.pending -= 1
            if self.pending <= 0: self.pending=-1; fire=True
        self.since += 1
        if not self.input.rising(clock): return fire
        if self.have and 8 < self.since < sr*8: self.period=self.since
        self.have=True; self.since=0
        if x2 and div2: x2=div2=False
        def schedule(delay):
            nonlocal fire
            self.events += 1
            if delay <= 1: fire=True
            else: self.pending=delay
        if div2:
            selected=(self.input_edges & 1)==0; self.input_edges += 1
            if selected: schedule(self.period/3 if swing and (self.events&1) and self.period>1 else 0)
            return fire
        if x2:
            schedule(0)
            if self.period>1: self.pending=self.period*(2/3 if swing else .5)
            self.events += 1; self.input_edges += 1
            return fire
        schedule(self.period/6 if swing and (self.events&1) and self.period>1 else 0)
        self.input_edges += 1
        return fire

def simulate(x2=False, div2=False, swing=False, periods=12, period=120):
    c=RhythmClock(); out=[]
    for t in range(periods*period):
        if c.tick(1.0 if t%period==0 else 0.0,x2,div2,swing): out.append(t)
    return out

class DrumRhythmTests(unittest.TestCase):
    def test_clock_ratios(self):
        self.assertEqual(len(simulate()),12)
        self.assertEqual(len(simulate(x2=True)),23)
        self.assertEqual(len(simulate(div2=True)),6)
        self.assertEqual(len(simulate(x2=True,div2=True)),12)
    def test_x2_swing_is_long_short(self):
        ev=simulate(x2=True,swing=True)
        pairs=list(zip([ev[i]-ev[i-1] for i in range(1,len(ev))],
                       [ev[i+1]-ev[i] for i in range(1,len(ev)-1)]))
        self.assertIn((80,40),pairs)
    def test_external_trigger_replaces_normalisation(self):
        audio=(ROOT/'firmware/main/audio.cpp').read_text(encoding='utf-8')
        code='\n'.join(x for x in audio.splitlines() if not x.lstrip().startswith('//'))
        self.assertNotIn('|| euc_pulse',code)
        self.assertIn('R.resolve(DestinationId::DrumKickTrig',audio)
        self.assertIn('kick_in.rising(kick_trig)',audio)
    def test_all_rhythm_switches_are_consumed(self):
        audio=(ROOT/'firmware/main/audio.cpp').read_text(encoding='utf-8')
        for token in ('euc_run','rhythm_x2','rhythm_div2','rhythm_swing','drum_accent'):
            self.assertIn(token,audio)
    def test_hat_has_separate_envelopes(self):
        dsp=(ROOT/'firmware/main/dsp.h').read_text(encoding='utf-8')
        self.assertIn('Perc closed_env, open_env;',dsp)
        self.assertIn('void choke() { open_env.y *= 0.08f; }',dsp)

if __name__=='__main__': unittest.main()
