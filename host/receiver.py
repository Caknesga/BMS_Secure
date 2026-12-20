"""Print complete BMS samples from the XIAO USB console as JSON lines."""

import argparse
import json
import sys

import serial


FIELDS = {
    "battery_id", "sequence_number", "uptime_ms", "voltage_v", "current_a",
    "temperature_c", "soc_percent", "soh_percent", "cycle_count", "operating_mode",
}


def samples(port, *, stopped=lambda: False, invalid=lambda: None):
    pending = bytearray()
    dropping = False
    while not stopped():
        part = port.read_until(b"\n", size=1024)
        if not part:
            continue
        if dropping:
            dropping = not part.endswith(b"\n")
            continue
        pending.extend(part)
        if len(pending) > 1024:
            dropping = not pending.endswith(b"\n")
            invalid()
            pending.clear()
            continue
        if not pending.endswith(b"\n"):
            continue  # A read timeout can split a line.
        line = bytes(pending).strip()
        pending.clear()
        if not line or line.startswith((b"ESP-ROM", b"Build:", b"rst:", b"boot:",
                                        b"load:", b"entry ", b"Saved PC:", b"SPIWP:",
                                        b"mode:", b"\x1b[", b"I (", b"W (", b"E (",
                                        b"D (", b"V (")):
            continue
        try:
            record = json.loads(line.decode("utf-8"))
        except (ValueError, RecursionError):
            invalid()
            continue
        if isinstance(record, dict) and FIELDS <= record.keys():
            yield record
        else:
            invalid()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="Windows COM port listed for the XIAO")
    args = parser.parse_args()
    try:
        with serial.Serial(args.port, baudrate=115200, timeout=1) as port:
            for record in samples(port):
                print(json.dumps(record, separators=(",", ":")), flush=True)
    except KeyboardInterrupt:
        return 0
    except serial.SerialException as exc:
        print(f"{exc}\nClose other monitors, check the COM port and retry.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
