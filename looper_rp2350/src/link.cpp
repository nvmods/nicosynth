#include "link.h"
#include "loop_engine.h"
#include <cstdio>
#include <cstring>

#ifdef PICO_ON_DEVICE
#include "hardware/uart.h"
#include "pico/stdlib.h"
#define LINK_UART uart1
constexpr int kRxPin = 5;
#endif

namespace {
char line[160];
int len = 0;

// C<cmd><piste>
// T<bpm>,<pas>,<run>
// P<l1>,<l2>,<l3>,<l4>,<input>,<fade>,<speed>,<flags>
// flags bit0=sync, bit1=reverse, bit2=demi-vitesse.
void handle(const char* s) {
  if (s[0]=='C'&&s[1]&&s[2]) { loop_engine::command(s[2]-'0',uint8_t(s[1]-'0')); return; }
  if (s[0]=='T') { int bpm=0,steps=0,run=0;if(std::sscanf(s+1,"%d,%d,%d",&bpm,&steps,&run)==3)loop_engine::set_transport(float(bpm),steps,run!=0);return; }
  if (s[0]=='P') {
    loop_engine::Controls c{}; int flags=0;
    if(std::sscanf(s+1,"%f,%f,%f,%f,%f,%f,%f,%d",&c.levels[0],&c.levels[1],&c.levels[2],&c.levels[3],
                   &c.input_gain,&c.fade,&c.speed,&flags)==8){c.sync=flags&1;c.reverse=flags&2;c.half_speed=flags&4;loop_engine::set_controls(c);}
  }
}
}
namespace link {
void init(){
#ifdef PICO_ON_DEVICE
  uart_init(LINK_UART,115200);gpio_set_function(kRxPin,GPIO_FUNC_UART);
#endif
  len=0;
}
void poll(){
#ifdef PICO_ON_DEVICE
  while(uart_is_readable(LINK_UART)){const char c=uart_getc(LINK_UART);
#else
  while(false){const char c=0;
#endif
    if(c=='\n'||c=='\r'){if(len){line[len]='\0';handle(line);len=0;}}
    else if(len<int(sizeof(line))-1)line[len++]=c;else len=0;
  }
}
}
