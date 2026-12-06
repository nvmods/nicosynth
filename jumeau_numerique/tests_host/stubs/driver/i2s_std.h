#pragma once
#include <cstddef>
using i2s_chan_handle_t=void*;
constexpr int I2S_NUM_0=0,I2S_ROLE_MASTER=0,I2S_DATA_BIT_WIDTH_16BIT=16,I2S_SLOT_MODE_STEREO=2,I2S_GPIO_UNUSED=-1;
struct i2s_chan_config_t{int dma_desc_num,dma_frame_num;bool auto_clear;};
struct i2s_std_config_t{int clk_cfg,slot_cfg;struct {int mclk,bclk,ws,dout,din;struct{bool a,b,c;} invert_flags;}gpio_cfg;};
#define I2S_CHANNEL_DEFAULT_CONFIG(...) i2s_chan_config_t{}
#define I2S_STD_CLK_DEFAULT_CONFIG(...) 0
#define I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(...) 0
inline int i2s_new_channel(i2s_chan_config_t*,i2s_chan_handle_t*,void*){return 0;}
inline int i2s_channel_init_std_mode(i2s_chan_handle_t,i2s_std_config_t*){return 0;}
inline int i2s_channel_enable(i2s_chan_handle_t){return 0;}
inline int i2s_channel_write(i2s_chan_handle_t,const void*,size_t,size_t*,int){return 0;}
