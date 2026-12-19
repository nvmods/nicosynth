#pragma once
#include "pins.hpp"
#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_err.h"
#include <array>
#include <algorithm>
#include <cstdint>

namespace pwmcv {
constexpr unsigned frequency=19000;
constexpr uint16_t maxDuty=4095;
constexpr auto speed=LEDC_LOW_SPEED_MODE;
constexpr auto timerNumber=LEDC_TIMER_0;

inline void init(){
 // Hardware pulldowns keep all four filter inputs low during reset.
 for(int p:pins::PWM_CV){
  ESP_ERROR_CHECK(gpio_set_level(gpio_num_t(p),0));
  ESP_ERROR_CHECK(gpio_set_direction(gpio_num_t(p),GPIO_MODE_OUTPUT));
 }
 ledc_timer_config_t timer{};
 timer.speed_mode=speed;
 timer.duty_resolution=LEDC_TIMER_12_BIT;
 timer.timer_num=timerNumber;
 timer.freq_hz=frequency;
 timer.clk_cfg=LEDC_USE_APB_CLK;
 ESP_ERROR_CHECK(ledc_timer_config(&timer));
 for(int i=0;i<4;i++){
  ledc_channel_config_t ch{};
  ch.gpio_num=pins::PWM_CV[i];
  ch.speed_mode=speed;
  ch.channel=ledc_channel_t(i);
  ch.intr_type=LEDC_INTR_DISABLE;
  ch.timer_sel=timerNumber;
  ch.duty=0;
  ch.hpoint=0;
  ESP_ERROR_CHECK(ledc_channel_config(&ch));
 }
}
inline bool apply(const std::array<uint16_t,4>& levels){
 bool ok=true;
 for(int i=0;i<4;i++){
  const auto ch=ledc_channel_t(i);
  // 4096 is forbidden with maximum resolution on S3; 4095 is nearly full scale.
  if(ledc_set_duty(speed,ch,std::min<uint16_t>(levels[i],maxDuty))!=ESP_OK ||
     ledc_update_duty(speed,ch)!=ESP_OK)ok=false;
 }
 return ok;
}
}
