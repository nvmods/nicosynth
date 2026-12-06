#include "shift_bus.h"
#include "patch_layout_rc4.h"
#include "bench_profile.h"
#include <cstddef>
#include <algorithm>
#include <array>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"

namespace {
const char* TAG = "shiftbus";
spi_device_handle_t dev = nullptr;
SemaphoreHandle_t mutex = nullptr;

uint16_t cs_mask = 0xffff;  // actif bas
uint8_t aux_bits = hw::AUX_CVIO_CS0 | hw::AUX_CVIO_CS1;
std::array<uint8_t, hw::kNumTranches> leds{};
std::array<uint8_t, hw::kPatchSourceBytes> patch_drive{};
shift_bus::InputSnapshot last_inputs{};

void set_patch_source_image(int source) {
  patch_drive.fill(0x00); // gates MOSFET bas : toutes sorties en haute impédance
  if (source >= 0 && source < hw::kPatchSources)
    { const auto bit = patch_layout::source_bits[size_t(source)];
      patch_drive[size_t(bit / 8)] = uint8_t(1u << (bit % 8)); }
}

// Ordre physique de la chaîne 595 depuis l'ESP32 :
// CS_L -> CS_H -> AUX -> LED_A -> LED_B -> PATCH_A -> PATCH_B.
// Le maillon le plus éloigné est transmis en premier.
void build_tx(bench::Frame& tx) {
  tx = bench::encode(cs_mask,aux_bits,leds,patch_drive);
}

void exchange_locked() {
  // alignas(4) : le DMA du SPI exige des tampons alignes sur 32 bits. Sur la
  // pile, un std::array<uint8_t> est aligne sur 1 octet et l'appel echoue avec
  // ESP_ERR_INVALID_ARG, donc abort() au premier echange.
  alignas(4) static bench::Frame tx{}, rx{};
  build_tx(tx);

  // Capture parallèle des 165 avant de faire avancer les deux chaînes.
  gpio_set_level(hw::SHIFT_PL_N, 0);
  esp_rom_delay_us(1);
  gpio_set_level(hw::SHIFT_PL_N, 1);

  spi_transaction_t tr{};
  tr.length = bench::tx_bytes * 8;
  tr.tx_buffer = tx.data();
  tr.rx_buffer = rx.data();
  ESP_ERROR_CHECK(spi_device_polling_transmit(dev, &tr));

  // Les 595 ne changent qu'ici : les entrées reçues correspondent donc à
  // l'ancienne image de sortie.
  gpio_set_level(hw::SHIFT_LATCH, 1);
  gpio_set_level(hw::SHIFT_LATCH, 0);

  last_inputs = bench::decode(rx);
}

struct Guard {
  Guard() { xSemaphoreTake(mutex, portMAX_DELAY); }
  ~Guard() { xSemaphoreGive(mutex); }
};
} // namespace

namespace shift_bus {

void init() {
  mutex = xSemaphoreCreateMutex();
  configASSERT(mutex != nullptr);

  gpio_config_t out{};
  out.mode = GPIO_MODE_OUTPUT;
  out.pin_bit_mask = (1ULL << hw::SHIFT_LATCH) | (1ULL << hw::SHIFT_PL_N) |
                     (1ULL << hw::PATCH_OE_N);
  ESP_ERROR_CHECK(gpio_config(&out));
  gpio_set_level(hw::SHIFT_LATCH, 0);
  gpio_set_level(hw::SHIFT_PL_N, 1);
  gpio_set_level(hw::PATCH_OE_N, 1); // inhibe /CS, AUX et matrice pendant le chargement initial

  spi_bus_config_t bus{};
  bus.mosi_io_num = hw::SHIFT_MOSI;
  bus.miso_io_num = hw::SHIFT_MISO;
  bus.sclk_io_num = hw::SHIFT_CLK;
  bus.quadwp_io_num = -1;
  bus.quadhd_io_num = -1;
  bus.max_transfer_sz = bench::tx_bytes;
  ESP_ERROR_CHECK(spi_bus_initialize(SPI3_HOST, &bus, SPI_DMA_CH_AUTO));

  spi_device_interface_config_t cfg{};
  cfg.clock_speed_hz = 1000000; // banc: 1 MHz pour mesures
  cfg.mode = 0;
  cfg.spics_io_num = -1;
  cfg.queue_size = 1;
  ESP_ERROR_CHECK(spi_bus_add_device(SPI3_HOST, &cfg, &dev));

  cs_mask = 0xffff;
  aux_bits = hw::AUX_CVIO_CS0 | hw::AUX_CVIO_CS1;
  leds.fill(0);
  patch_drive.fill(0);
  last_inputs.fill(0xff);
  {
    Guard g;
    exchange_locked();
    gpio_set_level(hw::PATCH_OE_N, 0); // active CS/AUX/matrice après chargement d’une image sûre
  }
  ESP_LOGI(TAG, "BANC: %d octets OUT, %d octets IN, 1 MHz",
           7, bench::input_bytes);
}

void select_adc(int tranche) {
  Guard g;
  cs_mask = bench::cs_mask_for(tranche);
  exchange_locked();
}

void set_aux(uint8_t bits) {
  Guard g;
  aux_bits = bits;
  exchange_locked();
}

void update_aux(uint8_t mask, uint8_t value) {
  Guard g;
  aux_bits = uint8_t((aux_bits & ~mask) | (value & mask));
  exchange_locked();
}

void set_leds(int tranche, uint8_t value) {
  // N'emet rien : l'image est reprise au prochain echange, quel qu'il soit.
  // Le balayage de patch en declenche un toutes les quelques centaines de
  // microsecondes, donc l'affichage suit. Appeler flush() pour forcer.
  if (tranche < 0 || tranche >= hw::kNumTranches) return;
  Guard g;
  leds[size_t(tranche)] = value;
}

void flush() {
  Guard g;
  exchange_locked();
}

void patch_step(int next_source, InputSnapshot& captured) {
  Guard g;
  set_patch_source_image(next_source);
  exchange_locked();
  captured = last_inputs;
}

void copy_inputs(InputSnapshot& out) {
  Guard g;
  out = last_inputs;
}

} // namespace shift_bus
