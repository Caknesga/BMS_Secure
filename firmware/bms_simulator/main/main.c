#include <inttypes.h>
#include <stdio.h>
#include "sdkconfig.h"
#include "esp_timer.h"
#include "esp_err.h"
#include "driver/gpio.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "battery.h"

#define DATA_LED_GPIO GPIO_NUM_8  // XIAO ESP32-C3 D8
#define DATA_LED_ON_LEVEL 1
#define DATA_LED_PULSE_MS 100

#if !CONFIG_IDF_TARGET_ESP32C3 || !CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
#error "Select ESP32-C3 and USB Serial/JTAG Controller as primary console in SDK Configuration Editor"
#endif

static void emit_sample(const battery_t *b, uint64_t sequence, int64_t uptime_ms)
{
    printf("{\"battery_id\":\"BAT-001\",\"sequence_number\":%" PRIu64
           ",\"uptime_ms\":%" PRId64 ",\"voltage_v\":%.1f,\"current_a\":%.1f"
           ",\"temperature_c\":%.1f,\"soc_percent\":%.4f,\"soh_percent\":96.5"
           ",\"cycle_count\":%u,\"operating_mode\":\"%s\"}\n",
           sequence, uptime_ms, b->voltage_v, b->current_a, b->temperature_c,
           b->soc_percent, b->cycles, b->charging ? "CHARGING" : "DISCHARGING");
    fflush(stdout);
}

void app_main(void)
{
    ESP_ERROR_CHECK(gpio_reset_pin(DATA_LED_GPIO));
    ESP_ERROR_CHECK(gpio_set_direction(DATA_LED_GPIO, GPIO_MODE_OUTPUT));
    ESP_ERROR_CHECK(gpio_set_level(DATA_LED_GPIO, !DATA_LED_ON_LEVEL));

    battery_t battery = battery_init();
    uint64_t sequence = 0;
    const int64_t start_us = esp_timer_get_time();
    TickType_t last_wake = xTaskGetTickCount();
    for (;;) {
        xTaskDelayUntil(&last_wake, pdMS_TO_TICKS(1000));
        battery_step(&battery);
        emit_sample(&battery, ++sequence, (esp_timer_get_time() - start_us) / 1000);
        gpio_set_level(DATA_LED_GPIO, DATA_LED_ON_LEVEL);
        vTaskDelay(pdMS_TO_TICKS(DATA_LED_PULSE_MS));
        gpio_set_level(DATA_LED_GPIO, !DATA_LED_ON_LEVEL);
    }
}
