#!/usr/bin/env python3
"""Ideal linear RC model. No ESP32, opamp saturation, wiring, tolerance or load noise model."""
from math import sqrt, exp, log
from pathlib import Path
import csv, re
r,c,frequency,gain=4700,100e-9,19000,1.499
period=1/frequency
# H(s) = 1 / (1 + 3 RC s + (RC s)^2) for the unbuffered two RC sections.
t1=r*c*(3+sqrt(5))/2
t2=r*c*(3-sqrt(5))/2
a=t1/(t1-t2)
b=-t2/(t1-t2)

def step(t):
    return 1-a*exp(-t/t1)-b*exp(-t/t2)

def wave(duty):
    if duty==0:return [0]
    on=period*duty
    off=period-on
    # Stable periodic state of two parallel first-order terms, from 0..1 square.
    start=[(1-exp(-on/t))*exp(-off/t)/(1-exp(-period/t)) for t in (t1,t2)]
    end=[1+(v-1)*exp(-on/t) for v,t in zip(start,(t1,t2))]
    out=[]
    for i in range(101):
        t=i/100*on
        x,y=[1+(v-1)*exp(-t/tau) for v,tau in zip(start,(t1,t2))]
        out.append(a*x+b*y)
        t=i/100*off
        x,y=[v*exp(-t/tau) for v,tau in zip(end,(t1,t2))]
        out.append(a*x+b*y)
    return out

max_ripple=max((max(x)-min(x))*3.3*gain for x in (wave(i/256) for i in range(256)))
t99=next(i/100000 for i in range(1000) if step(i/100000)>=.99)
assert max_ripple<.002 and .004<t99<.008
# Validate actual generated coordinate map and RC topology against firmware.
root=Path(__file__).parent
rows=list(csv.DictReader((root/'implantation.csv').open(encoding='utf-8-sig'),delimiter=';'))
parts={}
for row in rows:
    parts.setdefault(row['Ref'],{})[row['Broche']]=row['Net']
def assert_pair(ref,from_,to_):assert parts[ref]=={'1':from_,'2':to_},(ref,parts[ref])
pins=(root/'../firmware/main/pins.hpp').read_text()
assert re.search(r'PWM_CV\[4\]\s*=\s*\{18,21,1,2\}',pins)
assert 'JDAC' not in parts
assert 'MCP4728' not in (root/'implantation.csv').read_text(encoding='utf-8-sig')
for i,(ch,gpio,header,op) in enumerate(zip('ABCD',(18,21,1,2),('J1.11','J3.18','J3.4','J3.5'),('3','5','10','12')),1):
    pwm=f'PWM{i}';mid=f'LP{i}';out=f'V{ch}'
    assert parts['U1'][header]==pwm and parts['U3'][op]==out
    assert_pair(f'R{24+2*i}',pwm,mid)
    assert_pair(f'R{25+2*i}',mid,out)
    assert_pair(f'C{6+2*i}',mid,'GND')
    assert_pair(f'C{7+2*i}',out,'GND')
    assert_pair(f'R{33+i}',pwm,'GND')
print(f'RC idéal: ripple maximal {max_ripple*1000:.2f} mV crête-à-crête après gain 1.499, stabilisation 1% {t99*1000:.2f} ms.')
print('Correspondance PWM / GPIO / filtre / MCP6004 : OK (4 voies).')
