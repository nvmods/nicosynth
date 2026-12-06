#include "telemetry.h"
#include "config.h"
#include <cstddef>
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstring>
#include "driver/uart.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"

namespace {
constexpr char TAG[] = "telemetry";
constexpr uart_port_t kUart = UART_NUM_1;
constexpr int kBaud = 921600;

std::array<int16_t, telemetry_protocol::kWaveSamples> capture{};
std::array<int16_t, telemetry_protocol::kWaveSamples> tx_buffer{};
portMUX_TYPE capture_mux = portMUX_INITIALIZER_UNLOCKED;

std::atomic<uint16_t> capture_index{0};
std::atomic<uint8_t> decimation{8};
std::atomic<uint8_t> decimation_counter{0};
std::atomic<uint8_t> selected_tap{
    static_cast<uint8_t>(telemetry_protocol::TapId::Master)};
std::atomic<uint8_t> frame_ready{0};
std::atomic<uint8_t> sequence{0};
std::atomic<uint16_t> bpm_x10{1200};
std::atomic<uint8_t> current_step{0};
std::atomic<uint16_t> patch_count{0};
std::atomic<uint16_t> underruns{0};

float select_tap(const telemetry::AudioTaps& taps, uint8_t tap) {
  switch (static_cast<telemetry_protocol::TapId>(tap)) {
    case telemetry_protocol::TapId::Vco1: return taps.vco1;
    case telemetry_protocol::TapId::Vco2: return taps.vco2;
    case telemetry_protocol::TapId::SourceMix: return taps.source_mix;
    case telemetry_protocol::TapId::Drive: return taps.drive;
    case telemetry_protocol::TapId::Vcf: return taps.vcf;
    case telemetry_protocol::TapId::Vca: return taps.vca;
    case telemetry_protocol::TapId::Fx: return taps.fx;
    case telemetry_protocol::TapId::Master: return taps.master;
  }
  return taps.master;
}

bool send_packet(telemetry_protocol::PacketType type,
                 const void* payload,
                 uint16_t payload_size) {
  telemetry_protocol::PacketHeader header{
      telemetry_protocol::kSync0,
      telemetry_protocol::kSync1,
      static_cast<uint8_t>(type),
      sequence.fetch_add(1),
      payload_size,
  };

  uint16_t crc = 0xFFFF;
  crc = telemetry_protocol::crc16_ccitt(
      reinterpret_cast<const uint8_t*>(&header.type),
      sizeof(header) - 2);

  // CRC is computed over type..payload_size followed by payload.
  std::array<uint8_t, 1100> crc_data{};
  const size_t header_crc_size = sizeof(header) - 2;
  if (header_crc_size + payload_size > crc_data.size()) return false;
  std::memcpy(crc_data.data(), &header.type, header_crc_size);
  if (payload_size > 0 && payload != nullptr) {
    std::memcpy(crc_data.data() + header_crc_size, payload, payload_size);
  }
  crc = telemetry_protocol::crc16_ccitt(
      crc_data.data(), header_crc_size + payload_size);

  uart_write_bytes(kUart, reinterpret_cast<const char*>(&header), sizeof(header));
  if (payload_size > 0) uart_write_bytes(
      kUart, reinterpret_cast<const char*>(payload), payload_size);
  uart_write_bytes(kUart, reinterpret_cast<const char*>(&crc), sizeof(crc));
  return true;
}

void handle_commands() {
  static enum class State { Sync0, Sync1, Header, Payload, Crc } state =
      State::Sync0;
  static telemetry_protocol::PacketHeader header{};
  static telemetry_protocol::CommandPayload command{};
  static size_t position = 0;
  static uint16_t rx_crc = 0;
  uint8_t byte = 0;

  while (uart_read_bytes(kUart, &byte, 1, 0) == 1) {
    switch (state) {
      case State::Sync0:
        if (byte == telemetry_protocol::kSync0) state = State::Sync1;
        break;
      case State::Sync1:
        if (byte == telemetry_protocol::kSync1) {
          header.sync0 = telemetry_protocol::kSync0;
          header.sync1 = telemetry_protocol::kSync1;
          position = 2;
          state = State::Header;
        } else {
          state = State::Sync0;
        }
        break;
      case State::Header:
        reinterpret_cast<uint8_t*>(&header)[position++] = byte;
        if (position == sizeof(header)) {
          position = 0;
          if (header.type ==
                  static_cast<uint8_t>(telemetry_protocol::PacketType::Command) &&
              header.payload_size == sizeof(command)) {
            state = State::Payload;
          } else {
            state = State::Sync0;
          }
        }
        break;
      case State::Payload:
        reinterpret_cast<uint8_t*>(&command)[position++] = byte;
        if (position == sizeof(command)) {
          position = 0;
          state = State::Crc;
        }
        break;
      case State::Crc:
        reinterpret_cast<uint8_t*>(&rx_crc)[position++] = byte;
        if (position == sizeof(rx_crc)) {
          position = 0;
          state = State::Sync0;

          const auto cmd =
              static_cast<telemetry_protocol::CommandId>(command.command);
          if (cmd == telemetry_protocol::CommandId::SetTap) {
            selected_tap.store(
                std::min<uint8_t>(command.value_u8, 7));
            capture_index.store(0);
          } else if (cmd ==
                     telemetry_protocol::CommandId::SetDecimation) {
            const uint8_t value =
                std::clamp<uint8_t>(command.value_u8, 1, 64);
            decimation.store(value);
            capture_index.store(0);
          }
        }
        break;
    }
  }
}

void task(void*) {
  TickType_t last_status = 0;

  while (true) {
    handle_commands();

    if (frame_ready.exchange(0) != 0) {
      portENTER_CRITICAL(&capture_mux);
      tx_buffer = capture;
      portEXIT_CRITICAL(&capture_mux);

      telemetry_protocol::WaveformPayload payload{};
      payload.tap = selected_tap.load();
      payload.decimation = decimation.load();
      payload.sample_count = telemetry_protocol::kWaveSamples;
      std::copy(tx_buffer.begin(), tx_buffer.end(), payload.samples);
      send_packet(telemetry_protocol::PacketType::Waveform,
                  &payload,
                  sizeof(payload));
    }

    const TickType_t now = xTaskGetTickCount();
    if (now - last_status >= pdMS_TO_TICKS(250)) {
      last_status = now;

      float sum_sq = 0.0f;
      float peak = 0.0f;
      portENTER_CRITICAL(&capture_mux);
      for (const int16_t value : capture) {
        const float normalized = value / 32768.0f;
        sum_sq += normalized * normalized;
        peak = std::max(peak, std::fabs(normalized));
      }
      portEXIT_CRITICAL(&capture_mux);

      telemetry_protocol::StatusPayload status{};
      status.bpm_x10 = bpm_x10.load();
      status.step = current_step.load();
      status.tap = selected_tap.load();
      status.rms_q15 = static_cast<uint16_t>(
          std::clamp(std::sqrt(sum_sq / capture.size()), 0.0f, 1.0f) *
          32767.0f);
      status.peak_q15 = static_cast<uint16_t>(
          std::clamp(peak, 0.0f, 1.0f) * 32767.0f);
      status.active_patches = patch_count.load();
      status.underruns = underruns.load();
      status.sample_rate = hw::kSampleRate;
      send_packet(telemetry_protocol::PacketType::Status,
                  &status,
                  sizeof(status));
    }

    vTaskDelay(pdMS_TO_TICKS(2));
  }
}
}  // namespace

namespace telemetry {

void init() {
  uart_config_t config{
      .baud_rate = kBaud,
      .data_bits = UART_DATA_8_BITS,
      .parity = UART_PARITY_DISABLE,
      .stop_bits = UART_STOP_BITS_1,
      .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
      .rx_flow_ctrl_thresh = 0,
      .source_clk = UART_SCLK_DEFAULT,
  };
  ESP_ERROR_CHECK(uart_driver_install(kUart, 4096, 4096, 0, nullptr, 0));
  ESP_ERROR_CHECK(uart_param_config(kUart, &config));
  ESP_ERROR_CHECK(uart_set_pin(
      kUart,
      hw::ANALYZER_UART_TX,
      hw::ANALYZER_UART_RX,
      UART_PIN_NO_CHANGE,
      UART_PIN_NO_CHANGE));
  ESP_LOGI(TAG, "UART analyseur prêt à %d bauds", kBaud);
}

void start() {
  xTaskCreatePinnedToCore(task, "telemetry", 4096, nullptr, 7, nullptr, 1);
}

void push_audio_taps(const AudioTaps& taps) {
  uint8_t counter = decimation_counter.load(std::memory_order_relaxed) + 1;
  if (counter < decimation.load(std::memory_order_relaxed)) {
    decimation_counter.store(counter, std::memory_order_relaxed);
    return;
  }
  decimation_counter.store(0, std::memory_order_relaxed);

  uint16_t index = capture_index.load(std::memory_order_relaxed);
  if (index >= capture.size()) return;

  const float sample = std::clamp(
      select_tap(taps, selected_tap.load(std::memory_order_relaxed)),
      -1.0f,
      1.0f);

  portENTER_CRITICAL(&capture_mux);
  capture[index] = static_cast<int16_t>(sample * 32767.0f);
  portEXIT_CRITICAL(&capture_mux);

  ++index;
  if (index >= capture.size()) {
    capture_index.store(0, std::memory_order_relaxed);
    frame_ready.store(1, std::memory_order_release);
  } else {
    capture_index.store(index, std::memory_order_relaxed);
  }
}

void set_sequencer_state(float bpm, uint8_t step) {
  bpm_x10.store(static_cast<uint16_t>(
      std::clamp(bpm, 0.0f, 999.9f) * 10.0f));
  current_step.store(step);
}

void set_active_patch_count(uint16_t count) {
  patch_count.store(count);
}

}  // namespace telemetry
