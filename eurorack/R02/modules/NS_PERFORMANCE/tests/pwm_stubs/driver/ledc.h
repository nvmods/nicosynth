#pragma once
#include <array>
#include <cstdint>
#include "esp_err.h"
enum ledc_mode_t{LEDC_LOW_SPEED_MODE};
enum ledc_timer_t{LEDC_TIMER_0};
enum ledc_timer_bit_t{LEDC_TIMER_12_BIT=12};
enum ledc_channel_t{LEDC_CHANNEL_0,LEDC_CHANNEL_1,LEDC_CHANNEL_2,LEDC_CHANNEL_3};
enum ledc_intr_type_t{LEDC_INTR_DISABLE};
enum ledc_clk_cfg_t{LEDC_USE_APB_CLK};
struct ledc_timer_config_t{
 ledc_mode_t speed_mode; ledc_timer_bit_t duty_resolution; ledc_timer_t timer_num;
 uint32_t freq_hz; ledc_clk_cfg_t clk_cfg;
};
struct ledc_channel_config_t{
 int gpio_num; ledc_mode_t speed_mode; ledc_channel_t channel; ledc_intr_type_t intr_type;
 ledc_timer_t timer_sel; uint32_t duty; uint32_t hpoint;
};
namespace stub {
inline ledc_timer_config_t timer{};
inline std::array<ledc_channel_config_t,4> channels{};
inline std::array<uint32_t,4> active{},pending{};
inline int failChannel=-1;
}
inline esp_err_t ledc_timer_config(const ledc_timer_config_t* t){stub::timer=*t;return ESP_OK;}
inline esp_err_t ledc_channel_config(const ledc_channel_config_t* c){
 stub::channels.at(c->channel)=*c;stub::active.at(c->channel)=c->duty;return ESP_OK;
}
inline esp_err_t ledc_set_duty(ledc_mode_t,ledc_channel_t c,uint32_t d){
 if(c==stub::failChannel)return -1;
 stub::pending.at(c)=d;return ESP_OK;
}
inline esp_err_t ledc_update_duty(ledc_mode_t,ledc_channel_t c){
 stub::active.at(c)=stub::pending.at(c);return ESP_OK;
}
