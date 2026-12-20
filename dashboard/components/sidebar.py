from pathlib import Path

import streamlit as st

from dashboard.services.serial_service import ports

WINDOWS = {"Last 30 seconds": 30, "Last 1 minute": 60, "Last 5 minutes": 300,
           "Last 15 minutes": 900, "Entire current session": None}


def controls(bridge):
    data = bridge.snapshot()
    active = data["active"]
    st.html('<div class="brand"><span>ϟ</span> Battery Bridge</div>')
    st.caption("CONNECTION CONTROL")
    if active:
        st.session_state.demo = data["demo"]
    demo = st.toggle("Demo mode", key="demo", disabled=active)
    if st.button("Refresh ports", disabled=active or demo, width="stretch") or "ports" not in st.session_state:
        try:
            st.session_state.ports = ports()
        except OSError as exc:
            st.session_state.ports = {}
            st.error(str(exc))
    choices = st.session_state.ports
    port = st.selectbox("Serial port", list(choices), disabled=active or demo,
                        placeholder="No ports detected")
    if port and not demo:
        st.caption(choices[port])
    baud = st.selectbox("Baud rate", [115200, 57600, 38400, 19200, 9600],
                        disabled=active or demo)
    left, right = st.columns(2)
    if left.button("Connect", type="primary", disabled=active or not (port or demo), width="stretch"):
        bridge.connect(port, baud, demo)
        st.rerun()
    if right.button("Disconnect", disabled=not active, width="stretch"):
        bridge.disconnect()
        st.rerun()

    @st.fragment(run_every=1)
    def status():
        snap = bridge.snapshot()
        st.html(f'<div class="badge {snap["state"]}">● &nbsp;{snap["state"]} &nbsp; {snap["source"]}</div>')

    status()
    st.divider()
    st.caption("CAPTURE & DISPLAY")
    st.session_state.csv_enabled = bool(data["file"])
    st.toggle("CSV recording", key="csv_enabled", disabled=not active,
              on_change=lambda: bridge.recording(st.session_state.csv_enabled))
    if data["file"]:
        st.caption(Path(data["file"]).name)
    selected = st.selectbox("Chart time window", list(WINDOWS), index=1)
    if st.button("Clear history", width="stretch", help="Reset buffered rows and counters. CSV files are preserved."):
        bridge.clear()
    st.caption("XIAO ESP32-C3  ·  USB Serial/JTAG")
    return WINDOWS[selected], active, bool(data["file"]), demo
