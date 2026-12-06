#include "analyzer_ui.h"
#include "sunton_display.h"
#include "telemetry_receiver.h"
#include <Arduino.h>
#include <arduinoFFT.h>
#include <algorithm>
#include <array>
#include <cmath>

namespace {
Arduino_RGB_Display* gfx = nullptr;

constexpr int kScopeX = 20;
constexpr int kScopeY = 60;
constexpr int kScopeW = 760;
constexpr int kScopeH = 190;

constexpr int kFftX = 20;
constexpr int kFftY = 285;
constexpr int kFftW = 500;
constexpr int kFftH = 170;

constexpr size_t kFftSize = 256;
std::array<double, kFftSize> real{};
std::array<double, kFftSize> imag{};

uint32_t last_draw = 0;
uint8_t requested_tap = 7;
uint8_t requested_decimation = 8;

const char* tap_name(uint8_t tap) {
  static constexpr const char* names[] = {
      "VCO1", "VCO2", "MIX", "DRIVE",
      "VCF", "VCA", "FX", "MASTER"};
  return tap < 8 ? names[tap] : "?";
}

void draw_frame() {
  gfx->fillScreen(BLACK);
  gfx->setTextColor(WHITE);
  gfx->setTextSize(2);
  gfx->setCursor(20, 16);
  gfx->print("SYNTH ANALYZER");

  gfx->drawRect(kScopeX, kScopeY, kScopeW, kScopeH, DARKGREY);
  gfx->drawFastHLine(kScopeX, kScopeY + kScopeH / 2, kScopeW, DARKGREY);

  gfx->drawRect(kFftX, kFftY, kFftW, kFftH, DARKGREY);
  gfx->setCursor(550, 285);
  gfx->print("STATUS");
}

void draw_scope(
    const telemetry_protocol::WaveformPayload& waveform) {
  gfx->fillRect(kScopeX + 1, kScopeY + 1,
                kScopeW - 2, kScopeH - 2, BLACK);
  gfx->drawFastHLine(
      kScopeX, kScopeY + kScopeH / 2, kScopeW, DARKGREY);

  const int count = std::min<int>(
      waveform.sample_count, telemetry_protocol::kWaveSamples);
  if (count < 2) return;

  int previous_x = kScopeX;
  int previous_y = kScopeY + kScopeH / 2;

  for (int x = 0; x < kScopeW; ++x) {
    const int index = (x * (count - 1)) / (kScopeW - 1);
    const float normalized = waveform.samples[index] / 32768.0f;
    const int y = kScopeY + kScopeH / 2 -
                  static_cast<int>(normalized * (kScopeH / 2 - 4));
    gfx->drawLine(previous_x, previous_y,
                  kScopeX + x, y, GREEN);
    previous_x = kScopeX + x;
    previous_y = y;
  }
}

void draw_fft(
    const telemetry_protocol::WaveformPayload& waveform,
    uint32_t sample_rate) {
  const int count = std::min<int>(
      waveform.sample_count, telemetry_protocol::kWaveSamples);
  if (count < static_cast<int>(kFftSize)) return;

  for (size_t i = 0; i < kFftSize; ++i) {
    real[i] = waveform.samples[i] / 32768.0;
    imag[i] = 0.0;
  }

  const double effective_rate =
      static_cast<double>(sample_rate) /
      std::max<uint8_t>(waveform.decimation, 1);
  ArduinoFFT<double> fft(
      real.data(), imag.data(), kFftSize, effective_rate);
  fft.windowing(FFTWindow::Hamming, FFTDirection::Forward);
  fft.compute(FFTDirection::Forward);
  fft.complexToMagnitude();

  gfx->fillRect(kFftX + 1, kFftY + 1,
                kFftW - 2, kFftH - 2, BLACK);

  constexpr int bars = 64;
  for (int bar = 1; bar < bars; ++bar) {
    const int bin = 1 + (bar * (kFftSize / 2 - 2)) / (bars - 1);
    const double db = 20.0 * std::log10(real[bin] + 1e-6);
    const double normalized = std::clamp((db + 72.0) / 72.0, 0.0, 1.0);
    const int height = static_cast<int>(normalized * (kFftH - 8));
    const int x = kFftX + bar * (kFftW - 4) / bars;
    gfx->fillRect(x, kFftY + kFftH - 4 - height,
                  std::max(2, kFftW / bars - 2),
                  height, CYAN);
  }
}

void draw_status() {
  const auto& status = telemetry_receiver::state.status;

  gfx->fillRect(540, 315, 240, 140, BLACK);
  gfx->setTextColor(WHITE);
  gfx->setTextSize(2);

  gfx->setCursor(550, 320);
  gfx->printf("Tap: %s", tap_name(status.tap));

  gfx->setCursor(550, 350);
  gfx->printf("BPM: %.1f", status.bpm_x10 / 10.0f);

  gfx->setCursor(550, 380);
  gfx->printf("Step: %u", status.step + 1);

  gfx->setCursor(550, 410);
  gfx->printf("Patchs: %u", status.active_patches);

  gfx->setCursor(550, 440);
  gfx->printf("RMS:%3u%% Pk:%3u%%",
              status.rms_q15 * 100 / 32767,
              status.peak_q15 * 100 / 32767);
}
}  // namespace

namespace analyzer_ui {

void init() {
  gfx = sunton_display::gfx;
  draw_frame();

  telemetry_receiver::send_command(
      telemetry_protocol::CommandId::SetTap,
      requested_tap);
  telemetry_receiver::send_command(
      telemetry_protocol::CommandId::SetDecimation,
      requested_decimation);
}

void update() {
  const uint32_t now = millis();
  if (now - last_draw < 30) return;

  if (telemetry_receiver::state.new_waveform) {
    telemetry_receiver::state.new_waveform = false;
    draw_scope(telemetry_receiver::state.waveform);
    draw_fft(telemetry_receiver::state.waveform,
             telemetry_receiver::state.status.sample_rate == 0
                 ? 48000
                 : telemetry_receiver::state.status.sample_rate);
    last_draw = now;
  }

  if (telemetry_receiver::state.new_status) {
    telemetry_receiver::state.new_status = false;
    draw_status();
  }
}

}  // namespace analyzer_ui
