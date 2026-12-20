import csv
import io
from datetime import datetime, timezone
from pathlib import Path

from .telemetry_service import FIELDS


def export(rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


class Recorder:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.file = None

    def start(self, demo):
        folder = self.directory / "demo" if demo else self.directory
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        prefix = "demo" if demo else "battery"
        self.file = (folder / f"{prefix}_telemetry_{stamp}.csv").open(
            "x", newline="", encoding="utf-8")
        self.writer = csv.DictWriter(self.file, FIELDS)
        self.writer.writeheader()
        self.file.flush()

    def write(self, row):
        if self.file:
            self.writer.writerow(row)
            self.file.flush()

    def close(self):
        file, self.file = self.file, None
        if file:
            file.close()
