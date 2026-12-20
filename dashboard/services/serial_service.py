import threading
import time
from collections import deque
from pathlib import Path

import serial
from serial.tools import list_ports

from host.receiver import samples
from .storage_service import Recorder
from .telemetry_service import demo_samples, normalize


def ports():
    devices = sorted(list_ports.comports(), key=lambda p: p.vid != 0x303A)
    return {p.device: p.description for p in devices}


class Bridge:
    """One reader per Streamlit server. Only immutable rows leave the lock."""

    def __init__(self, directory=Path(__file__).resolve().parents[2] / "data"):
        self.lock = threading.RLock()
        self.stop = threading.Event()
        self.reader = None
        self.recorder = Recorder(directory)
        self.source = ""
        self.demo = False
        self.error = self.storage_error = ""
        self._reset()

    def _reset(self):
        self.rows = deque(maxlen=3600)
        self.times = deque(maxlen=30)
        self.last = None
        self.total = self.invalid = self.missing = self.resets = 0

    def clear(self):
        with self.lock:
            self._reset()

    def connect(self, port, baud, demo=False):
        with self.lock:
            if self.reader is not None:
                return
            self.error = ""
            try:
                device = None if demo else serial.Serial(port, baud, timeout=.25)
            except (OSError, ValueError) as exc:
                self.error = (f"Cannot open {port}. Close ESP-IDF Monitor, receiver.py "
                              f"and other serial tools. Refresh ports and retry. {exc}")
                return
            self._reset()
            self.storage_error = ""
            self.source = "Demo" if demo else port
            self.demo = demo
            self.stop.clear()
            self.reader = threading.Thread(target=self._read, args=(device,),
                                           name="BMS reader", daemon=True)
            self.reader.start()

    def disconnect(self):
        with self.lock:
            reader = self.reader
            self.stop.set()
            self.error = ""
        if reader:
            reader.join(timeout=2)

    def recording(self, enabled):
        with self.lock:
            try:
                if enabled and self.reader and not self.recorder.file:
                    self.storage_error = ""
                    self.recorder.start(self.demo)
                elif not enabled:
                    self.recorder.close()
            except OSError as exc:
                self.storage_error = f"CSV recording stopped. {exc}"
                if self.recorder.file:
                    self.recording(False)

    def _read(self, device):
        try:
            stream = demo_samples(self.stop) if device is None else samples(
                device, stopped=self.stop.is_set, invalid=self.reject)
            for raw in stream:
                self.accept(raw)
        except OSError as exc:
            with self.lock:
                if not self.stop.is_set():
                    try:
                        removed = self.source not in ports()
                    except OSError:
                        removed = False
                    self.error = "" if removed else f"Serial read failed. Reconnect the device. {exc}"
        finally:
            try:
                if device is not None:
                    device.close()
            finally:
                with self.lock:
                    self.recording(False)
                    self.reader = None

    def reject(self):
        with self.lock:
            self.invalid += 1

    def accept(self, raw):
        row = normalize(raw)
        if row is None:
            self.reject()
            return
        with self.lock:
            if self.rows:
                prev = self.rows[-1]
                step = row["sequence_number"] - prev["sequence_number"]
                if row["uptime_ms"] < prev["uptime_ms"] and step <= 0:
                    self.resets += 1
                    self.times.clear()
                elif step > 1 and row["uptime_ms"] >= prev["uptime_ms"]:
                    self.missing += step - 1
            self.last = time.monotonic()
            self.times.append(self.last)
            self.rows.append(row)
            self.total += 1
            try:
                self.recorder.write(row)
            except OSError as exc:
                self.storage_error = f"CSV recording stopped. {exc}"
                self.recording(False)

    def snapshot(self):
        with self.lock:
            age = None if self.last is None else time.monotonic() - self.last
            active = self.reader is not None
            if self.error:
                state = "ERROR"
            elif not active:
                state = "DISCONNECTED"
            elif age is None:
                state = "WAITING"
            else:
                state = "STALE" if age > 5 else "CONNECTED"
            span = self.times[-1] - self.times[0] if self.times else 0
            return dict(rows=list(self.rows), state=state, active=active, demo=self.demo,
                        source=self.source, age=age, total=self.total, invalid=self.invalid,
                        missing=self.missing, resets=self.resets, error=self.error,
                        hz=(len(self.times) - 1) / span if span > 0 else None,
                        storage_error=self.storage_error,
                        file=self.recorder.file.name if self.recorder.file else None)
