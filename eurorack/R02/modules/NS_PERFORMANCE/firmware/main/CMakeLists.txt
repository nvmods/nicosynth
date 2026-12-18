idf_component_register(SRCS "main.cpp" "usb_midi.cpp" INCLUDE_DIRS "." REQUIRES usb driver esp_timer nvs_flash)
target_compile_features(${COMPONENT_LIB} PRIVATE cxx_std_17)
