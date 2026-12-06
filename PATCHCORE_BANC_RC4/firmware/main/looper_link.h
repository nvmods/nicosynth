#pragma once
#include <cstdint>

namespace looper_link {
enum class Command : uint8_t { Stop=0, Record=1, Play=2, Overdub=3, Clear=4, Save=5 };
struct Controls {
  float levels[4];
  float input_gain;
  float fade;
  float speed;
  bool sync;
  bool reverse;
  bool half_speed;
};
void init();
void start();
void trigger(Command command,int track);
void set_transport(float bpm,int steps,bool running);
void set_controls(const Controls& controls);
}  // namespace looper_link
