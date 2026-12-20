from datetime import timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard.services.storage_service import export

SERIES = [
    ("voltage_v", "Battery voltage", "V", "#36d8cc", .1),
    ("current_a", "Battery current", "A", "#72adff", .2),
    ("temperature_c", "Temperature", "°C", "#ffba68", .2),
    ("soc_percent", "State of charge", "%", "#62e2a2", .02),
]


def trends(rows, window):
    frame = pd.DataFrame(rows)
    span = 0
    if rows:
        timestamps = pd.to_datetime(frame.pc_timestamp_utc, utc=True, format="ISO8601")
        frame.index = timestamps.dt.tz_localize(None)
        span = (frame.index[-1] - frame.index[0]).total_seconds()
        if window:
            frame = frame.loc[frame.index[-1] - timedelta(seconds=window):]
    note = f"{span:.0f} s of {window} s available" if window and span < window else (
        f"{len(frame):,} samples" if window else f"{len(rows):,} of 3,600 buffered")
    st.html(f'<div class="section">Telemetry trends <small>PC time · UTC &nbsp; / &nbsp; {note}</small></div>')
    for i, (field, label, unit, color, pad) in enumerate(SERIES):
        if i % 2 == 0:
            columns = st.columns(2)
        fig = go.Figure()
        if rows:
            values = frame[field]
            margin = max(pad, (values.max() - values.min()) * .15)
            fig.add_scatter(x=frame.index, y=values, mode="lines" if len(frame) > 1 else "markers",
                            line=dict(color=color, width=2),
                            hovertemplate="%{x|%H:%M:%S} UTC<br>%{y:,.4~f} " + unit + "<extra></extra>")
            fig.update_yaxes(range=[values.min()-margin, values.max()+margin])
            if span < 5:
                fig.update_xaxes(dtick=1000, range=[frame.index[-1] - timedelta(seconds=5),
                                                   frame.index[-1] + timedelta(milliseconds=200)])
        else:
            fig.add_annotation(text="No samples yet", showarrow=False, x=.5, y=.5,
                               xref="paper", yref="paper", font_color="#91a5bd")
            fig.update_xaxes(visible=False)
            fig.update_yaxes(visible=False)
        fig.update_layout(template="none", height=216, margin=dict(l=60,r=22,t=46,b=34),
                          title=dict(text=f"{label}  ·  {unit}", x=.04, font=dict(size=15,color=color)),
                          paper_bgcolor="#101e2e", plot_bgcolor="#101e2e",
                          font=dict(color="#a5b8ce",size=11), hovermode="x unified",
                          uirevision=str(window))
        fig.update_xaxes(type="date", tickformat="%H:%M:%S", nticks=5, gridcolor="#213246")
        fig.update_yaxes(nticks=5, gridcolor="#25364a", zerolinecolor="#40546d")
        with columns[i % 2]:
            st.plotly_chart(fig, theme=None, key=field, width="stretch",
                            config={"displaylogo": False, "displayModeBar": "hover"})


def history(data):
    rows = data["rows"]
    left, right = st.columns([3,1])
    left.markdown("#### Telemetry history")
    prefix = "demo" if data["demo"] else "battery"
    right.download_button("Download buffer CSV", export(rows), f"{prefix}_history.csv",
                          "text/csv", disabled=not rows, on_click="ignore", width="stretch")
    if rows:
        labels = {"pc_timestamp_utc":"PC time (UTC)", "sequence_number":"Sequence",
                  "voltage_v":"V", "current_a":"A", "power_w":"W", "temperature_c":"°C",
                  "soc_percent":"SoC (%)", "soh_percent":"SoH (%)", "cycle_count":"Cycles",
                  "operating_mode":"Mode"}
        frame = pd.DataFrame(rows[-20:][::-1])[list(labels)]
        frame["pc_timestamp_utc"] = frame.pc_timestamp_utc.str[:23].str.replace("T"," ")
        st.dataframe(frame.rename(columns=labels), hide_index=True, width="stretch")
    else:
        st.caption("The latest 20 records will appear here.")
