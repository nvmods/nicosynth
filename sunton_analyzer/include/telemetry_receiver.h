#pragma once
#include <cstdint>
#include "telemetry_protocol.h"

namespace telemetry_receiver {

struct State {
  telemetry_protocol::StatusPayload status{};
  telemetry_protocol::WaveformPayload waveform{};
  bool new_status = false;
  bool new_waveform = false;
  uint32_t valid_packets = 0;
  uint32_t crc_errors = 0;
};

extern State state;

void init();
void poll();
void send_command(telemetry_protocol::CommandId command,
                  uint8_t value_u8,
                  uint16_t value_u16 = 0);

}  // namespace telemetry_receiver
