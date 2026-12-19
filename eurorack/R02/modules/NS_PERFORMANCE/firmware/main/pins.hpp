#pragma once
// ESP32-S3-WROOM-1; do not use strap GPIO0/3/45/46 or flash/PSRAM GPIO26..37.
// USB native GPIO19 D- / GPIO20 D+; UART0 GPIO43/44 reserved for flashing.
namespace pins {
constexpr int SDA=4,SCL=5,MIDI_TX=6,CLOCK=7,RESET=8,USB_EN=9,USB_OC=10;
constexpr int ENC_A=11,ENC_B=12,ENC_SW=13,MODE=14,HOLD=15,PLAY=16,STOP=17;
// Protoboard only: J1.11, J3.18, J3.4, J3.5 on official 44-pin DevKitC-1.
constexpr int PWM_CV[4]={18,21,1,2};
constexpr int DAC_ADDR=0x60,OLED_ADDR=0x3c;
}
