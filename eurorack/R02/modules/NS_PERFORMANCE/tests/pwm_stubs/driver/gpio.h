#pragma once
#include <array>
#include "esp_err.h"
using gpio_num_t=int;
constexpr int GPIO_MODE_OUTPUT=1;
namespace stub {
inline std::array<int,49> pinLevels{};
inline std::array<int,49> pinModes{};
}
inline esp_err_t gpio_set_level(gpio_num_t pin,int level){stub::pinLevels.at(pin)=level;return ESP_OK;}
inline esp_err_t gpio_set_direction(gpio_num_t pin,int mode){stub::pinModes.at(pin)=mode;return ESP_OK;}
