import streamlit as st


def overview(data, preview):
    row = data["rows"][-1] if data["rows"] else {}
    state = data["state"]
    demo = data["demo"] if row or data["active"] else preview
    clock = row["pc_timestamp_utc"][11:19] + " UTC" if row else "—"
    badge = "DEMO MODE" if demo else "SYNTHETIC BMS"
    st.html(f"""<div class="top">
        <div><div class="title">Secure Battery Data Bridge</div>
        <div class="subtitle">Real-Time Battery Monitoring</div></div>
        <div class="identity"><b>{row.get('battery_id','—')}</b>
        <span class="badge {'STALE' if demo else 'synthetic'}">{badge}</span>
        <span class="badge {state}">● &nbsp;{state}</span>
        <small>Last received &nbsp; {clock}</small></div></div>""")
    for key in ("error", "storage_error"):
        if data[key]:
            st.error(data[key])
    if row and state != "CONNECTED":
        st.warning(f"Last known measurements · {state.lower()} · {data['age']:.0f} seconds ago")
    elif not row:
        st.caption("Waiting for valid telemetry…" if data["active"] else
                   "Select a serial port or enable demo mode, then click Connect.")

    def number(field, digits=1):
        return f"{row[field]:,.{digits}f}" if row else "—"

    soc, soh = row.get("soc_percent", 0), row.get("soh_percent", 0)
    temp = row.get("temperature_c", 0)
    color = "ERROR" if temp >= 55 else "STALE" if temp >= 40 else "CONNECTED"
    mode = row.get("operating_mode", "—")
    cards = [
        ("State of charge", number("soc_percent", 2), "%",
         f'<div class="cell"><div style="width:{soc}%"></div></div>', "synthetic"),
        ("State of health", number("soh_percent"), "%",
         f'<div class="ring" style="--pct:{soh}%"></div>', "CONNECTED"),
        ("Cycle count", number("cycle_count", 0), "", '<span class="symbol">↻</span>', ""),
        ("Temperature", number("temperature_c"), "°C", '<span class="symbol">℃</span>', color),
        ("Voltage", number("voltage_v", 2), "V", "", ""),
        ("Current", number("current_a", 2), "A", "", ""),
        ("Power", number("power_w", 2), "W", "", ""),
        ("Operating mode", mode.title(), "", "", mode),
    ]
    content = "".join(f'<div class="tile"><div>{label}</div><div class="reading {tone if row else ""}">'
                      f'{value} <small>{unit}</small>{icon}</div></div>'
                      for label, value, unit, icon, tone in cards)
    st.html(f'<div class="tiles">{content}</div>')


def device(data):
    row = data["rows"][-1] if data["rows"] else {}
    seconds = row.get("uptime_ms", 0) // 1000
    uptime = f"{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}"
    items = [
        ("Battery ID", row.get("battery_id", "—")), ("Uptime", uptime if row else "—"),
        ("Last sequence", row.get("sequence_number", "—")), ("Received", data["total"]),
        ("Sample rate", f'{data["hz"]:.2f} Hz' if data["hz"] else "—"),
        ("Invalid", data["invalid"]), ("Missing", data["missing"]), ("Resets", data["resets"]),
        ("Last received", row["pc_timestamp_utc"][11:19] + " UTC" if row else "—"),
        ("Sample age", f'{data["age"]:.1f} s' if row else "—")]
    st.markdown("#### Device information")
    info = "".join(f"<div>{k}<b>{v}</b></div>" for k, v in items)
    st.html(f'<div class="info">{info}</div>')
