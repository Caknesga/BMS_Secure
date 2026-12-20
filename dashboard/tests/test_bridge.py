import csv
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import serial

from dashboard.services.serial_service import Bridge
from dashboard.services.telemetry_service import normalize
from host.receiver import samples

ROW = dict(battery_id="BAT-001", sequence_number=12, uptime_ms=12000,
           voltage_v=51.2, current_a=4.5, temperature_c=25.1, soc_percent=84.925,
           soh_percent=96.5, cycle_count=247, operating_mode="DISCHARGING")


class TestBridge(unittest.TestCase):
    def test_framing(self):
        port = Mock()
        data = json.dumps(ROW).encode()
        port.read_until.side_effect = [b"ESP-ROM:esp32c3\n", b"I (99) boot\n",
                                       b"{bad}\n", b"[]\n", b"\xff\n",
                                       b"x"*1024, b"tail\n", data[:8], b"", data[8:]+b"\r\n"]
        bad = Mock()
        self.assertEqual(next(samples(port, invalid=bad)), ROW)
        self.assertEqual(bad.call_count, 4)

    def test_validation(self):
        self.assertEqual(normalize(ROW)["power_w"], 230.4)
        self.assertEqual(normalize(dict(ROW, current_a=-3))["power_w"], -153.6)
        for key, value in [("voltage_v", float("nan")), ("current_a", False),
                           ("battery_id", "<tag>"), ("sequence_number", -1),
                           ("soc_percent", 101), ("operating_mode", {})]:
            self.assertIsNone(normalize(dict(ROW, **{key: value})))

    def test_health(self):
        b = Bridge()
        b.reader = Mock()
        self.assertEqual(b.snapshot()["state"], "WAITING")
        b.accept(ROW)
        b.accept(dict(ROW, sequence_number=15, uptime_ms=15000))
        b.accept(dict(ROW, sequence_number=1, uptime_ms=1000))
        b.accept({})
        s = b.snapshot()
        self.assertEqual((s["total"], s["missing"], s["resets"], s["invalid"]), (3, 2, 1, 1))
        self.assertEqual(s["state"], "CONNECTED")
        with patch("time.monotonic", return_value=b.last+5.01):
            self.assertEqual(b.snapshot()["state"], "STALE")
        for _ in range(3601):
            b.accept(ROW)
        self.assertEqual(len(b.snapshot()["rows"]), 3600)

    def test_recording_and_disconnect(self):
        with tempfile.TemporaryDirectory() as folder:
            b = Bridge(folder)
            device = serial.serial_for_url("loop://", timeout=.05)
            with patch("serial.Serial", return_value=device) as opened:
                b.connect("test", 115200)
                try:
                    b.connect("test", 115200)
                    opened.assert_called_once()
                    b.recording(True)
                    device.write(b"bad\n" + json.dumps(ROW).encode()+b"\n")
                    for _ in range(100):
                        if b.snapshot()["total"]:
                            break
                        time.sleep(.01)
                    for _ in range(10):
                        self.assertEqual(len(b.snapshot()["rows"]), 1)
                    b.recording(False)
                    b.recording(True)
                finally:
                    b.disconnect()
            self.assertFalse(device.is_open)
            files = list(Path(folder).glob("*.csv"))
            self.assertEqual(len(files), 2)
            records = [r for f in files for r in csv.DictReader(f.read_text().splitlines())]
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["power_w"], "230.4")
            self.assertTrue(records[0]["pc_timestamp_utc"].endswith("+00:00"))
            b.connect(None, 115200, True)
            b.recording(True)
            b.disconnect()
            self.assertEqual(len(list(Path(folder).glob("demo/*.csv"))), 1)

    def test_busy(self):
        b = Bridge()
        with patch("serial.Serial", side_effect=serial.SerialException("busy")):
            b.connect("test", 115200)
        self.assertEqual(b.snapshot()["state"], "ERROR")
        self.assertIn("Monitor", b.error)

    def test_removal_and_reconnect(self):
        b = Bridge()
        device = Mock()
        device.read_until.side_effect = [json.dumps(ROW).encode()+b"\n",
                                         serial.SerialException("removed")]
        with patch("serial.Serial", return_value=device), patch(
                "dashboard.services.serial_service.ports", return_value={}):
            b.connect("test", 115200)
            for _ in range(100):
                if not b.snapshot()["active"]:
                    break
                time.sleep(.01)
        self.assertEqual(b.snapshot()["state"], "DISCONNECTED")
        self.assertEqual(b.snapshot()["total"], 1)
        self.assertFalse(b.snapshot()["demo"])
        device.close.assert_called_once()
        with patch("serial.Serial", return_value=serial.serial_for_url("loop://", timeout=.05)):
            b.connect("test", 115200)
            try:
                self.assertEqual(b.snapshot()["state"], "WAITING")
            finally:
                b.disconnect()
