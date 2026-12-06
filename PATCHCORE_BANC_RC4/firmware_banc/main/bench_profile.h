#pragma once
#include <array>
#include <cstdint>
#include <cstddef>
#include "bench_selection.h"
// Le firmware logique reste à 16 modules; le câblage de banc n'a que 2 cartes.
namespace bench {
constexpr std::array<int,2> roles = {BENCH_ROLE_A, BENCH_ROLE_B};
static_assert(roles[0]>=0 && roles[0]<16 && roles[1]>=0 && roles[1]<16 && roles[0]!=roles[1]);
constexpr int physical_slot(int logical) { return logical==roles[0]?0:logical==roles[1]?1:-1; }
constexpr bool present(int logical) { return physical_slot(logical)>=0; }
constexpr int tx_bytes=8, input_bytes=5; // 7 octets 595, 5 octets 165; DMA aligné
using LogicalBytes=std::array<uint8_t,16>;
using LogicalInput=std::array<uint8_t,33>;
using Frame=std::array<uint8_t,tx_bytes>;
// 595: CS_L, CS_H, AUX, LED_A, LED_B, PATCH_A, PATCH_B
constexpr Frame encode(uint16_t cs,uint8_t aux,const LogicalBytes& led,const LogicalBytes& patch) {
  return {0,patch[roles[1]],patch[roles[0]],led[roles[1]],led[roles[0]],aux,uint8_t(cs>>8),uint8_t(cs)};
}
// 165: UI, SW_A, SW_B, PATCH_A, PATCH_B. Les destinations absentes restent hautes.
constexpr LogicalInput decode(const Frame& rx) {
  LogicalInput out{}; for(auto& x:out)x=0xff;
  out[0]=rx[0];
  for(int s=0;s<2;s++) {out[1+roles[s]]=rx[1+s];out[17+roles[s]]=uint8_t(rx[3+s]|0xf0);}
  // USB_OC physique sur le dernier module; retransmis au bit logique réservé TR15.D4.
  out[32]=uint8_t((out[32]&0xef)|(rx[4]&0x10));
  return out;
}
constexpr uint16_t cs_mask_for(int logical) {
  const int p=physical_slot(logical);return p<0?uint16_t(0xffff):uint16_t(0xffffu & ~(1u<<p));
}
}
