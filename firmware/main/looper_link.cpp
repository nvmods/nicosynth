#include "looper_link.h"
#include "config.h"
#include <atomic>
#include <cstdio>
#include <cstring>
#include "driver/uart.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace {
const char* TAG="looper";constexpr uart_port_t kUart=UART_NUM_2;
std::atomic<uint32_t> pending{0},transport{0};std::atomic<bool> transport_dirty{true};
std::atomic<uint32_t> control_bits[7];std::atomic<uint8_t> control_flags{0};std::atomic<bool> controls_dirty{true};
uint32_t bits(float v){uint32_t b;std::memcpy(&b,&v,4);return b;}float value(uint32_t b){float v;std::memcpy(&v,&b,4);return v;}
void send(const char* s){uart_write_bytes(kUart,s,std::strlen(s));}
void task(void*){
  char b[180];
  while(true){
    uint32_t cmds=pending.exchange(0);
    for(int t=0;t<4;++t){const uint32_t n=(cmds>>(t*4))&15;if(n){std::snprintf(b,sizeof(b),"C%u%u\n",unsigned(n-1),unsigned(t));send(b);}}
    if(transport_dirty.exchange(false)){const uint32_t v=transport.load();std::snprintf(b,sizeof(b),"T%u,%u,%u\n",unsigned(v>>16),unsigned((v>>1)&0x7fff),unsigned(v&1));send(b);}
    if(controls_dirty.exchange(false)){
      const uint8_t f=control_flags.load();
      std::snprintf(b,sizeof(b),"P%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%u\n",
        value(control_bits[0].load()),value(control_bits[1].load()),value(control_bits[2].load()),value(control_bits[3].load()),
        value(control_bits[4].load()),value(control_bits[5].load()),value(control_bits[6].load()),unsigned(f));send(b);
    }
    vTaskDelay(pdMS_TO_TICKS(5));
  }
}
}
namespace looper_link {
void init(){uart_config_t c{};c.baud_rate=115200;c.data_bits=UART_DATA_8_BITS;c.parity=UART_PARITY_DISABLE;c.stop_bits=UART_STOP_BITS_1;c.flow_ctrl=UART_HW_FLOWCTRL_DISABLE;c.source_clk=UART_SCLK_DEFAULT;
 ESP_ERROR_CHECK(uart_driver_install(kUart,256,512,0,nullptr,0));ESP_ERROR_CHECK(uart_param_config(kUart,&c));ESP_ERROR_CHECK(uart_set_pin(kUart,hw::LOOPER_UART_TX,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE));
 for(int i=0;i<4;++i)control_bits[i].store(bits(1.f));control_bits[4].store(bits(1.f));control_bits[5].store(bits(0.f));control_bits[6].store(bits(1.f));
 ESP_LOGI(TAG,"Liaison looper GPIO %d, 115200 bauds",int(hw::LOOPER_UART_TX));}
void start(){xTaskCreatePinnedToCore(task,"looper_link",3072,nullptr,6,nullptr,1);}
void trigger(Command c,int track){if(track<0||track>3)return;const uint32_t n=uint32_t(c)+1,mask=15u<<(track*4);uint32_t e=pending.load(),d;do{d=(e&~mask)|(n<<(track*4));}while(!pending.compare_exchange_weak(e,d));}
void set_transport(float bpm,int steps,bool running){const uint32_t v=(uint32_t(bpm)<<16)|(uint32_t(steps&0x7fff)<<1)|(running?1u:0u);if(transport.exchange(v)!=v)transport_dirty.store(true);}
void set_controls(const Controls& c){const float vals[7]={c.levels[0],c.levels[1],c.levels[2],c.levels[3],c.input_gain,c.fade,c.speed};bool changed=false;for(int i=0;i<7;++i){const uint32_t v=bits(vals[i]);if(control_bits[i].exchange(v)!=v)changed=true;}const uint8_t f=uint8_t((c.sync?1:0)|(c.reverse?2:0)|(c.half_speed?4:0));if(control_flags.exchange(f)!=f)changed=true;if(changed)controls_dirty.store(true);}
}
