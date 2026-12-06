// =====================================================================
//  Banc de validation de l'identification résistive — étape 1
//
//  C'est LE test du projet : la marge n'est que de x5,8 sur 28 identifiants.
//  Tout le reste (12 cartes tranche, 13 faces avant) dépend de son résultat.
//
//  Câblage minimal sur breadboard, avec un DevKit ESP32-S3 :
//
//    MCP3208            ESP32-S3         Remarque
//    VDD, VREF   <----  +3V3            LE MÊME rail que le haut de l'échelle
//    AGND, DGND  <----  GND
//    CLK         <----  GPIO 12
//    DIN         <----  GPIO 11
//    DOUT        ---->  GPIO 13
//    /CS         <----  GPIO 4
//    CH0         <----  sortie COM du CD74HC4067
//
//    CD74HC4067         ESP32-S3
//    VCC         <----  +3V3          (le même rail, encore)
//    GND, /E     <----  GND
//    S0..S3      <----  GPIO 14,15,16,17
//    I0..I3      <----  jacks d'entrée sous test
//
//    Pull-down commuté : 10 kOhm 0,1% entre COM et le drain d'un 2N7002,
//    source à GND, grille sur GPIO 5.
//
//    Chaque jack de sortie porte sa résistance R_ID vers +3V3.
//
//  Sortie : un tableau par balayage sur la console série à 115200 bauds.
// =====================================================================
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_rom_sys.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace {
constexpr gpio_num_t MOSI = GPIO_NUM_11, SCLK = GPIO_NUM_12, MISO = GPIO_NUM_13;
constexpr gpio_num_t CS = GPIO_NUM_4, PD_EN = GPIO_NUM_5;
constexpr gpio_num_t MUX_S[4] = {GPIO_NUM_14, GPIO_NUM_15, GPIO_NUM_16, GPIO_NUM_17};

// Échelle V4.2 : 28 identifiants, pull-down 10 kOhm, série E96 1%.
constexpr float kR[28] = {
  162.f, 102.f, 73.2f, 56.2f, 44.2f, 36.5f, 30.9f, 26.1f, 22.1f, 19.6f,
  16.9f, 14.7f, 13.f, 11.5f, 10.f, 8.87f, 7.87f, 6.81f, 6.04f, 5.23f,
  4.53f, 3.92f, 3.32f, 2.8f, 2.32f, 1.87f, 1.43f, 1.05f};
constexpr float kPulldown = 10.0f;
constexpr float kWindow = 0.0099f;      // fenêtre d'acceptation retenue
constexpr float kNone = 0.0291f;        // sous ce rapport : aucun câble

float nominal(int id) { return kPulldown / (kPulldown + kR[id - 1]); }

spi_device_handle_t adc = nullptr;

void mux(int c) {
  for (int b = 0; b < 4; ++b) gpio_set_level(MUX_S[b], (c >> b) & 1);
}

uint16_t read_raw() {
  const uint8_t cmd = 0x06;               // single-ended, canal 0
  uint8_t tx[3] = {cmd, 0, 0}, rx[3] = {};
  spi_transaction_t t{};
  t.length = 24; t.tx_buffer = tx; t.rx_buffer = rx;
  gpio_set_level(CS, 0);
  spi_device_polling_transmit(adc, &t);
  gpio_set_level(CS, 1);
  return uint16_t(((rx[1] & 0x0f) << 8) | rx[2]);
}

// Mesure un canal : moyenne, minimum et maximum sur N conversions.
// Le min/max est le vrai juge : c'est lui qui dit si le bruit capté par un
// câble d'un mètre mange la marge.
struct Reading { float mean, min, max; };

Reading measure(int channel, int n = 256) {
  gpio_set_level(PD_EN, 1);
  mux(channel);
  esp_rom_delay_us(1500);                 // décharge du 10 nF via R_ID // 10k
  double sum = 0;
  float lo = 1.0f, hi = 0.0f;
  for (int i = 0; i < n; ++i) {
    const float r = read_raw() / 4095.0f;
    sum += r; lo = std::min(lo, r); hi = std::max(hi, r);
    esp_rom_delay_us(40);
  }
  gpio_set_level(PD_EN, 0);
  return Reading{float(sum / n), lo, hi};
}

int decode(float ratio, float* error_out) {
  if (ratio < kNone) { *error_out = ratio; return 0; }
  int best = 1; float best_err = 9.0f;
  for (int id = 1; id <= 28; ++id) {
    const float e = std::fabs(ratio - nominal(id));
    if (e < best_err) { best = id; best_err = e; }
  }
  *error_out = best_err;
  return best_err > kWindow ? -1 : best;
}

void print_table() {
  printf("\n  Ch |  moyen  |   min   |   max   | ondul. | ID | ecart   | marge | verdict\n");
  printf("  ---+---------+---------+---------+--------+----+---------+-------+---------\n");
  int fails = 0, cables = 0;
  for (int ch = 0; ch < 16; ++ch) {
    const Reading r = measure(ch);
    float err = 0;
    const int id = decode(r.mean, &err);
    const float ripple = r.max - r.min;
    const char* verdict;
    if (id == 0) verdict = "vide";
    else if (id < 0) { verdict = "HORS FENETRE"; ++fails; }
    else {
      ++cables;
      // L'ondulation doit rester loin de la fenêtre, sinon un pic isolé
      // peut faire basculer une lecture sur l'identifiant voisin.
      if (ripple > kWindow * 0.5f) { verdict = "BRUIT ELEVE"; ++fails; }
      else if (err > kWindow * 0.5f) { verdict = "MARGE FAIBLE"; ++fails; }
      else verdict = "ok";
    }
    printf("  %2d | %.5f | %.5f | %.5f | %.4f | %2d | %.5f | x%4.1f | %s\n",
           ch, r.mean, r.min, r.max, ripple, id > 0 ? id : 0, err,
           id > 0 ? kWindow / std::max(err, 1e-5f) : 0.0f, verdict);
  }
  printf("  ---+---------+---------+---------+--------+----+---------+-------+---------\n");
  printf("  %d cable(s) detecte(s), %d anomalie(s)\n", cables, fails);
  if (fails == 0 && cables > 0)
    printf("  >>> BALAYAGE CONFORME\n");
  else if (fails)
    printf("  >>> ECHEC : ne pas commander les cartes tranche\n");
}

// Balaye toute l'échelle en affichant ce qu'on DEVRAIT lire : sert de
// feuille de route pour brancher les résistances une à une.
void print_expected() {
  printf("\n  Table de reference (pull-down %.0f kOhm)\n", kPulldown);
  printf("  ID | R_ID (k) | rapport  | sous 3,3 V | ecart au precedent\n");
  for (int id = 1; id <= 28; ++id) {
    const float r = nominal(id);
    printf("  %2d | %8.2f | %.6f |   %.3f V  | %s%.5f\n", id, kR[id - 1], r, r * 3.3f,
           id == 1 ? "     -   " : "  ", id == 1 ? 0.0f : r - nominal(id - 1));
  }
  printf("  Fenetre d'acceptation : %.5f  |  seuil 'aucun cable' : %.5f\n",
         kWindow, kNone);
}

// Test de multiple : la même source alimente plusieurs entrées. Si le
// pull-down commuté fonctionne, la lecture doit être IDENTIQUE quel que
// soit le nombre de destinations branchées.
void print_multiple_check() {
  printf("\n  --- Test des cables multiples ---\n");
  printf("  Branche UNE sortie vers 1, puis 2, puis 3 entrees.\n");
  printf("  Les rapports lus doivent rester identiques a %.5f pres.\n\n", kWindow * 0.25f);
  float first = -1.0f;
  for (int ch = 0; ch < 16; ++ch) {
    const Reading r = measure(ch);
    if (r.mean < kNone) continue;
    float err; const int id = decode(r.mean, &err);
    if (first < 0.0f) first = r.mean;
    printf("  canal %2d : rapport %.5f  ID %2d  ecart au 1er : %+.5f %s\n",
           ch, r.mean, id, r.mean - first,
           std::fabs(r.mean - first) <= kWindow * 0.25f ? "" : "  <-- DERIVE");
  }
}

void task(void*) {
  print_expected();
  int pass = 0;
  while (true) {
    printf("\n===== Balayage %d  (t = %lld s) =====\n", ++pass,
           (long long)(esp_timer_get_time() / 1000000));
    print_table();
    if (pass % 5 == 0) print_multiple_check();
    vTaskDelay(pdMS_TO_TICKS(3000));
  }
}
}  // namespace

extern "C" void app_main() {
  gpio_config_t out{};
  out.mode = GPIO_MODE_OUTPUT;
  out.pin_bit_mask = (1ULL << CS) | (1ULL << PD_EN);
  for (auto p : MUX_S) out.pin_bit_mask |= (1ULL << p);
  gpio_config(&out);
  gpio_set_level(CS, 1);
  gpio_set_level(PD_EN, 0);

  spi_bus_config_t bus{};
  bus.mosi_io_num = MOSI; bus.miso_io_num = MISO; bus.sclk_io_num = SCLK;
  bus.quadwp_io_num = -1; bus.quadhd_io_num = -1; bus.max_transfer_sz = 8;
  ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO));

  spi_device_interface_config_t dev{};
  dev.clock_speed_hz = 1000000;   // 1 MHz : limite du MCP3208 sous 3,3 V
  dev.mode = 0; dev.spics_io_num = -1; dev.queue_size = 1;
  ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev, &adc));

  printf("\n\n  Banc d'identification resistive - synthe modulaire V4.2\n");
  printf("  VREF du MCP3208 et haut de l'echelle DOIVENT etre le meme rail.\n");
  xTaskCreate(task, "banc", 4096, nullptr, 5, nullptr);
}
