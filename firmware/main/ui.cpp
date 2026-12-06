#include "ui.h"
#include "config.h"
#include "digital_io.h"
#include "sequencer.h"
#include "audio.h"
#include "segment_display.h"
#include "parameters.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace {
const char* TAG = "ui";
int8_t enc_pos = 0, last_enc = 0;
uint8_t last_ui = 0xff;
uint8_t page = 0;
bool rec_armed = false;

void task(void*) {
  uint8_t last = 0;
  while (true) {
    // Décodage quadrature simple sur front de A.
    const uint8_t a = uint8_t(gpio_get_level(hw::ENC_A));
    const uint8_t b = uint8_t(gpio_get_level(hw::ENC_B));
    const uint8_t state = uint8_t((a << 1) | b);
    if (state != last) {
      if (a && !(last >> 1)) { enc_pos += b ? -1 : 1; ESP_LOGD(TAG, "encodeur %d", enc_pos); }
      last = state;
    }
    // Registre "UI" : bit0 = poussoir d'encodeur, bits 1 à 7 = transport
    // (Run, Stop, Rec, Page, Shift, F1, F2), tous actifs bas.
    const uint8_t ui = dio::ui_inputs();
    const uint8_t pressed = uint8_t(last_ui & ~ui);
    if (pressed & 0x02) sequencer::set_running(true);        // Run
    if (pressed & 0x04) {                                     // Stop
      sequencer::set_running(false);
      audio::note_off();
    }
    if (pressed & 0x08) rec_armed = !rec_armed;               // Rec
    if (pressed & 0x10) {                                     // Page
      page = uint8_t((page + 1) & 0x03);
      segment_display::show_pattern(page);
    }
    if (pressed & 0x20) {                                     // Shift + encodeur
      sequencer::reset_position();
      audio::release_manual();
    }
    if (pressed & 0x40) {                                     // F1 : paraphonie
      sequencer::toggle_paraphonic();
      ESP_LOGI(TAG, "mode paraphonique %s",
               sequencer::paraphonic() ? "actif" : "inactif");
    }
    if (pressed & 0x01) sequencer::toggle_running();          // poussoir encodeur
    if (pressed) ESP_LOGI(TAG, "touche(s) 0x%02x", pressed);
    last_ui = ui;

    // L'encodeur règle le tempo tant qu'aucune page n'est ouverte.
    if (enc_pos != last_enc) {
      const float delta = float(enc_pos - last_enc) * 0.01f;
      auto& p = synth::gParams;
      p.set(synth::Param::Tempo, p.get(synth::Param::Tempo) + delta);
      last_enc = enc_pos;
    }
    vTaskDelay(pdMS_TO_TICKS(2));
  }
}
} // namespace

namespace ui {
void init() {
  gpio_config_t in{};
  in.mode = GPIO_MODE_INPUT;
  in.pull_up_en = GPIO_PULLUP_ENABLE;
  in.pin_bit_mask = (1ULL << hw::ENC_A) | (1ULL << hw::ENC_B);
  gpio_config(&in);
  ESP_LOGI(TAG, "UI prête (encodeur GPIO, poussoirs sur chaîne 74HC165)");
}
void start() { xTaskCreatePinnedToCore(task, "ui", 2560, nullptr, 4, nullptr, 1); }
} // namespace ui
