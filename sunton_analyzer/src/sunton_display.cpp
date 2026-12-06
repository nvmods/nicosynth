#include "sunton_display.h"
#include <Arduino.h>

namespace {
constexpr int kBacklight = 2;

Arduino_ESP32RGBPanel* rgb_panel = new Arduino_ESP32RGBPanel(
    41, 40, 39, 42,
    14, 21, 47, 48, 45,
    9, 46, 3, 8, 16, 1,
    15, 7, 6, 5, 4,
    0, 180, 30, 16,
    0, 12, 13, 10,
    1,
    16000000);

Arduino_RGB_Display display(
    800, 480, rgb_panel, 0, true);
}  // namespace

namespace sunton_display {

Arduino_RGB_Display* gfx = &display;

void init() {
  pinMode(kBacklight, OUTPUT);
  digitalWrite(kBacklight, HIGH);

  if (!gfx->begin()) {
    Serial.println("ERREUR: initialisation écran Sunton");
    while (true) delay(1000);
  }
  gfx->fillScreen(BLACK);
  gfx->setTextWrap(false);
}

}  // namespace sunton_display
