#pragma once
#include <array>
#include <algorithm>
#include <cstdint>
namespace nsperf {
enum Mode : uint8_t { Direct, Scale, Arp, Chord, Riff, Sequence, Random };
enum ScaleType : uint8_t { Chromatic, Major, Minor, Pentatonic };
enum Order : uint8_t { Up, Down, Bounce };
constexpr int Rest=99;
constexpr std::array<int8_t,16> riff={0,0,12,7,0,3,7,Rest,0,12,7,3,0,Rest,10,7};
constexpr uint16_t masks[]={0xfff,0xab5,0x5ad,0x4a9}; // chromatic, major, natural minor, minor pentatonic
struct Config {
 Mode mode=Direct; ScaleType scale=Minor; Order order=Up;
 uint8_t tonic=0, octaves=2, length=16, gate=55, swing=0, channel=0;
 uint16_t bpm=120;
 bool hold=false;
 std::array<int8_t,16> pattern=riff;
};
inline int clampNote(int n){return std::clamp(n,0,127);}
inline int quantize(int n,const Config& c) {
 n=clampNote(n); auto mask=masks[std::clamp<int>(c.scale,0,3)];
 auto valid=[&](int p){return p>=0&&p<=127&&(mask&(1u<<((p+12-c.tonic%12)%12)));};
 for(int d=0;d<12;++d){if(valid(n-d))return n-d;if(valid(n+d))return n+d;}
 return n;
}
inline uint32_t mix(uint32_t x){x^=x>>16; x*=0x7feb352du; x^=x>>15; x*=0x846ca68bu; x^=x>>16; return x;}
inline int stepNote(const Config&c, const uint8_t* held,size_t count,int root,uint32_t step) {
 if(root<0)return -1;
 if(c.mode==Direct)return clampNote(root);
 if(c.mode==Scale)return quantize(root,c);
 int span=std::clamp<int>(c.octaves,1,3);
 if(c.mode==Arp||c.mode==Chord){
  std::array<int,128> notes{};size_t len=0;
  auto add=[&](int n){if(n<0||n>127)return;n=quantize(n,c);if(std::find(notes.begin(),notes.begin()+len,n)==notes.begin()+len)notes[len++]=n;};
  for(int oct=0;oct<span;++oct){
   if(c.mode==Chord){int base=quantize(root,c);int third=base;for(int d=0;d<2;++d){do{++third;}while(third<=127&&quantize(third,c)!=third);}int fifth=third;for(int d=0;d<2;++d){do{++fifth;}while(fifth<=127&&quantize(fifth,c)!=fifth);}add(base+12*oct);add(third+12*oct);add(fifth+12*oct);}
   else if(count)for(size_t i=0;i<count;++i)add(held[i]+12*oct);
   else add(root+12*oct);
  }
  if(!len)return -1;
  std::sort(notes.begin(),notes.begin()+len);
  uint32_t i=step%len;
  if(c.order==Down)i=len-1-i;
  if(c.order==Bounce&&len>1){uint32_t p=2*(len-1);i=step%p;if(i>=len)i=p-i;}
  return notes[i];
 }
 if(c.mode==Random)return quantize(root+int(mix(step+0x9e3779b9u)%(span*12)),c);
 int off=c.mode==Riff?riff[step%riff.size()]:c.pattern[step%std::clamp<int>(c.length,1,16)];
 return off==Rest?-1:quantize(root+off,c);
}
inline uint32_t stepUs(const Config& c,uint32_t step) {
 uint32_t base=15000000u/std::clamp<int>(c.bpm,30,300);
 uint32_t delta=base*std::clamp<int>(c.swing,0,50)/100;
 return step%2?base-delta:base+delta;
}
inline uint32_t gateUs(const Config&c,uint32_t duration){return duration*std::clamp<int>(c.gate,5,95)/100;}
inline uint16_t cvCode(uint8_t v){return (uint32_t(v)*4095+63)/127;}
}
