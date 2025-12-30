import streamlit as st
import serial
import pandas as pd
import time
from streamlit_autorefresh import st_autorefresh

# -----------------------------
# AUTO REFRESH EVERY 250ms
# -----------------------------
st_autorefresh(interval=300, limit=None, key="live_refresh")

# -----------------------------
# PAGE SETUP
# -----------------------------
st.set_page_config(page_title="Electroshield-X", layout="wide")
st.markdown("<h1 style='text-align:center;color:#FF6600;'> Dashboard</h1>", unsafe_allow_html=True)

# -----------------------------
# SERIAL CONNECTION
# -----------------------------
if "ser" not in st.session_state:
    try:
        st.session_state.ser = serial.Serial("COM5", 115200, timeout=0.1)
        time.sleep(2)
    except Exception as e:
        st.error(f"❌ Could not open serial port: {e}")
        st.stop()

ser = st.session_state.ser

# -----------------------------
# DATA STORAGE
# -----------------------------
if "data" not in st.session_state:
    st.session_state.data = []

# -----------------------------
# ALERT COUNTERS
# -----------------------------
if "alert_counters" not in st.session_state:
    st.session_state.alert_counters = {"current":0,"voltage":0,"power":0,"temp":0}

alert_thresholds = {"current":0.35, "voltage":3.40, "power":1.0, "temp":45}
alert_limit = 3  # consecutive readings

# -----------------------------
# READ SERIAL DATA NON-BLOCKING
# -----------------------------
while ser.in_waiting:
    try:
        line = ser.readline().decode("utf-8", errors="ignore").strip()
        if line and line.count(",") == 2:
            voltage, current, temp = map(float, line.split(","))
            power = voltage * current
            st.session_state.data.append({
                "Voltage": voltage,
                "Current": current,
                "Power": power,
                "Temp": temp,
                "Time": int(time.time()*1000)
            })
            st.session_state.data = st.session_state.data[-100:]
    except:
        continue

# -----------------------------
# DASHBOARD DISPLAY
# -----------------------------
if st.session_state.data:
    df = pd.DataFrame(st.session_state.data)
    voltage = df["Voltage"].iloc[-1]
    current = df["Current"].iloc[-1]
    power = df["Power"].iloc[-1]
    temp = df["Temp"].iloc[-1]

    # -----------------------------
    # METRICS
    # -----------------------------
    st.subheader("🔋 Live Measurements")
    c1, c2, c3, c4 = st.columns(4)

    def colored_metric(value, thresholds, unit="", precision=3):
        if value > thresholds[1]:
            color = "#FF3333"
        elif value > thresholds[0]:
            color = "#FFCC00"
        else:
            color = "#33CC33"
        return f"<div style='font-size:32px; color:{color}; font-weight:bold'>{value:.{precision}f} {unit}</div>"

    c1.markdown(colored_metric(voltage, [3.2,3.4], "V", 2), unsafe_allow_html=True)
    c1.markdown("<div style='text-align:center'>Voltage</div>", unsafe_allow_html=True)

    c2.markdown(colored_metric(current, [0.25,0.35], "A", 3), unsafe_allow_html=True)
    c2.markdown("<div style='text-align:center'>Current</div>", unsafe_allow_html=True)

    c3.markdown(colored_metric(power, [0.8,1.0], "W", 3), unsafe_allow_html=True)
    c3.markdown("<div style='text-align:center'>Power</div>", unsafe_allow_html=True)

    c4.markdown(colored_metric(temp, [35,45], "°C", 1), unsafe_allow_html=True)
    c4.markdown("<div style='text-align:center'>Temp</div>", unsafe_allow_html=True)

    # -----------------------------
    # SMART ALERTS (CONSECUTIVE READINGS)
    # -----------------------------
    st.session_state.alert_counters["current"] = st.session_state.alert_counters["current"] + 1 if current > alert_thresholds["current"] else 0
    st.session_state.alert_counters["voltage"] = st.session_state.alert_counters["voltage"] + 1 if voltage > alert_thresholds["voltage"] else 0
    st.session_state.alert_counters["power"] = st.session_state.alert_counters["power"] + 1 if power > alert_thresholds["power"] else 0
    st.session_state.alert_counters["temp"] = st.session_state.alert_counters["temp"] + 1 if temp > alert_thresholds["temp"] else 0

    alerts = []
    if st.session_state.alert_counters["current"] >= alert_limit: alerts.append("⚠️ Current above 350 mA!")
    if st.session_state.alert_counters["voltage"] >= alert_limit: alerts.append("⚠️ Voltage above 3.40 V!")
    if st.session_state.alert_counters["power"] >= alert_limit: alerts.append("⚠️ Power above 1 W!")
    if st.session_state.alert_counters["temp"] >= alert_limit: alerts.append("🌡️ Temperature too high!")

    for alert in alerts:
        st.markdown(f"<h3 style='color:red'>{alert}</h3>", unsafe_allow_html=True)

    # -----------------------------
    # LINE CHART
    # -----------------------------
    st.subheader("📈 Last 100 readings")
    st.line_chart(df.set_index("Time")[["Voltage","Current","Power"]])

    # -----------------------------
    # GAUGES
    # -----------------------------
    st.subheader("💡 Visual Gauges")
    def gauge_bar(label, value, max_value, color="#33CC33"):
        percent = min(100, (value/max_value)*100)
        bar_html = f"""
        <div style='width:100%; background:#ddd; border-radius:5px; height:25px;'>
            <div style='width:{percent}%; background:{color}; height:25px; border-radius:5px; text-align:right; padding-right:5px;'>{value:.3f}</div>
        </div>
        <div style='text-align:center; margin-bottom:10px;'>{label}</div>
        """
        st.markdown(bar_html, unsafe_allow_html=True)

    gauge_bar("Voltage (V)", voltage, 5.0, "#FF9933" if voltage>3.4 else "#33CC33")
    gauge_bar("Current (A)", current, 1.0, "#FF3333" if current>0.35 else "#33CC33")
    gauge_bar("Power (W)", power, 2.0, "#FF3333" if power>1.0 else "#33CC33")
    gauge_bar("Temp (°C)", temp, 50, "#FF3333" if temp>45 else "#33CC33")
