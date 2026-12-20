import atexit
import sys
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from dashboard.components.charts import trends, history
from dashboard.components.metrics import overview, device
from dashboard.components.sidebar import controls
from dashboard.services.serial_service import Bridge


@st.cache_resource
def shared_bridge():
    bridge = Bridge()
    atexit.register(bridge.disconnect)
    return bridge


st.set_page_config(page_title="Secure Battery Data Bridge", layout="wide")
st.html((HERE / "assets/style.css").read_text(encoding="utf-8"))
bridge = shared_bridge()
with st.sidebar:
    window, active, recording, preview = controls(bridge)


@st.fragment(run_every=1)
def live():
    data = bridge.snapshot()
    if (active, recording) != (data["active"], bool(data["file"])):
        st.rerun()
    overview(data, preview)
    trends(data["rows"], window)
    device(data)
    history(data)


live()
