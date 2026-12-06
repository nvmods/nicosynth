#include "audio.h"
#include "control_bus.h"
#include "sequencer.h"
#include "ui.h"
#include "patch_matrix.h"
#include "telemetry.h"
#include "segment_display.h"
#include "digital_io.h"
#include "shift_bus.h"
#include "performance_control.h"
#include "launchpad_surface.h"
#include "usb_midi_host.h"
#include "looper_link.h"
#include "esp_log.h"
#include "bench_profile.h"
extern "C" void app_main(){
  ESP_LOGI("main","PATCHCORE RC4 BANC 2 tranches, roles %d/%d, USB arme=%d",bench::roles[0],bench::roles[1],BENCH_USB_ARMED);
  // Le bus 595/165 doit être initialisé avant les ADC, les commandes et le patch.
  shift_bus::init();
  // dio et segment_display avant le moteur : le séquenceur et l'UI lisent
  // leurs états dès le premier bloc audio.
  dio::init(); segment_display::init();
  audio::init(); controls::init();
  patch_matrix::init(); sequencer::init(); ui::init();
  performance::init(); launchpad_surface::init();
  usb_midi_host::init(launchpad_surface::on_midi);
  looper_link::init(); telemetry::init();
  audio::start(); controls::start();
  patch_matrix::start(); sequencer::start(); ui::start();
  looper_link::start(); telemetry::start(); dio::start();
  usb_midi_host::start(); launchpad_surface::start();
}
