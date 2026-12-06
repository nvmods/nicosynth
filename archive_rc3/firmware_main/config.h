#pragma once
#include "driver/gpio.h"

// =====================================================================
//  Synthé modulaire à patch physique - V4.4.2 LOOPER TFT + CV I/O
//  ESP32-S3-WROOM-1-N16R8 (PSRAM OCTAL).
//
//  Le patch résistif de la V4.2 est remplacé par une matrice logique :
//    - 36 sources balayées par 5 x 74HC595 ;
//    - chaque sortie 595 commande un 2N7002 en drain ouvert ;
//    - 57 destinations lues par 8 x 74HCS165, actives à l'état bas ;
//    - les deux chaînes partagent une horloge SPI full-duplex.
//
//  Les 74HC595/165 de l'UI, des tranches et du patch forment désormais
//  un bus d'E/S unique. GPIO8 devient l'inhibition matérielle /OE commune des registres critiques
//  (/CS ADC, AUX et sélection de source patch).
// =====================================================================

namespace hw {
constexpr int kSampleRate    = 48000;
constexpr int kBlockFrames   = 64;
constexpr int kNumTranches   = 16;
constexpr int kMuxChannels   = 16;

// Les 16 canaux des CD74HC4067 sont disponibles pour les commandes.
constexpr int kControlsPerTranche = 16;

// Matrice de patch physique.
constexpr int kPatchSources       = 36;
constexpr int kPatchDestinations  = 57;
constexpr int kPatchSourceBytes   = (kPatchSources + 7) / 8;       // 5
constexpr int kPatchDestBytes     = (kPatchDestinations + 7) / 8;  // 8
constexpr int kUiInputBytes       = 1;
constexpr int kTrancheInputBytes  = kNumTranches;
constexpr int kInputChainBytes    = kUiInputBytes + kTrancheInputBytes + kPatchDestBytes; // 25
constexpr int kPatchInputOffset   = kUiInputBytes + kTrancheInputBytes;

// Sorties 595 : 2 octets /CS ADC + 1 AUX + 16 LED + 5 scan patch.
constexpr int kAdcCsBytes         = 2;
constexpr int kAuxOutputBytes     = 1;
constexpr int kLedOutputBytes     = kNumTranches;
constexpr int kOutputChainBytes   = kAdcCsBytes + kAuxOutputBytes +
                                    kLedOutputBytes + kPatchSourceBytes; // 24
constexpr int kShiftTransferBytes =
    (kInputChainBytes > kOutputChainBytes) ? kInputChainBytes : kOutputChainBytes;

// Index des tranches dans la chaîne, généré depuis machine.py.
constexpr int kTrancheVco1 = 0;
constexpr int kTrancheVco2 = 1;
constexpr int kTrancheVcf = 2;
constexpr int kTrancheEnv = 3;
constexpr int kTrancheLfo = 4;
constexpr int kTrancheMix = 5;
constexpr int kTrancheVca = 6;
constexpr int kTrancheSeqA = 7;
constexpr int kTrancheSeqB = 8;
constexpr int kTrancheFx = 9;
constexpr int kTrancheRnd = 10;
constexpr int kTrancheDrum = 11;
constexpr int kTrancheRhythm = 12;
constexpr int kTrancheLoop = 13;
constexpr int kTrancheCvio = 14;
constexpr int kTrancheUtil = 15;

// --- Audio : PCM5102A sur I2S0 ---------------------------------------
constexpr gpio_num_t I2S_BCLK = GPIO_NUM_5;
constexpr gpio_num_t I2S_WS   = GPIO_NUM_6;
constexpr gpio_num_t I2S_DOUT = GPIO_NUM_7;

// --- Bus SPI2 des MCP3208 + MCP4822 ----------------------------------
constexpr gpio_num_t ADC_MOSI = GPIO_NUM_11;
constexpr gpio_num_t ADC_SCLK = GPIO_NUM_12;
constexpr gpio_num_t ADC_MISO = GPIO_NUM_13;

// --- Adressage commun des CD74HC4067 ---------------------------------
constexpr gpio_num_t MUX_S0 = GPIO_NUM_14;
constexpr gpio_num_t MUX_S1 = GPIO_NUM_15;
constexpr gpio_num_t MUX_S2 = GPIO_NUM_16;
constexpr gpio_num_t MUX_S3 = GPIO_NUM_17;

// --- Bus SPI3 full-duplex des chaînes 595 / 165 ----------------------
// MOSI -> SER des 74HC595 ; MISO <- QH des 74HC165 ; CLK commun.
constexpr gpio_num_t SHIFT_MOSI  = GPIO_NUM_2;
constexpr gpio_num_t SHIFT_MISO  = GPIO_NUM_10;
constexpr gpio_num_t SHIFT_CLK   = GPIO_NUM_4;
constexpr gpio_num_t SHIFT_LATCH = GPIO_NUM_1;  // RCLK des 595
constexpr gpio_num_t SHIFT_PL_N  = GPIO_NUM_9;  // /PL des 165
constexpr gpio_num_t PATCH_OE_N  = GPIO_NUM_8;  // /OE commun CS/AUX/PATCH, pull-up matériel

// --- Encodeur ---------------------------------------------------------
constexpr gpio_num_t ENC_A = GPIO_NUM_18;
constexpr gpio_num_t ENC_B = GPIO_NUM_21;

// --- MAX7219 ----------------------------------------------------------
constexpr gpio_num_t MAX7219_DIN  = GPIO_NUM_38;
constexpr gpio_num_t MAX7219_CLK  = GPIO_NUM_39;
constexpr gpio_num_t MAX7219_LOAD = GPIO_NUM_40;

// --- Analyseur Sunton -------------------------------------------------
constexpr gpio_num_t ANALYZER_UART_TX = GPIO_NUM_47;
constexpr gpio_num_t ANALYZER_UART_RX = GPIO_NUM_48;

// --- DAC CV analogique ------------------------------------------------
constexpr gpio_num_t CVDAC_CS = GPIO_NUM_41;

// --- Liaison série vers la carte looper RP2350 -------------------------
// GPIO 42 était le DERNIER GPIO libre du module. Après cette ligne, il n'en
// reste aucun : toute extension devra passer par les chaînes 595/165 ou
// libérer une broche ailleurs.
constexpr gpio_num_t LOOPER_UART_TX = GPIO_NUM_42;

// --- USB Host Launchpad Mini MK1/MK2 ----------------------------------
// PHY USB-OTG interne : D- = GPIO19, D+ = GPIO20. Le 5 V VBUS du port
// USB-A est commandé par AUX3 via un interrupteur high-side limité à 500 mA.
constexpr uint8_t AUX_USB_VBUS_EN = 0x08;
// Bits auxiliaires restants : /CS des deux MCP4822 de la tranche CV I/O.
// Il ne reste plus aucun GPIO libre, d'où ce passage par le registre.
constexpr uint8_t AUX_CVIO_CS0    = 0x20;
constexpr uint8_t AUX_CVIO_CS1    = 0x40;
constexpr int USB_OC_PATCH_SPARE_BIT = kPatchDestinations; // bit 57, premier bit 74HCS165 libre

// --- Réserve ----------------------------------------------------------
// Aucun GPIO libre : GPIO42 est affecté au looper. Une future entrée MIDI
// devra partager/étendre la liaison série ou passer par un périphérique externe.
// Console 43/44 et strapping 0/3/45/46 restent préservés.

} // namespace hw
