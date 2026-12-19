#include "../firmware/main/pwm_cv.hpp"
#include <cassert>
#include <iostream>
int main(){
 pwmcv::init();
 assert(stub::timer.freq_hz==19000&&stub::timer.duty_resolution==LEDC_TIMER_12_BIT);
 constexpr std::array<int,4> gpio={18,21,1,2};
 for(int i=0;i<4;i++){
  assert(stub::channels.at(i).gpio_num==gpio.at(i));
  assert(stub::channels.at(i).timer_sel==LEDC_TIMER_0);
  assert(stub::channels.at(i).duty==0);
  assert(stub::pinLevels.at(gpio.at(i))==0);
  assert(stub::pinModes.at(gpio.at(i))==GPIO_MODE_OUTPUT);
 }
 assert(pwmcv::apply({0,2048,4095,65535}));
 assert((stub::active==std::array<uint32_t,4>{0,2048,4095,4095}));
 stub::failChannel=1;
 assert(!pwmcv::apply({100,200,300,400}));
 assert((stub::active==std::array<uint32_t,4>{100,2048,300,400}));
 stub::failChannel=-1;
 assert(pwmcv::apply({100,200,300,400}));
 assert((stub::active==std::array<uint32_t,4>{100,200,300,400}));
 assert(pwmcv::apply({0,0,0,0}));
 assert((stub::active==std::array<uint32_t,4>{0,0,0,0}));
 std::cout<<"PWM: init, GPIO, 12 bits, saturation, erreur/retry, zéro: OK\n";
}
