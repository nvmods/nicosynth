#include "runtime.hpp"
#include "pins.hpp"
#include "usb_midi.hpp"
#include "driver/gpio.h"
#include "driver/uart.h"
#include "driver/i2c.h"
#ifdef NS_PERFORMANCE_PWM_CV
#include "pwm_cv.hpp"
#endif
#include "esp_timer.h"
#include "esp_log.h"
#include "nvs_flash.h"
#include "nvs.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include <atomic>
#include <cstdio>
#include <cstring>
using namespace nsperf;
namespace {
constexpr char TAG[]="performance";
constexpr i2c_port_t I2C=I2C_NUM_0;
constexpr uart_port_t MIDI=UART_NUM_1;
QueueHandle_t rx=nullptr;std::atomic<bool> panicRequested{false};
struct Message {uint8_t status,a,b;};
bool i2cWrite(uint8_t addr,const uint8_t* b,size_t n){
 return i2c_master_write_to_device(I2C,addr,b,n,pdMS_TO_TICKS(5))==ESP_OK;
}
struct Hardware:Output {
 std::array<uint16_t,4> levels{};bool cvDirty=true;
 void midi(uint8_t s,uint8_t a,uint8_t b)override{uint8_t msg[]={s,a,b};uart_write_bytes(MIDI,msg,3);}
 void realtime(uint8_t s)override{uart_write_bytes(MIDI,&s,1);}
 void clock(bool h)override{gpio_set_level(gpio_num_t(pins::CLOCK),h);}
 void reset(bool h)override{gpio_set_level(gpio_num_t(pins::RESET),h);}
 void cv(int i,uint16_t c)override{if(i>=0&&i<4){levels[i]=std::min<uint16_t>(c,4095);cvDirty=true;}}
#ifdef NS_PERFORMANCE_PWM_CV
 bool initCV(){pwmcv::init();return true;}
 void flush(){if(cvDirty)cvDirty=!pwmcv::apply(levels);}
#else
 bool initCV(){ // multi-write explicitly selects the VDD reference; no EEPROM write
  bool ok=true;for(int i=0;i<4;i++){uint8_t b[]={uint8_t(0x40|(i<<1)),0,0};ok=i2cWrite(pins::DAC_ADDR,b,3)&&ok;}return ok;
 }
 void flush(){if(!cvDirty)return;uint8_t b[8];for(int i=0;i<4;i++){b[2*i]=levels[i]>>8;b[2*i+1]=levels[i]&255;}
  if(i2cWrite(pins::DAC_ADDR,b,8))cvDirty=false;}
#endif
} hw;
Runtime run(hw);
void onRx(uint8_t s,uint8_t a,uint8_t b){Message m{s,a,b};if(xQueueSend(rx,&m,0)!=pdTRUE)panicRequested=true;}
void onLost(){panicRequested=true;}
bool safeConfig(Config&c){
 if(c.mode>Random||c.scale>Pentatonic||c.order>Bounce||c.tonic>11||c.octaves<1||c.octaves>3||c.length<1||c.length>16||c.gate<5||c.gate>95||c.swing>50||c.channel>15||c.bpm<30||c.bpm>300)return false;
 for(auto n:c.pattern)if(n!=Rest&&(n< -24||n>24))return false;
 return true;
}
bool legacy=false;uint8_t slot=0;
struct Preset{uint32_t magic; Config config; uint8_t legacy;};
constexpr uint32_t magic=0x4e535031; // NSP1
bool preset(bool save){
 nvs_handle_t nvs;if(nvs_open("performance",NVS_READWRITE,&nvs)!=ESP_OK)return false;
 char key[5];std::snprintf(key,sizeof(key),"p%u",slot);bool ok=false;
 if(save){Preset p{};p.magic=magic;p.config=run.config;p.legacy=legacy;ok=nvs_set_blob(nvs,key,&p,sizeof(p))==ESP_OK&&nvs_commit(nvs)==ESP_OK;}
 else{Preset p{};size_t sz=sizeof(p);ok=nvs_get_blob(nvs,key,&p,&sz)==ESP_OK&&sz==sizeof(p)&&p.magic==magic&&p.legacy<=1&&safeConfig(p.config);
  if(ok){run.setConfig(p.config);legacy=p.legacy;}}
 nvs_close(nvs);return ok;
}
// Compact 5x7 uppercase display; an absent OLED does not prevent playing.
constexpr const char* chars="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ -:";
constexpr uint8_t font[][5]={
 {0x3e,0x51,0x49,0x45,0x3e},{0,0x42,0x7f,0x40,0},{0x42,0x61,0x51,0x49,0x46},{0x21,0x41,0x45,0x4b,0x31},{0x18,0x14,0x12,0x7f,0x10},{0x27,0x45,0x45,0x45,0x39},{0x3c,0x4a,0x49,0x49,0x30},{1,0x71,9,5,3},{0x36,0x49,0x49,0x49,0x36},{6,0x49,0x49,0x29,0x1e},
 {0x7e,0x11,0x11,0x11,0x7e},{0x7f,0x49,0x49,0x49,0x36},{0x3e,0x41,0x41,0x41,0x22},{0x7f,0x41,0x41,0x22,0x1c},{0x7f,0x49,0x49,0x49,0x41},{0x7f,9,9,9,1},{0x3e,0x41,0x49,0x49,0x7a},{0x7f,8,8,8,0x7f},{0,0x41,0x7f,0x41,0},{0x20,0x40,0x41,0x3f,1},{0x7f,8,0x14,0x22,0x41},{0x7f,0x40,0x40,0x40,0x40},{0x7f,2,0xc,2,0x7f},{0x7f,4,8,0x10,0x7f},{0x3e,0x41,0x41,0x41,0x3e},{0x7f,9,9,9,6},{0x3e,0x41,0x51,0x21,0x5e},{0x7f,9,0x19,0x29,0x46},{0x46,0x49,0x49,0x49,0x31},{1,1,0x7f,1,1},{0x3f,0x40,0x40,0x40,0x3f},{0x1f,0x20,0x40,0x20,0x1f},{0x3f,0x40,0x38,0x40,0x3f},{0x63,0x14,8,0x14,0x63},{7,8,0x70,8,7},{0x61,0x51,0x49,0x45,0x43},
 {0,0,0,0,0},{8,8,8,8,8},{0,0x36,0x36,0,0}
};
bool oled=false;
bool oledInit(){const uint8_t init[]={0,0xae,0x20,0x02,0xa8,0x3f,0xd3,0,0x40,0xa1,0xc8,0xda,0x12,0x81,0x7f,0xa4,0xa6,0xd5,0x80,0x8d,0x14,0xaf};return i2cWrite(pins::OLED_ADDR,init,sizeof(init));}
void line(int page,const char* s){
 if(!oled)return;uint8_t command[]={0,uint8_t(0xb0|page),0,0x10};
 if(!i2cWrite(pins::OLED_ADDR,command,sizeof(command))){oled=false;return;}
 uint8_t data[129]{};data[0]=0x40;int x=1;
 for(;*s&&x<=123;s++,x+=6){auto p=std::strchr(chars,*s);if(p)std::memcpy(data+x,font[p-chars],5);}
 if(!i2cWrite(pins::OLED_ADDR,data,sizeof(data)))oled=false;
}
const char* modes[]={"DIRECT","GAMME","ARPEG","ACCORD","RIFF","SEQ","RANDOM"};
const char* fields[]={"BPM","GATE","SWING","GAMME","TONIQUE","OCTAVES","ORDRE","LONGUEUR","PAS","INTERVALLE","PRESET","SURFACE","CANAL"};
int field=0,editStep=0;bool dirty=true;
int value(){
 auto& c=run.config;switch(field){case 0:return c.bpm;case 1:return c.gate;case 2:return c.swing;case 3:return c.scale;case 4:return c.tonic;case 5:return c.octaves;case 6:return c.order;case 7:return c.length;case 8:return editStep+1;case 9:return c.pattern[editStep];case 10:return slot+1;case 11:return legacy;default:return c.channel+1;}
}
void edit(int d){
 Config c=run.config;auto adj=[&](int v,int lo,int hi){return std::clamp(v+d,lo,hi);};
 switch(field){case 0:c.bpm=adj(c.bpm,30,300);break;case 1:c.gate=adj(c.gate,5,95);break;case 2:c.swing=adj(c.swing,0,50);break;case 3:c.scale=ScaleType(adj(c.scale,0,3));break;case 4:c.tonic=adj(c.tonic,0,11);break;case 5:c.octaves=adj(c.octaves,1,3);break;case 6:c.order=Order(adj(c.order,0,2));break;case 7:c.length=adj(c.length,1,16);break;
 case 8:editStep=adj(editStep,0,15);dirty=true;return;
 case 9:{int p=c.pattern[editStep]==Rest?25:c.pattern[editStep];p=adj(p,-24,25);c.pattern[editStep]=p==25?Rest:p;break;}
 case 10:slot=adj(slot,0,3);dirty=true;return;case 11:legacy=adj(legacy,0,1);break;
 case 12:c.channel=adj(c.channel,0,15);break;}
 run.setConfig(c);dirty=true;
}
void render(){
 if(!oled)return;char b[22];line(0,"NICOSYNTH PERFORM");
 std::snprintf(b,sizeof(b),"%s %s",modes[run.config.mode],run.config.hold?"HOLD":"");line(2,b);
 if(field==9&&value()==Rest)std::snprintf(b,sizeof(b),"%s -",fields[field]);else std::snprintf(b,sizeof(b),"%s %d",fields[field],value());line(4,b);
 line(6,usbmidi::fault()?"USB FAULT":usbmidi::connected()?"USB CONNECTE":"USB ATTENTE");
}
struct Button{int pin;bool raw=false,stable=false;uint64_t change=0,down=0;bool update(uint64_t ms){bool v=!gpio_get_level(gpio_num_t(pin));if(v!=raw){raw=v;change=ms;}if(stable==raw||ms-change<25)return false;stable=raw;if(stable)down=ms;return true;}};
Button mode{pins::MODE},hold{pins::HOLD},play{pins::PLAY},stop{pins::STOP},enc{pins::ENC_SW};
void beginDemo(uint64_t now){run.stop();run.press(60+run.config.tonic,100,now);}
void buttonTick(uint64_t ms,uint64_t now){
 if(mode.update(ms)&&mode.stable){Config c=run.config;c.mode=Mode((c.mode+1)%7);run.setConfig(c);dirty=true;}
 if(hold.update(ms)&&hold.stable){run.config.hold=!run.config.hold;if(!run.config.hold&&!run.count)run.stop();dirty=true;}
 if(play.update(ms)&&play.stable)beginDemo(now);
 if(stop.update(ms)&&stop.stable){run.panic();dirty=true;}
 if(enc.update(ms)&&!enc.stable){auto len=ms-enc.down;
  if(len>=1800){if(!preset(true))ESP_LOGW(TAG,"preset save failed");}
  else if(len>=700){if(!preset(false))ESP_LOGW(TAG,"preset load failed");}
  else field=(field+1)%13;dirty=true;
 }
 // Gray-code encoder, one change per full detent.
 static int last=3,acc=0;constexpr int8_t delta[]={0,-1,1,0,1,0,0,-1,-1,0,0,1,0,1,-1,0};
 int ab=(gpio_get_level(gpio_num_t(pins::ENC_A))<<1)|gpio_get_level(gpio_num_t(pins::ENC_B));
 if(ab!=last){acc+=delta[(last<<2)|ab];last=ab;if(acc>=4||acc<=-4){edit(acc>0?1:-1);acc=0;}}
}
void message(Message m,uint64_t now){
 uint8_t kind=m.status&0xf0;
 if(legacy&&(kind==0x90||kind==0x80)){
  int row=m.a>>4,col=m.a&15;bool down=kind==0x90&&m.b;
  if(row<8&&col<8){
   if(row<2){if(down){Config c=run.config;int i=row*8+col;c.pattern[i]=c.pattern[i]==Rest?0:Rest;run.setConfig(c);dirty=true;}return;}
   if(row<4){uint8_t n=48+(row-2)*8+col;if(down)run.press(n,m.b,now);else run.release(n);return;}
   if(!down)return;
   if(row==4&&col<7){Config c=run.config;c.mode=Mode(col);run.setConfig(c);dirty=true;}
   if(row==5&&col<4){slot=col;preset(false);dirty=true;}
   if(row==6&&col==0){run.config.hold=!run.config.hold;if(!run.config.hold&&!run.count)run.stop();dirty=true;}
   if(row==6&&col==1){run.panic();dirty=true;}
   if(row==6&&col==2)beginDemo(now);
   return;
  }
 }
 run.input(m.status,m.a,m.b,now);
}
}
extern "C" void app_main(){
 esp_err_t nv=nvs_flash_init();if(nv==ESP_ERR_NVS_NO_FREE_PAGES||nv==ESP_ERR_NVS_NEW_VERSION_FOUND){nvs_flash_erase();nvs_flash_init();}
 for(int p:{pins::CLOCK,pins::RESET}){gpio_set_direction(gpio_num_t(p),GPIO_MODE_OUTPUT);gpio_set_level(gpio_num_t(p),0);}
 for(int p:{pins::ENC_A,pins::ENC_B,pins::ENC_SW,pins::MODE,pins::HOLD,pins::PLAY,pins::STOP}){gpio_set_direction(gpio_num_t(p),GPIO_MODE_INPUT);gpio_set_pull_mode(gpio_num_t(p),GPIO_PULLUP_ONLY);}
 uart_config_t u{};u.baud_rate=31250;u.data_bits=UART_DATA_8_BITS;u.parity=UART_PARITY_DISABLE;u.stop_bits=UART_STOP_BITS_1;u.flow_ctrl=UART_HW_FLOWCTRL_DISABLE;u.source_clk=UART_SCLK_DEFAULT;
 ESP_ERROR_CHECK(uart_param_config(MIDI,&u));ESP_ERROR_CHECK(uart_set_pin(MIDI,pins::MIDI_TX,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE));ESP_ERROR_CHECK(uart_driver_install(MIDI,256,256,0,nullptr,0));
 i2c_config_t i{};i.mode=I2C_MODE_MASTER;i.sda_io_num=gpio_num_t(pins::SDA);i.scl_io_num=gpio_num_t(pins::SCL);i.master.clk_speed=400000;
 ESP_ERROR_CHECK(i2c_param_config(I2C,&i));ESP_ERROR_CHECK(i2c_driver_install(I2C,i.mode,0,0,0));
 if(!hw.initCV())ESP_LOGW(TAG,"MCP4728 not found");
#ifdef NS_PERFORMANCE_PWM_CV
 ESP_LOGI(TAG,"CV backend: PWM 12-bit, 19 kHz; GPIO18/21/1/2");
#else
 ESP_LOGI(TAG,"CV backend: MCP4728 I2C");
#endif
 oled=oledInit();
 rx=xQueueCreate(128,sizeof(Message));configASSERT(rx);preset(false);run.panic();hw.flush();
 if(!usbmidi::start(onRx,onLost))ESP_LOGE(TAG,"USB Host failed; VBUS off");
 bool connected=false;uint64_t lastDisplay=0,lastCV=0;
 while(true){
  uint64_t now=esp_timer_get_time();
  if(panicRequested.exchange(false)){xQueueReset(rx);run.panic();hw.flush();dirty=true;}
  Message m{};for(int n=0;n<32&&xQueueReceive(rx,&m,0)==pdTRUE;n++)message(m,now);
  buttonTick(now/1000,now);run.tick(now);
  if(now-lastCV>=5000){hw.flush();lastCV=now;}
  if(connected!=usbmidi::connected()){connected=usbmidi::connected();dirty=true;}
  // Never update the slow OLED while a timed motif is running.
  if(dirty&&!run.playing&&now-lastDisplay>100000){render();dirty=false;lastDisplay=now;}
  vTaskDelay(pdMS_TO_TICKS(1));
 }
}
