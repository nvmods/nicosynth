#pragma once
#include <cstdint>
#include "telemetry_protocol.h"

namespace telemetry {

struct AudioTaps {
  float vco1;
  float vco2;
  float source_mix;
  float drive;
  float vcf;
  float vca;
  float fx;
  float master;
};

void init();
void start();
void push_audio_taps(const AudioTaps& taps);
void set_sequencer_state(float bpm, uint8_t step);
void set_active_patch_count(uint16_t count);

}  // namespace telemetry
