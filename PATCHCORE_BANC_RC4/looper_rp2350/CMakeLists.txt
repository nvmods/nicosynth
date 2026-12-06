cmake_minimum_required(VERSION 3.13)
include(pico_sdk_import.cmake)
project(synthe_looper_v4_4_1 C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)
pico_sdk_init()

add_executable(looper_rp2350
  src/main.cpp src/audio_i2s.cpp src/loop_engine.cpp src/link.cpp src/display.cpp)
target_include_directories(looper_rp2350 PRIVATE src)
target_link_libraries(looper_rp2350 pico_stdlib pico_multicore hardware_uart
  hardware_spi hardware_i2c hardware_pio hardware_dma hardware_psram)
pico_generate_pio_header(looper_rp2350 ${CMAKE_CURRENT_LIST_DIR}/src/i2s.pio)
pico_add_extra_outputs(looper_rp2350)

message(STATUS "Cible recommandee: -DPICO_BOARD=pimoroni_pga2350 avec Pico SDK >= 2.3.0")
