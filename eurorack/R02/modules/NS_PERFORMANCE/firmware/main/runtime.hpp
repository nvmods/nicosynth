#pragma once
#include "performance.hpp"
namespace nsperf {
// Single output voice for a CM1A in mono mode. All times are monotonic us.
struct Output {
 virtual void midi(uint8_t status,uint8_t a,uint8_t b)=0;
 virtual void realtime(uint8_t status)=0;
 virtual void clock(bool high)=0;
 virtual void reset(bool high)=0;
 virtual void cv(int i,uint16_t code)=0;
 virtual ~Output()=default;
};
struct Runtime {
 Output& out; Config config{};
 std::array<uint8_t,128> held{}, latched{}; size_t count=0,latchedCount=0;
 int root=-1,sounding=-1;uint8_t velocity=100;uint32_t step=0;
 uint64_t next=0,off=0,clockOff=0,resetOff=0,midiClockAt=0;
 bool playing=false; explicit Runtime(Output&o):out(o){}
 bool rhythmic()const{return config.mode>=Arp;}
 void noteOff(){if(sounding>=0){out.midi(0x80|config.channel,sounding,0);sounding=-1;}off=0;}
 void noteOn(int n,uint8_t v){if(n<0)return;noteOff();sounding=n;out.midi(0x90|config.channel,n,v);}
 void stop(bool clear=true){
  noteOff();if(playing)out.realtime(0xfc);playing=false;next=off=clockOff=resetOff=midiClockAt=0;
  out.clock(false);out.reset(false);if(clear){root=-1;count=latchedCount=0;}
 }
 void panic(){stop();out.midi(0xb0|config.channel,123,0);out.midi(0xb0|config.channel,120,0);out.midi(0xe0|config.channel,0,64);for(int i=0;i<4;i++)out.cv(i,0);}
 void setConfig(const Config&c){stop();config=c;}
 void start(uint64_t now){
  if(playing||root<0)return;
  playing=true;step=0;next=now;off=0;midiClockAt=now;
  out.reset(true);resetOff=now+5000;out.realtime(0xfa);
 }
 void press(uint8_t n,uint8_t v,uint64_t now){
  if(n>127||!v)return;
  auto it=std::find(held.begin(),held.begin()+count,n);
  if(it!=held.begin()+count){std::move(it+1,held.begin()+count,it);--count;}
  if(count<held.size())held[count++]=n;
  root=n;velocity=v;latched=held;latchedCount=count;
  if(rhythmic())start(now);else noteOn(stepNote(config,held.data(),count,root,0),v);
 }
 void release(uint8_t n){
  auto it=std::find(held.begin(),held.begin()+count,n);if(it==held.begin()+count)return;
  std::move(it+1,held.begin()+count,it);--count;
  if(count){root=held[count-1];latched=held;latchedCount=count;
   if(!rhythmic()){int target=stepNote(config,held.data(),count,root,0);if(target!=sounding)noteOn(target,velocity);}}
  else if(!rhythmic()||!config.hold)stop();
 }
 void input(uint8_t status,uint8_t a,uint8_t b,uint64_t now){
  switch(status&0xf0){
   case 0x90:if(b)press(a,b,now);else release(a);break;
   case 0x80:release(a);break;
   case 0xe0:out.midi(0xe0|config.channel,a,b);break;
   case 0xb0:{if(a==120||a==123){panic();break;}
    constexpr int cc[]={1,74,71,11};for(int i=0;i<4;++i)if(a==cc[i])out.cv(i,cvCode(b));break;}
  }
 }
 void tick(uint64_t now){
  if(off&&now>=off)noteOff();
  if(clockOff&&now>=clockOff){out.clock(false);clockOff=0;}
  if(resetOff&&now>=resetOff){out.reset(false);resetOff=0;}
  if(!playing)return;
  if(now>=midiClockAt){out.realtime(0xf8);uint32_t interval=2500000u/std::clamp<int>(config.bpm,30,300);midiClockAt+=interval;if(midiClockAt<=now)midiClockAt=now+interval;}
  if(now<next)return;
  noteOff();out.clock(true);clockOff=now+5000;
  uint32_t duration=stepUs(config,step);
  int n=stepNote(config,latched.data(),latchedCount,root,step++);
  if(n>=0){noteOn(n,velocity);off=now+gateUs(config,duration);}
  next+=duration;if(next<=now||next-now<duration/2)next=now+duration; // no burst after stall
 }
};
}
