#include <Arduino.h>
#include "analyzer_ui.h"
#include "sunton_display.h"
#include "telemetry_receiver.h"

void setup() {
  Serial.begin(115200);
  delay(300);

  sunton_display::init();
  telemetry_receiver::init();
  analyzer_ui::init();

  Serial.println("Sunton Synth Analyzer V4 prêt");
}

void loop() {
  telemetry_receiver::poll();
  analyzer_ui::update();
  delay(1);
}
