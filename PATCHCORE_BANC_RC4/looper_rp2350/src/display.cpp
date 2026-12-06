#include "display.h"
#include "loop_engine.h"
#include <algorithm>
#include <cstdio>
#include <cstring>

#ifdef PICO_ON_DEVICE
#include "hardware/spi.h"
#include "pico/stdlib.h"
namespace {
constexpr uint kLedGreen[loop_engine::kTracks] = {6, 10, 12, 14};
constexpr uint kLedRed[loop_engine::kTracks]   = {7, 11, 13, 15};
constexpr uint kTouchSda = 8, kTouchScl = 9; // réservés au contrôleur tactile I2C
constexpr uint kTftDc = 24, kTftCs = 25, kTftSck = 26, kTftMosi = 27;
constexpr uint kTftRst = 28, kTftBl = 29;
constexpr int W = 480, H = 320;

constexpr uint16_t rgb(uint8_t r, uint8_t g, uint8_t b) {
  return uint16_t(((r & 0xf8) << 8) | ((g & 0xfc) << 3) | (b >> 3));
}
constexpr uint16_t C_BG=rgb(9,12,16), C_PANEL=rgb(20,26,34), C_GRID=rgb(51,65,78);
constexpr uint16_t C_TEXT=rgb(222,231,238), C_DIM=rgb(112,128,142), C_GREEN=rgb(43,210,116);
constexpr uint16_t C_RED=rgb(244,70,70), C_ORANGE=rgb(245,158,45), C_BLUE=rgb(64,163,255);

void select(bool on) { gpio_put(kTftCs, !on); }
void command(uint8_t c) { gpio_put(kTftDc, 0); select(true); spi_write_blocking(spi1,&c,1); select(false); }
void data(const uint8_t* d, size_t n) { gpio_put(kTftDc,1); select(true); spi_write_blocking(spi1,d,n); select(false); }
void data8(uint8_t v) { data(&v,1); }
void address(int x0,int y0,int x1,int y1) {
  uint8_t b[4];
  command(0x2a); b[0]=x0>>8;b[1]=x0;b[2]=x1>>8;b[3]=x1;data(b,4);
  command(0x2b); b[0]=y0>>8;b[1]=y0;b[2]=y1>>8;b[3]=y1;data(b,4);
  command(0x2c);
}
void fill(int x,int y,int w,int h,uint16_t color) {
  if (w<=0||h<=0) return;
  x=std::clamp(x,0,W-1); y=std::clamp(y,0,H-1);
  w=std::min(w,W-x); h=std::min(h,H-y);
  address(x,y,x+w-1,y+h-1);
  uint8_t row[128];
  for (int i=0;i<64;++i){row[2*i]=uint8_t(color>>8);row[2*i+1]=uint8_t(color);}
  gpio_put(kTftDc,1);select(true);
  int pixels=w*h;
  while(pixels){const int n=std::min(pixels,64);spi_write_blocking(spi1,row,n*2);pixels-=n;}
  select(false);
}

// Police compacte 5x7 : chiffres, lettres utilisées par l'interface et signes.
void glyph(char c, uint8_t out[5]) {
  std::memset(out,0,5);
  struct G{char c;uint8_t v[5];};
  static const G g[] = {
    {'0',{0x3e,0x51,0x49,0x45,0x3e}},{'1',{0,0x42,0x7f,0x40,0}},{'2',{0x62,0x51,0x49,0x49,0x46}},
    {'3',{0x22,0x49,0x49,0x49,0x36}},{'4',{0x18,0x14,0x12,0x7f,0x10}},{'5',{0x2f,0x49,0x49,0x49,0x31}},
    {'6',{0x3e,0x49,0x49,0x49,0x32}},{'7',{1,0x71,9,5,3}},{'8',{0x36,0x49,0x49,0x49,0x36}},
    {'9',{0x26,0x49,0x49,0x49,0x3e}},{'A',{0x7e,0x11,0x11,0x11,0x7e}},{'B',{0x7f,0x49,0x49,0x49,0x36}},
    {'C',{0x3e,0x41,0x41,0x41,0x22}},{'D',{0x7f,0x41,0x41,0x22,0x1c}},{'E',{0x7f,0x49,0x49,0x49,0x41}},
    {'F',{0x7f,9,9,9,1}},{'G',{0x3e,0x41,0x49,0x49,0x7a}},{'H',{0x7f,8,8,8,0x7f}},
    {'I',{0,0x41,0x7f,0x41,0}},{'J',{0x20,0x40,0x41,0x3f,1}},{'L',{0x7f,0x40,0x40,0x40,0x40}},
    {'M',{0x7f,2,0x0c,2,0x7f}},{'N',{0x7f,4,8,0x10,0x7f}},{'O',{0x3e,0x41,0x41,0x41,0x3e}},
    {'P',{0x7f,9,9,9,6}},{'R',{0x7f,9,0x19,0x29,0x46}},{'S',{0x46,0x49,0x49,0x49,0x31}},
    {'T',{1,1,0x7f,1,1}},{'U',{0x3f,0x40,0x40,0x40,0x3f}},{'V',{0x1f,0x20,0x40,0x20,0x1f}},
    {'Y',{7,8,0x70,8,7}},{'X',{0x63,0x14,8,0x14,0x63}},{'-',{8,8,8,8,8}},
    {'.',{0,0x60,0x60,0,0}},{'/',{0x20,0x10,8,4,2}},{' ',{0,0,0,0,0}}
  };
  for(const auto& e:g) if(e.c==c){std::memcpy(out,e.v,5);return;}
}
void text(int x,int y,const char* s,uint16_t color,int scale=2) {
  while(*s){uint8_t b[5];glyph(*s++,b);for(int cx=0;cx<5;++cx)for(int cy=0;cy<7;++cy)
    if(b[cx]&(1u<<cy))fill(x+cx*scale,y+cy*scale,scale,scale,color);x+=6*scale;}
}
const char* state_name(loop_engine::State s) {
  switch(s){case loop_engine::State::Recording:return "REC";case loop_engine::State::Overdubbing:return "DUB";
  case loop_engine::State::Playing:return "PLAY";case loop_engine::State::Stopped:return "STOP";default:return "EMPTY";}
}
uint16_t state_color(loop_engine::State s) {
  switch(s){case loop_engine::State::Recording:return C_RED;case loop_engine::State::Overdubbing:return C_ORANGE;
  case loop_engine::State::Playing:return C_GREEN;case loop_engine::State::Stopped:return C_DIM;default:return C_GRID;}
}
void draw_static() {
  fill(0,0,W,H,C_BG); fill(0,0,W,42,C_PANEL);
  text(16,10,"LOOPER 4 PISTES",C_TEXT,3);
  text(352,15,"V4.4.2",C_BLUE,2);
  for(int t=0;t<4;++t){const int y=58+t*57;fill(12,y,456,48,C_PANEL);char n[3]={'T',char('1'+t),0};text(22,y+14,n,C_TEXT,2);}
  fill(12,291,456,22,C_PANEL);
}
}
#endif

namespace {
using loop_engine::State;
[[maybe_unused]] void led_for(State s,bool& g,bool& r){g=s==State::Playing||s==State::Overdubbing;r=s==State::Recording||s==State::Overdubbing;}
const char* host_state(State s){switch(s){case State::Recording:return"REC";case State::Overdubbing:return"DUB";case State::Playing:return"PLAY";case State::Stopped:return"STOP";default:return"EMPTY";}}
}

namespace display {
void init() {
#ifdef PICO_ON_DEVICE
  spi_init(spi1, 40000000);
  gpio_set_function(kTftSck,GPIO_FUNC_SPI); gpio_set_function(kTftMosi,GPIO_FUNC_SPI);
  for(uint p:{kTftDc,kTftCs,kTftRst,kTftBl}){gpio_init(p);gpio_set_dir(p,GPIO_OUT);}
  gpio_put(kTftCs,1);gpio_put(kTftBl,0);gpio_put(kTftRst,0);sleep_ms(20);gpio_put(kTftRst,1);sleep_ms(120);
  command(0x01);sleep_ms(120); command(0x11);sleep_ms(120);
  command(0x3a);data8(0x55);       // RGB565
  command(0x36);data8(0x28);       // paysage, BGR
  command(0x21);                   // inversion adaptée aux modules ST7796 courants
  command(0x29);sleep_ms(20);gpio_put(kTftBl,1);
  for(int t=0;t<4;++t){gpio_init(kLedGreen[t]);gpio_set_dir(kLedGreen[t],GPIO_OUT);gpio_init(kLedRed[t]);gpio_set_dir(kLedRed[t],GPIO_OUT);}
  (void)kTouchSda;(void)kTouchScl;
  draw_static();
#endif
}

void refresh() {
  const auto s=loop_engine::snapshot();
#ifdef PICO_ON_DEVICE
  for(int t=0;t<4;++t){bool g=false,r=false;led_for(s.states[t],g,r);gpio_put(kLedGreen[t],g);gpio_put(kLedRed[t],r);
    const int y=58+t*57;fill(72,y+7,92,34,C_BG);text(80,y+16,state_name(s.states[t]),state_color(s.states[t]),2);
    fill(174,y+12,274,22,C_BG);const int progress=s.length>0?std::clamp((s.position*270)/s.length,0,270):0;fill(176,y+14,progress,18,state_color(s.states[t]));
    char lv[12];std::snprintf(lv,sizeof(lv),"%d",int(s.controls.levels[t]*100.f));fill(410,y+35,38,10,C_PANEL);text(418,y+36,lv,C_DIM,1);
  }
  fill(16,294,448,16,C_PANEL);char footer[64];std::snprintf(footer,sizeof(footer),"%4.1FS %s %s X%3.1F",
    s.length/float(loop_engine::kSampleRate),s.controls.sync?"SYNC":"FREE",s.controls.reverse?"REV":"FWD",
    s.controls.speed*(s.controls.half_speed?0.5f:1.f));text(22,296,footer,C_TEXT,1);
#else
  std::printf("looper %d/%d : %s %s %s %s speed %.2f%s%s\n",s.position,s.length,
    host_state(s.states[0]),host_state(s.states[1]),host_state(s.states[2]),host_state(s.states[3]),
    s.controls.speed,s.controls.reverse?" REV":"",s.controls.half_speed?" /2":"");
#endif
}
}  // namespace display
