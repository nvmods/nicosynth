# LOOPER RP2350 — V4.5-RC1 prototype

PGA2350 A4, Pico SDK >= 2.3.0 et hardware_psram (à vérifier sur la cible). Compiler : `cmake -S . -B build -DPICO_BOARD=pimoroni_pga2350` puis `cmake --build build`.

Le chemin cible `src/audio_i2s.cpp` remplace les anciennes fonctions audio vides ; PIO esclave sur GP16 BCLK, GP17 LRCK, GP18 ADC DOUT, GP19 DAC DIN. PCM1808 maître avec oscillateur externe 12,288 MHz, 48 kHz, 64 BCK par trame, FMT=0. Pas de DMA dans ce candidat ; les deux FIFO sont surveillées et resynchronisées en cas de défaut. Ne pas considérer le pilote comme validé sans compilation et mesures. UART RX GP5, écran et LED inchangés. Voir schéma `../kicad/looper_rp2350/` et `../docs/CONSOLIDATION_V4_5_RC1.md`. La microSD reste non implémentée.

PSRAM : 18 s/piste, 6,59 Mio ; repli SRAM 0,83 s/piste. Mixer dry/wet externe, branchement direct du DAC maître à la face maître si module absent.
