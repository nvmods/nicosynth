#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1
RC3_ALL_LAYERS=1 RC3_PRIORITY=ADC_CS15_N,ADC_CS1_N,ADC_CS6_N,ADC_CS8_N,ADC_CS7_N,AUX6 python generateurs/route_rc4.py backplane
RC3_FORCE4=1 RC3_PRIORITY=LED_OUT,SW_OUT,SPI_MOSI,SPI_MISO,SPI_SCLK python generateurs/route_rc4.py distribution
python generateurs/route_rc4.py tranche panel_universel panel_faders panel_steps panel_cv_reel
python generateurs/check_pcb_rc3.py
python generateurs/validate_kicad.py
python generateurs/finaliser_rc4.py
