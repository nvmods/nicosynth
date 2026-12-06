#include "cvio.h"
#include "cvio_math.h"
#include "config.h"
#include "shift_bus.h"
#include <algorithm>
#include <cstdint>
#include "driver/spi_master.h"
#include "esp_log.h"

namespace {
const char* TAG = "cvio";
spi_device_handle_t dac[2] = {nullptr, nullptr};
uint16_t last_word[4] = {0xffff, 0xffff, 0xffff, 0xffff};

// MCP4822, gain x1 : 0..2,000 V utiles (codes 0..4000). L'étage de sortie translate
// ensuite Vout=5*VDAC-5 V, d'où l'offset de mi-course pour le zéro volt.
void write_channel(int chip, int channel, uint16_t value) {
  const int slot = chip * 2 + channel;
  const uint16_t word = uint16_t((channel ? 0x8000 : 0x0000) | 0x3000 |
                                 (value & 0x0fff));
  if (word == last_word[slot]) return;
  // cache uniquement après transmission réussie.

  // Le /CS vient du registre auxiliaire : il faut l'abaisser, transmettre,
  // puis le relever. Chaque changement coûte une trame complète de la chaîne,
  // donc la cadence utile est celle de la tâche des commandes, pas du bloc
  // audio. Suffisant pour une interface CV, pas pour une enveloppe rapide.
  const uint8_t cs_bit = chip == 0 ? hw::AUX_CVIO_CS0 : hw::AUX_CVIO_CS1;
  uint8_t tx[2] = {uint8_t(word >> 8), uint8_t(word & 0xff)};
  spi_transaction_t t{};
  t.length = 16; t.flags=SPI_TRANS_USE_TXDATA; t.tx_data[0]=tx[0]; t.tx_data[1]=tx[1];

  shift_bus::update_aux(cs_bit, 0);
  const esp_err_t err=spi_device_polling_transmit(dac[chip], &t);
  shift_bus::update_aux(cs_bit, cs_bit);
  ESP_ERROR_CHECK(err);
  last_word[slot]=word;
}
}  // namespace

namespace cvio {

void init() {
  spi_device_interface_config_t cfg{};
  cfg.clock_speed_hz = 2000000;
  cfg.mode = 0; cfg.spics_io_num = -1; cfg.queue_size = 1;
  for (int i = 0; i < 2; ++i)
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &cfg, &dac[i]));
  shift_bus::update_aux(uint8_t(hw::AUX_CVIO_CS0 | hw::AUX_CVIO_CS1),
                        uint8_t(hw::AUX_CVIO_CS0 | hw::AUX_CVIO_CS1));
  const float zero[4] = {0.0f, 0.0f, 0.0f, 0.0f};
  set_outputs(zero);
  ESP_LOGI(TAG, "Tranche CV I/O prête : 4 sorties +/-5 V, 4 entrées");
}

void set_outputs(const float values[4]) {
  for (int i = 0; i < 4; ++i) {
    // values[] est bipolaire -1..+1 ; 0 tombe à mi-échelle.
    write_channel(i / 2, i % 2, uint16_t(cvio_math::dac_code(values[i])));
  }
}

}  // namespace cvio
