#pragma once

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    double soc_percent;
    double voltage_v;
    double current_a;
    double temperature_c;
    unsigned cycles;
    bool charging;
} battery_t;

battery_t battery_init(void);
void battery_step(battery_t *battery);
