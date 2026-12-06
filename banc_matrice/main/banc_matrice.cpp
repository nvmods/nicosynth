#include <array>
#include <cstdio>
#include <cstring>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_check.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace {
constexpr gpio_num_t PIN_MOSI = GPIO_NUM_2;
constexpr gpio_num_t PIN_MISO = GPIO_NUM_10;
constexpr gpio_num_t PIN_CLK = GPIO_NUM_4;
constexpr gpio_num_t PIN_LATCH = GPIO_NUM_1;
constexpr gpio_num_t PIN_PL_N = GPIO_NUM_9;
constexpr gpio_num_t PIN_OE_N = GPIO_NUM_8;

constexpr int SOURCES = 32;
constexpr int DESTINATIONS = 49;
constexpr int OUT_BYTES = 4;
constexpr int IN_BYTES = 7;
constexpr int TRANSFER_BYTES = 7;
constexpr int SETTLE_US = 250;

spi_device_handle_t spi_dev = nullptr;
std::array<uint8_t, OUT_BYTES> source_image{};

void set_source(int source) {
  source_image.fill(0);
  if (source >= 0 && source < SOURCES)
    source_image[size_t(source / 8)] = uint8_t(1u << (source % 8));
}

void exchange(std::array<uint8_t, IN_BYTES>& captured) {
  std::array<uint8_t, TRANSFER_BYTES> tx{};
  std::array<uint8_t, TRANSFER_BYTES> rx{};

  // Quatre octets de sortie placés en fin de transfert ; le registre le plus
  // éloigné est envoyé en premier.
  for (int i = 0; i < OUT_BYTES; ++i)
    tx[size_t(TRANSFER_BYTES - OUT_BYTES + i)] = source_image[size_t(OUT_BYTES - 1 - i)];

  gpio_set_level(PIN_PL_N, 0);
  esp_rom_delay_us(1);
  gpio_set_level(PIN_PL_N, 1);

  spi_transaction_t tr{};
  tr.length = TRANSFER_BYTES * 8;
  tr.tx_buffer = tx.data();
  tr.rx_buffer = rx.data();
  ESP_ERROR_CHECK(spi_device_polling_transmit(spi_dev, &tr));

  gpio_set_level(PIN_LATCH, 1);
  gpio_set_level(PIN_LATCH, 0);

  for (int i = 0; i < IN_BYTES; ++i)
    captured[size_t(i)] = rx[size_t(i)];
}

bool is_low(const std::array<uint8_t, IN_BYTES>& data, int destination) {
  return ((data[size_t(destination / 8)] >> (destination % 8)) & 1u) == 0;
}

void init_bus() {
  gpio_config_t out{};
  out.mode = GPIO_MODE_OUTPUT;
  out.pin_bit_mask = (1ULL << PIN_LATCH) | (1ULL << PIN_PL_N) | (1ULL << PIN_OE_N);
  ESP_ERROR_CHECK(gpio_config(&out));
  gpio_set_level(PIN_LATCH, 0);
  gpio_set_level(PIN_PL_N, 1);
  gpio_set_level(PIN_OE_N, 1);

  spi_bus_config_t bus{};
  bus.mosi_io_num = PIN_MOSI;
  bus.miso_io_num = PIN_MISO;
  bus.sclk_io_num = PIN_CLK;
  bus.quadwp_io_num = -1;
  bus.quadhd_io_num = -1;
  bus.max_transfer_sz = TRANSFER_BYTES;
  ESP_ERROR_CHECK(spi_bus_initialize(SPI3_HOST, &bus, SPI_DMA_CH_AUTO));

  spi_device_interface_config_t dev{};
  dev.clock_speed_hz = 4'000'000;
  dev.mode = 0;
  dev.spics_io_num = -1;
  dev.queue_size = 1;
  ESP_ERROR_CHECK(spi_bus_add_device(SPI3_HOST, &dev, &spi_dev));

  std::array<uint8_t, IN_BYTES> ignored{};
  set_source(-1);
  exchange(ignored);
  gpio_set_level(PIN_OE_N, 0);
}

void scan_once() {
  std::array<uint8_t, IN_BYTES> captured{};
  std::array<int8_t, DESTINATIONS> first_source{};
  std::array<bool, DESTINATIONS> conflict{};
  first_source.fill(-1);
  conflict.fill(false);

  set_source(0);
  exchange(captured);
  esp_rom_delay_us(SETTLE_US);

  for (int source = 0; source < SOURCES; ++source) {
    const int next = (source + 1 < SOURCES) ? source + 1 : -1;
    set_source(next);
    exchange(captured); // capture la source courante, verrouille la suivante

    bool printed_header = false;
    for (int destination = 0; destination < DESTINATIONS; ++destination) {
      if (!is_low(captured, destination)) continue;
      if (!printed_header) {
        std::printf("S%02d ->", source + 1);
        printed_header = true;
      }
      std::printf(" D%02d", destination + 1);
      if (first_source[size_t(destination)] < 0)
        first_source[size_t(destination)] = int8_t(source);
      else if (first_source[size_t(destination)] != source)
        conflict[size_t(destination)] = true;
    }
    if (printed_header) std::printf("\n");
    if (next >= 0) esp_rom_delay_us(SETTLE_US);
  }

  bool any_conflict = false;
  for (int d = 0; d < DESTINATIONS; ++d) {
    if (!conflict[size_t(d)]) continue;
    if (!any_conflict) std::printf("CONFLITS :");
    std::printf(" D%02d", d + 1);
    any_conflict = true;
  }
  if (any_conflict) std::printf("\n");
  std::printf("---\n");
}
} // namespace

extern "C" void app_main() {
  init_bus();
  std::printf("Banc matrice V4.3 : 32 sources x 49 destinations\n");
  while (true) {
    scan_once();
    vTaskDelay(pdMS_TO_TICKS(500));
  }
}
