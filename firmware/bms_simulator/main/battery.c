#include "battery.h"

battery_t battery_init(void)
{
    return (battery_t){.soc_percent = 85, .temperature_c = 25, .cycles = 247};
}

void battery_step(battery_t *b)
{
    // Reverse direction on the next sample after reaching a limit.
    if (b->soc_percent <= 10) {
        b->charging = true;
    } else if (b->charging && b->soc_percent >= 95) {
        b->charging = false;
        b->cycles++;
    }

    // Positive current drains the simulated 20 Ah pack for one second.
    b->current_a = b->charging ? -3.0 : 4.5;
    b->soc_percent -= b->current_a * 100.0 / (20.0 * 3600.0);
    b->voltage_v = 44.4 + 0.08 * b->soc_percent;
    const double target_c = b->charging ? 27 : 30;
    b->temperature_c += (target_c - b->temperature_c) / 50;
}
