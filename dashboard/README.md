# Secure Battery Data Bridge

Real-Time Battery Monitoring for the Seeed Studio XIAO ESP32-C3. Run this
local Streamlit dashboard from the repository root so Streamlit loads the
dark theme and loopback binding in `.streamlit/config.toml`.

## Start on Windows

Use Python 3.13 (tested) and Command Prompt in the repository root.

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r dashboard/requirements.txt
python -m streamlit run dashboard/app.py
```

Open [localhost:8501](http://localhost:8501). On subsequent runs, activate the
environment and run the last command. In PowerShell, use
`.\.venv\Scripts\Activate.ps1`. If script execution is disabled, use the
interpreter directly after creating the environment.

```powershell
.\.venv\Scripts\python.exe -m pip install -r dashboard/requirements.txt
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

## Connect and monitor

1. Plug the flashed XIAO into a USB-C data cable. Close ESP-IDF Monitor
   with **Ctrl+]** and stop any standalone receiver with **Ctrl+C**.
2. Leave **Demo mode** off. Click **Refresh ports** and select the COM
   device that appears when the board is connected. Windows Device Manager
   lists it under Ports (COM & LPT). Espressif devices appear first.
3. Keep 115200 and click **Connect**. WAITING means the port is open.
   CONNECTED indicates valid samples. STALE means more than five seconds
   have passed since the last valid sample. The cards retain the last
   measurements and charts end at the last received sample.
4. For DISCONNECTED or ERROR, check the cable and close other serial tools.
   If a port is still open, click **Disconnect**. Refresh the list after
   Windows detects the device, then select the current port and reconnect.
   No server restart is needed.
5. For a hardware-free session, disconnect, enable **Demo mode** and click
   **Connect**. The DEMO MODE badge and DEMO-001 identify generated samples.
   Demo cycles through discharge, charging and idle. Disconnect before
   changing sources. A dropped connection never enables demo mode.

All browser tabs share one acquisition service. Use one tab for control.
A successful connection starts a fresh buffer and counters. Download any
history you need before reconnecting. **Clear history** resets the buffer
and counters while leaving recording and existing files intact.

## Capture and stop

Enable **CSV recording** while connected. The service creates a unique
UTC-stamped file under `data/` for the board or `data/demo/` for demo.
Each subsequent valid sample is flushed once with all ten firmware fields,
UTC reception time and signed watts. Disable recording or disconnect to
close the file. **Download buffer CSV** exports all retained rows regardless
of the chart window or recording toggle. The table shows the latest 20.

Click **Disconnect** before flashing or switching applications. Closing a
browser tab leaves the shared reader running. Use **Ctrl+C** in the server
terminal to stop Streamlit.

## Implementation and checks

- `app.py` caches one Bridge. A worker thread reads PySerial through
  `host/receiver.py`, which assembles partial lines and skips known boot
  messages. Invalid JSON, incomplete objects, invalid values and stray
  fragments can increment the invalid count.
- `services/` validates fields, computes voltage × current, writes CSV
  and updates a synchronized deque capped at 3,600 rows. Positive current
  and power indicate discharge. Negative values indicate charging.
- `components/` reads snapshots every second using Streamlit fragments.
  Charts use UTC PC reception times. The rate uses up to 30 recent valid
  receptions. Sequence jumps with advancing uptime count missing samples.
  A drop in uptime with a non-increasing sequence counts as a device reset.
  A disconnect and reconnect starts a new session.
- The temperature colors change at 40 and 55 °C for demonstration.
  They are illustrative visual thresholds. The data is synthetic.

Run automated tests from the repository root in the active environment.

```bat
python -m unittest discover -s dashboard/tests -v
```
