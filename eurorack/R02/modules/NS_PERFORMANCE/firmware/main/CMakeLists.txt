idf_component_register(SRCS "main.cpp" "usb_midi.cpp" INCLUDE_DIRS "." REQUIRES usb driver esp_timer nvs_flash PRIV_REQUIRES esp_driver_ledc)
target_compile_features(${COMPONENT_LIB} PRIVATE cxx_std_17)

# Keep original PCB/DAC compatible unless the protoboard backend is requested.
if(NS_PERFORMANCE_PWM_CV)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE NS_PERFORMANCE_PWM_CV=1)
endif()
