#include "telemetry_receiver.h"
#include <Arduino.h>
#include <cstring>

namespace {
HardwareSerial link(1);
constexpr int kRx = 17;
constexpr int kTx = 18;
constexpr uint32_t kBaud = 921600;

enum class ParserState {
  Sync0,
  Sync1,
  Header,
  Payload,
  Crc
};

ParserState parser_state = ParserState::Sync0;
telemetry_protocol::PacketHeader header{};
uint8_t payload[sizeof(telemetry_protocol::WaveformPayload)]{};
uint16_t received_crc = 0;
size_t position = 0;
uint8_t tx_sequence = 0;

void reset_parser() {
  parser_state = ParserState::Sync0;
  position = 0;
}

void process_packet() {
  const size_t header_crc_size = sizeof(header) - 2;
  static uint8_t crc_data[
      header_crc_size + sizeof(telemetry_protocol::WaveformPayload)];
  std::memcpy(crc_data, &header.type, header_crc_size);
  std::memcpy(crc_data + header_crc_size, payload, header.payload_size);

  const uint16_t calculated = telemetry_protocol::crc16_ccitt(
      crc_data, header_crc_size + header.payload_size);
  if (calculated != received_crc) {
    ++telemetry_receiver::state.crc_errors;
    return;
  }

  ++telemetry_receiver::state.valid_packets;

  if (header.type ==
          static_cast<uint8_t>(telemetry_protocol::PacketType::Status) &&
      header.payload_size == sizeof(telemetry_protocol::StatusPayload)) {
    std::memcpy(&telemetry_receiver::state.status,
                payload,
                sizeof(telemetry_receiver::state.status));
    telemetry_receiver::state.new_status = true;
  } else if (
      header.type ==
          static_cast<uint8_t>(telemetry_protocol::PacketType::Waveform) &&
      header.payload_size == sizeof(telemetry_protocol::WaveformPayload)) {
    std::memcpy(&telemetry_receiver::state.waveform,
                payload,
                sizeof(telemetry_receiver::state.waveform));
    telemetry_receiver::state.new_waveform = true;
  }
}
}  // namespace

namespace telemetry_receiver {

State state{};

void init() {
  link.begin(kBaud, SERIAL_8N1, kRx, kTx);
}

void poll() {
  while (link.available() > 0) {
    const uint8_t byte = link.read();

    switch (parser_state) {
      case ParserState::Sync0:
        if (byte == telemetry_protocol::kSync0) {
          header.sync0 = byte;
          parser_state = ParserState::Sync1;
        }
        break;

      case ParserState::Sync1:
        if (byte == telemetry_protocol::kSync1) {
          header.sync1 = byte;
          position = 2;
          parser_state = ParserState::Header;
        } else {
          reset_parser();
        }
        break;

      case ParserState::Header:
        reinterpret_cast<uint8_t*>(&header)[position++] = byte;
        if (position == sizeof(header)) {
          if (header.payload_size > sizeof(payload)) {
            reset_parser();
          } else {
            position = 0;
            parser_state = header.payload_size == 0
                               ? ParserState::Crc
                               : ParserState::Payload;
          }
        }
        break;

      case ParserState::Payload:
        payload[position++] = byte;
        if (position == header.payload_size) {
          position = 0;
          parser_state = ParserState::Crc;
        }
        break;

      case ParserState::Crc:
        reinterpret_cast<uint8_t*>(&received_crc)[position++] = byte;
        if (position == sizeof(received_crc)) {
          process_packet();
          reset_parser();
        }
        break;
    }
  }
}

void send_command(telemetry_protocol::CommandId command,
                  uint8_t value_u8,
                  uint16_t value_u16) {
  telemetry_protocol::CommandPayload payload{
      static_cast<uint8_t>(command), value_u8, value_u16};

  telemetry_protocol::PacketHeader header_out{
      telemetry_protocol::kSync0,
      telemetry_protocol::kSync1,
      static_cast<uint8_t>(telemetry_protocol::PacketType::Command),
      tx_sequence++,
      sizeof(payload)};

  uint8_t crc_data[sizeof(header_out) - 2 + sizeof(payload)];
  std::memcpy(crc_data, &header_out.type, sizeof(header_out) - 2);
  std::memcpy(crc_data + sizeof(header_out) - 2,
              &payload,
              sizeof(payload));
  const uint16_t crc = telemetry_protocol::crc16_ccitt(
      crc_data, sizeof(crc_data));

  link.write(reinterpret_cast<uint8_t*>(&header_out), sizeof(header_out));
  link.write(reinterpret_cast<uint8_t*>(&payload), sizeof(payload));
  link.write(reinterpret_cast<const uint8_t*>(&crc), sizeof(crc));
}

}  // namespace telemetry_receiver
