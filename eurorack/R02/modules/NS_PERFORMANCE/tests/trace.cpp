#include "../firmware/main/performance.hpp"
#include <iostream>
using namespace nsperf;
int main(){const uint8_t held[]={48,55,60};for(int m=0;m<7;++m)for(int scale=0;scale<4;++scale)for(int tonic=0;tonic<12;++tonic)for(int order=0;order<3;++order)for(int root:{0,60,126}){
 Config c;c.mode=Mode(m);c.scale=ScaleType(scale);c.tonic=tonic;c.order=Order(order);c.octaves=3;c.swing=27;c.bpm=137;c.length=7;c.pattern[4]=Rest;
 for(int i=0;i<32;++i){auto step=stepUs(c,i);std::cout<<stepNote(c,held,3,root,i)<<','<<step<<','<<gateUs(c,step)<<'\n';}
}}
