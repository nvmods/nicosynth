#pragma once
#include <array>
#include <cstdint>
namespace patch_layout {
inline constexpr std::array<uint8_t,36> source_bits = {0,1,8,9,40,16,48,17,72,24,25,32,33,56,57,26,2,41,80,81,82,120,121,122,64,65,66,58,88,89,90,91,112,113,114,115};
inline constexpr std::array<uint8_t,57> dest_bits = {0,1,2,3,8,9,10,11,16,17,18,19,24,25,26,32,33,34,35,40,41,42,48,49,50,56,57,58,64,65,66,72,73,74,75,80,81,82,88,89,90,91,96,97,98,104,105,106,107,112,113,114,115,120,121,122,123};
inline constexpr int usb_oc_bit = 15*8+4;
}
