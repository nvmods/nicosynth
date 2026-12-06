idf_component_register(
  SRCS "banc_id.cpp"
  INCLUDE_DIRS "."
  REQUIRES esp_driver_spi esp_driver_gpio esp_timer esp_rom
)
