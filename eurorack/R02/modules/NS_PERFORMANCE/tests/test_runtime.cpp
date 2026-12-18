#include "../firmware/main/runtime.hpp"
#include <cassert>
#include <vector>
#include <tuple>
#include <iostream>
using namespace nsperf;
struct Sink:Output{
 std::vector<std::tuple<int,int,int>> m;std::array<uint16_t,4> levels{};
 bool c=false,r=false;void midi(uint8_t s,uint8_t a,uint8_t b)override{m.emplace_back(s,a,b);}
 void realtime(uint8_t s)override{m.emplace_back(s,0,0);}
 void clock(bool h)override{c=h;}void reset(bool h)override{r=h;}void cv(int i,uint16_t v)override{levels[i]=v;}
};
int main(){
 Config c{}; c.mode=Scale;c.tonic=0;c.scale=Major;assert(quantize(61,c)==60);
 Sink s;Runtime p(s);p.setConfig(c);p.press(61,100,10);assert(p.sounding==60);p.release(61);assert(p.sounding==-1);
 c.mode=Arp;c.scale=Chromatic;c.hold=true;p.setConfig(c);p.press(60,100,100);p.tick(100);assert(p.sounding==60&&s.c&&s.r);
 p.release(60);p.tick(100+gateUs(c,stepUs(c,0)));assert(p.sounding==-1);
 p.tick(100+stepUs(c,0));assert(p.sounding==72);p.panic();assert(p.sounding==-1&&!s.c&&!s.r&&!p.playing);
 p.input(0xb0,74,127,0);assert(s.levels[1]==4095);p.panic();assert(s.levels[1]==0);
 c.mode=Sequence;c.length=2;c.pattern[0]=Rest;c.pattern[1]=7;p.setConfig(c);p.press(48,100,1);p.tick(1);assert(p.sounding==-1);p.tick(1+stepUs(c,0));assert(p.sounding==55);p.panic();
 std::cout<<"Runtime: gate, latch, clock, reset, panic, CC, silence: OK\n";
}
