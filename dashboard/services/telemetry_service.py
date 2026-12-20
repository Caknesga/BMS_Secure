import math
import re
from datetime import datetime, timezone


COUNTERS = ("sequence_number", "uptime_ms", "cycle_count")
MEASUREMENTS = ("voltage_v", "current_a", "temperature_c", "soc_percent", "soh_percent")
FIELDS = ("pc_timestamp_utc", "battery_id", *COUNTERS[:2], *MEASUREMENTS,
          "cycle_count", "operating_mode", "power_w")


def normalize(raw):
    """Keep only protocol fields and reject unsafe display or numeric values."""
    if not isinstance(raw, dict) or not set(FIELDS[1:-1]) <= raw.keys():
        return None
    if not isinstance(raw["battery_id"], str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", raw["battery_id"]):
        return None
    if raw["operating_mode"] not in ("CHARGING", "DISCHARGING", "IDLE"):
        return None
    if any(type(raw[k]) is not int or not 0 <= raw[k] < 2**64 for k in COUNTERS):
        return None
    if any(type(raw[k]) not in (int, float) or not -1e9 < raw[k] < 1e9
           for k in MEASUREMENTS):
        return None
    if any(not 0 <= raw[k] <= 100 for k in ("soc_percent", "soh_percent")):
        return None
    return {"pc_timestamp_utc": datetime.now(timezone.utc).isoformat(),
            **{k: raw[k] for k in FIELDS[1:-1]},
            "power_w": round(raw["voltage_v"] * raw["current_a"], 10)}


def demo_samples(stop):
    soc = 85.0
    n = 0
    while not stop.is_set():
        n += 1
        phase = (n - 1) % 120
        amps = (4.5 + math.sin(n / 5) if phase < 60 else
                -4.5 + math.sin(n / 5) if phase < 110 else 0)
        soc = min(95, max(10, soc - amps / 720))
        yield dict(battery_id="DEMO-001", sequence_number=n, uptime_ms=n * 1000,
                   voltage_v=round(44.4 + .08 * soc - .035 * amps, 3),
                   current_a=round(amps, 3), temperature_c=round(27 + 2 * math.sin(n / 20), 2),
                   soc_percent=round(soc, 4), soh_percent=96.5, cycle_count=247,
                   operating_mode="CHARGING" if amps < 0 else "DISCHARGING" if amps else "IDLE")
        stop.wait(1)
