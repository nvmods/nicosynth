// Carte looper RP2350B / PGA2350 — V4.4.2.
// Cœur 1 : audio. Cœur 0 : UART, TFT et sauvegarde future.
#include "display.h"
#include "audio_i2s.h"
#include "link.h"
#include "loop_engine.h"
#include <cstdint>
#include <cstdio>

#ifdef PICO_ON_DEVICE
#include "hardware/psram.h"
#include "pico/multicore.h"
#include "pico/stdlib.h"
#endif

namespace {
// PGA2350 : 8 Mio de PSRAM. 18 s x 4 pistes x 48 kHz x 16 bits = 6,91 Mio.
constexpr int kPsramSamplesPerTrack = 18 * loop_engine::kSampleRate;
// Repli sûr si la PSRAM n'est pas disponible : 0,83 s par piste et 320 ko.
constexpr int kFallbackSamplesPerTrack = 40000;
int16_t fallback_storage[loop_engine::kTracks * kFallbackSamplesPerTrack];
int16_t* storage = fallback_storage;
int samples_per_track = kFallbackSamplesPerTrack;

}

#ifndef PICO_ON_DEVICE
int main(){
  loop_engine::init(storage,samples_per_track);link::init();display::init();display::refresh();
  std::printf("looper hote: %d pistes, %.2f s/piste\n",loop_engine::kTracks,double(samples_per_track)/loop_engine::kSampleRate);return 0;
}
#else
int main(){
  stdio_init_all();
  psram_or_malloc(loop_audio, int16_t, psram_storage,
                  loop_engine::kTracks * kPsramSamplesPerTrack);
  if (psram_storage && psram_check_address(psram_storage +
      loop_engine::kTracks * kPsramSamplesPerTrack - 1)) {
    storage=psram_storage;samples_per_track=kPsramSamplesPerTrack;
  }
  loop_engine::init(storage,samples_per_track);link::init();display::init();
  std::printf("looper: %.1f s/piste, memoire %s\n",double(samples_per_track)/loop_engine::kSampleRate,
              storage==fallback_storage?"SRAM interne":"PSRAM");
  audio_i2s::init();
  multicore_launch_core1(audio_i2s::run);
  while(true){link::poll();display::refresh();
    // Le drapeau est consommé ici ; l'écriture microSD sera ajoutée dans une
    // révision ultérieure sans jamais bloquer le cœur audio.
    if(loop_engine::take_save_request())std::printf("SAVE demande : pilote microSD non encore active\n");
    sleep_ms(80);
  }
}
#endif
