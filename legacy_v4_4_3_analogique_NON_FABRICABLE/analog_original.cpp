#include "analog.h"
#include "config.h"
#include "shift_bus.h"
#include "switches.h"
#include <algorithm>
#include <atomic>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_log.h"

namespace {
const char* TAG = "analog";
spi_device_handle_t dac = nullptr;
std::atomic<uint8_t> g_mode{uint8_t(analog::Mode::Bypass)};
uint16_t last_word[2] = {0xffff, 0xffff};

// MCP4822 : mot de 16 bits, MSB en tête.
//   bit15 = canal (0 = A, 1 = B)
//   bit13 = gain  (1 = x1 donc pleine échelle 2,048 V, 0 = x2)
//   bit12 = /SHDN (1 = actif)
//   bits 11..0 = valeur
// Le gain x1 est le bon choix ici : 2,048 V correspond exactement au haut de
// la plage de commande du SSI2164, donc on utilise les 12 bits utiles.
void write_channel(int channel, uint16_t value) {
  const uint16_t word = uint16_t((channel ? 0x8000 : 0x0000) | 0x3000 |
                                 (value & 0x0fff));
  if (word == last_word[channel]) return;      // évite le trafic SPI inutile
  last_word[channel] = word;
  uint8_t tx[2] = {uint8_t(word >> 8), uint8_t(word & 0xff)};
  spi_transaction_t t{};
  t.length = 16; t.tx_buffer = tx; t.rx_buffer = nullptr;
  gpio_set_level(hw::CVDAC_CS, 0);
  spi_device_polling_transmit(dac, &t);
  gpio_set_level(hw::CVDAC_CS, 1);
}
}  // namespace

namespace analog {

void init() {
  gpio_config_t out{};
  out.mode = GPIO_MODE_OUTPUT;
  out.pin_bit_mask = (1ULL << hw::CVDAC_CS);
  gpio_config(&out);
  gpio_set_level(hw::CVDAC_CS, 1);

  spi_device_interface_config_t dev{};
  dev.clock_speed_hz = 2000000;   // le MCP4822 accepte 20 MHz, on reste doux
  dev.mode = 0; dev.spics_io_num = -1; dev.queue_size = 1;
  ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev, &dac));

  set_cv(0.5f, 0.0f);
  ESP_LOGI(TAG, "Étage analogique prêt (SSI2164, CV par MCP4822)");
}

void set_cv(float cutoff, float resonance) {
  // F : 0 à 2,048 V pour environ 22 Hz à 22 kHz, soit dix octaves linéaires.
  // Le potentiomètre est déjà perçu en octaves, la conversion est donc directe.
  const float f = std::clamp(cutoff, 0.0f, 1.0f);
  // Q : au-delà de 1,75 V le filtre auto-oscille. On plafonne à 1,80 V pour
  // rendre l'auto-oscillation atteignable sans la rendre incontrôlable.
  const float q = std::clamp(resonance, 0.0f, 1.0f) * (1.80f / 2.048f);
  write_channel(0, uint16_t(f * 4095.0f));
  write_channel(1, uint16_t(q * 4095.0f));
}

void set_mode(Mode m) {
  g_mode.store(uint8_t(m));
  // aux0/aux1 : sélection de sortie du filtre sur le 4052
  // aux2      : aiguillage du chemin audio (0 = direct, 1 = via le filtre)
  const uint8_t sel = uint8_t(m) & 0x03;
  const uint8_t engaged_bit = (m == Mode::Bypass) ? 0u : 0x04u;
  shift_bus::update_aux(0x07, uint8_t(sel | engaged_bit));
}

void refresh_mode_from_switches() {
  if (!sw::closed(hw::kTrancheVcf, 3)) {          // interrupteur "Analog"
    if (mode() != Mode::Bypass) set_mode(Mode::Bypass);
    return;
  }
  const int three = sw::three_way(hw::kTrancheVcf, 0, 1);
  const Mode wanted = three == 0 ? Mode::Lp3 : (three == 1 ? Mode::Bp2 : Mode::Hp3);
  if (mode() != wanted) set_mode(wanted);
}

Mode mode() { return static_cast<Mode>(g_mode.load()); }
bool engaged() { return mode() != Mode::Bypass; }

}  // namespace analog
