#pragma once
#include <cstdint>

namespace usb_midi_host {

using MidiCallback = void (*)(uint8_t status, uint8_t data1, uint8_t data2);

void init(MidiCallback callback);
void start();
bool connected();
bool overcurrent();
uint16_t vendor_id();
uint16_t product_id();

// Enfile un message MIDI canal court. Retourne false si la file LED est pleine
// ou si aucun périphérique USB-MIDI Novation n'est prêt.
bool send(uint8_t status, uint8_t data1, uint8_t data2);

}  // namespace usb_midi_host
