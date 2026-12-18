#pragma once
#include <cstdint>
namespace usbmidi {
using Receive=void(*)(uint8_t,uint8_t,uint8_t);
using Lost=void(*)();
bool start(Receive rx,Lost lost);
bool connected();
bool fault();
}
