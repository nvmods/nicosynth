#include "bench_profile.h"
#include <cassert>
#include <iostream>
int main(){
 using namespace bench;
 LogicalBytes leds{},patch{};
 for(int i=0;i<16;++i){leds[i]=uint8_t(i+16);patch[i]=uint8_t(i+32);}
 auto tx=encode(cs_mask_for(roles[1]),0x60,leds,patch);
 assert(tx[0]==0&&tx[1]==patch[roles[1]]&&tx[2]==patch[roles[0]]);
 assert(tx[3]==leds[roles[1]]&&tx[4]==leds[roles[0]]&&tx[5]==0x60&&tx[6]==0xff&&tx[7]==0xfd);
 assert(cs_mask_for(roles[0])==0xfffe);assert(cs_mask_for(-1)==0xffff);
 for(int i=0;i<16;++i)if(!present(i))assert(cs_mask_for(i)==0xffff);
 for(auto oc:{0,16}){
  Frame rx{0xab,0x12,0x34,0x05,uint8_t(oc|0x0a),0,0,0};
  auto in=decode(rx);assert(in[0]==0xab);
  for(int i=0;i<16;++i){
   assert(in[1+i]==(i==roles[0]?0x12:i==roles[1]?0x34:0xff));
   int val=i==roles[0]?0xf5:i==roles[1]?0xfa:0xff;
   if(i==15)val=(val&0xef)|oc;
   assert(in[17+i]==val);
  }
  assert((in[32]&16)==oc);
 }
 std::cout<<"PASS profils "<<roles[0]<<'/'<<roles[1]<<'\n';
}
