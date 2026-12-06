#pragma once
#include <cstddef>
#include <cstdint>

namespace telemetry_protocol {

constexpr uint8_t kSync0 = 0xA5;
constexpr uint8_t kSync1 = 0x5A;
constexpr uint16_t kWaveSamples = 512;

enum class PacketType : uint8_t {
  Status = 0x01,
  Waveform = 0x02,
  PatchSummary = 0x03,
  Command = 0x80,
};

enum class CommandId : uint8_t {
  SetTap = 1,
  SetDecimation = 2,
  SetFps = 3,
  RequestStatus = 4,
};

enum class TapId : uint8_t {
  Vco1 = 0,
  Vco2 = 1,
  SourceMix = 2,
  Drive = 3,
  Vcf = 4,
  Vca = 5,
  Fx = 6,
  Master = 7,
};

#pragma pack(push, 1)
struct PacketHeader {
  uint8_t sync0;
  uint8_t sync1;
  uint8_t type;
  uint8_t sequence;
  uint16_t payload_size;
};

struct StatusPayload {
  uint16_t bpm_x10;
  uint8_t step;
  uint8_t tap;
  uint16_t rms_q15;
  uint16_t peak_q15;
  uint16_t active_patches;
  uint16_t underruns;
  uint32_t sample_rate;
};

struct WaveformPayload {
  uint8_t tap;
  uint8_t decimation;
  uint16_t sample_count;
  int16_t samples[kWaveSamples];
};

struct CommandPayload {
  uint8_t command;
  uint8_t value_u8;
  uint16_t value_u16;
};
#pragma pack(pop)

uint16_t crc16_ccitt(const uint8_t* data, size_t length);

}  // namespace telemetry_protocol
