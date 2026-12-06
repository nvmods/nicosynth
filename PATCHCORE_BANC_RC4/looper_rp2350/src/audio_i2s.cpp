#include "audio_i2s.h"
#ifdef PICO_ON_DEVICE
#include "loop_engine.h"
#include "i2s.pio.h"
#include "hardware/pio.h"
#include "hardware/regs/pio.h"
#include "pico/stdlib.h"
#include <cstdint>
#include <initializer_list>
namespace {
PIO p=pio0; unsigned rx,tx,ro,to;
constexpr unsigned bck=16,ws=17,di=18,dout=19;
uint32_t fault_mask(){return (1u<<(PIO_FDEBUG_RXSTALL_LSB+rx))|(1u<<(PIO_FDEBUG_TXSTALL_LSB+tx));}
uint32_t sm_mask(){return (1u<<rx)|(1u<<tx);}
void sync(){
 pio_set_sm_mask_enabled(p,sm_mask(),false);
 pio_sm_clear_fifos(p,rx);pio_sm_clear_fifos(p,tx);
 pio_sm_restart(p,rx);pio_sm_restart(p,tx);
 pio_sm_exec(p,rx,pio_encode_jmp(ro));pio_sm_exec(p,tx,pio_encode_jmp(to));
 pio_sm_put(p,tx,0);pio_sm_put(p,tx,0);pio_sm_put(p,tx,0);pio_sm_put(p,tx,0);
 p->fdebug=fault_mask();pio_enable_sm_mask_in_sync(p,sm_mask());
}
}
namespace audio_i2s {
void init(){
 rx=pio_claim_unused_sm(p,true);tx=pio_claim_unused_sm(p,true);
 ro=pio_add_program(p,&i2s_rx_program);to=pio_add_program(p,&i2s_tx_program);
 for(unsigned pin:{bck,ws,di,dout})pio_gpio_init(p,pin);
 auto r=i2s_rx_program_get_default_config(ro);sm_config_set_in_pins(&r,di);sm_config_set_in_shift(&r,false,true,32);sm_config_set_fifo_join(&r,PIO_FIFO_JOIN_RX);
 auto t=i2s_tx_program_get_default_config(to);sm_config_set_out_pins(&t,dout,1);sm_config_set_out_shift(&t,false,true,32);sm_config_set_fifo_join(&t,PIO_FIFO_JOIN_TX);
 pio_sm_init(p,rx,ro,&r);pio_sm_init(p,tx,to,&t);pio_sm_set_consecutive_pindirs(p,tx,dout,1,true);sync();
}
void run(){
 // Prototype: dedicated core, no logging/SD/TFT on this core. Check FIFO fault
 // and re-align both directions. Target timing / long-run stress still required.
 while(true){
  if(p->fdebug&fault_mask()){sync();continue;}
  if(pio_sm_get_rx_fifo_level(p,rx)<2 || pio_sm_get_tx_fifo_level(p,tx)>6){tight_loop_contents();continue;}
  const uint32_t l=pio_sm_get(p,rx),r=pio_sm_get(p,rx);
  const int32_t lm=int16_t(l>>16),rm=int16_t(r>>16);
  const int16_t wet=loop_engine::tick(int16_t((lm+rm)/2));
  const uint32_t sample=uint32_t(uint16_t(wet))<<16;
  pio_sm_put(p,tx,sample);pio_sm_put(p,tx,sample);
 }
}
}
#endif
