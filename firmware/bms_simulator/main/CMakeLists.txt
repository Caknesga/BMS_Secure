idf_component_register(SRCS "main.c" "battery.c"
                       INCLUDE_DIRS "."
                       PRIV_REQUIRES esp_timer esp_driver_gpio)
