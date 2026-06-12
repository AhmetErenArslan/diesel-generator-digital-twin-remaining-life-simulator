"""Streamlit dashboard for real generator datalog replay.

Run:
    streamlit run dashboard.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd
import streamlit as st

# Allow imports from src/ when dashboard is run from project root.
sys.path.append(str(Path(__file__).resolve().parent / "src"))

from anomaly_detector import AnomalyDetector
from digital_twin import DigitalTwin
from real_data_preprocessor import preprocess_datalog
from rul_predictor import RULPredictor

st.set_page_config(page_title="Generator Digital Twin", layout="wide")

RAW_DIR = Path("data/raw")


@st.cache_data(show_spinner=False)
def load_and_process(path: str) -> pd.DataFrame:
    df = preprocess_datalog(path)
    twin = DigitalTwin().fit_baselines(df)
    df = twin.compute_health(df, fit_baselines=False)
    detector = AnomalyDetector().fit_baselines(df)
    df = detector.detect(df, fit_baselines=False)
    return df


def fmt(value, digits=2, suffix=""):
    if pd.isna(value):
        return "—"
    return f"{value:.{digits}f}{suffix}"


def status_box(status: str, running: bool):
    if not running:
        st.info("OFFLINE / STOPPED")
    elif status == "CRITICAL":
        st.error("CRITICAL")
    elif status == "DEGRADING":
        st.warning("DEGRADING")
    else:
        st.success("NORMAL")


def main():
    st.title("Diesel-Electric Generator Digital Twin")
    st.caption("Real datalog replay + SoH + anomaly detection + trend-based RUL demonstration")

    raw_files = sorted(RAW_DIR.glob("*.CSV"))
    if not raw_files:
        st.error("No raw CSV files found in data/raw")
        return

    default_index = next((i for i, p in enumerate(raw_files) if p.name == "20251017.CSV"), 0)
    selected = st.sidebar.selectbox("Raw datalog file", raw_files, index=default_index, format_func=lambda p: p.name)
    df = load_and_process(str(selected))

    st.sidebar.subheader("Replay Control")
    if "row_idx" not in st.session_state or st.session_state.get("selected_file") != selected.name:
        st.session_state.row_idx = 0
        st.session_state.selected_file = selected.name

    auto = st.sidebar.checkbox("Auto replay", value=False)
    speed = st.sidebar.slider("Replay speed (seconds)", 0.1, 3.0, 0.5, 0.1)
    row_idx = st.sidebar.slider("Current row", 0, len(df) - 1, st.session_state.row_idx)
    st.session_state.row_idx = row_idx

    history = df.iloc[: row_idx + 1].copy()
    latest = history.iloc[-1]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Oil pressure", fmt(latest["oil_pressure"], suffix=" bar"))
    c2.metric("Coolant temp", fmt(latest["coolant_temp"], suffix=" °C"))
    c3.metric("Generator freq", fmt(latest["gen_freq"], suffix=" Hz"))
    c4.metric("Generator voltage avg", fmt(latest["gen_voltage_avg"], suffix=" V"))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Engine SoH", fmt(latest["engine_soh"] * 100 if pd.notna(latest["engine_soh"]) else None, suffix="%"))
    c2.metric("Electrical SoH", fmt(latest["electrical_soh"] * 100 if pd.notna(latest["electrical_soh"]) else None, suffix="%"))
    c3.metric("Generator SoH", fmt(latest["generator_soh"] * 100 if pd.notna(latest["generator_soh"]) else None, suffix="%"))
    c4.metric("Battery", fmt(latest["battery_voltage"], suffix=" V"))

    left, right = st.columns([1, 2])
    with left:
        st.subheader("Current Status")
        status_box(str(latest["health_status"]), bool(latest["running"]))
        if bool(latest["anomaly"]):
            st.error(f"Anomaly: {latest['anomaly_reason']}")
        else:
            st.success("No anomaly in current row")

        rul_result = RULPredictor(window=60, rolling_window=10).fit(history).predict()
        if rul_result.rul_hours is None:
            st.metric("RUL", "Not finite")
            st.caption(rul_result.message)
        else:
            st.metric("RUL", f"{rul_result.rul_hours:.2f} hours")
            st.caption(rul_result.message)

    with right:
        st.subheader("Health Trend")
        st.line_chart(history.set_index("timestamp")[["engine_soh", "electrical_soh", "generator_soh"]])

    st.subheader("Sensor Trends")
    t1, t2 = st.columns(2)
    with t1:
        st.line_chart(history.set_index("timestamp")[["oil_pressure", "coolant_temp", "battery_voltage"]])
    with t2:
        st.line_chart(history.set_index("timestamp")[["gen_freq", "gen_voltage_avg", "voltage_imbalance_pct"]])

    st.subheader("Recent Anomalies")
    anomalies = history[history["anomaly"]]
    if len(anomalies):
        st.dataframe(
            anomalies[[
                "timestamp", "anomaly_severity", "anomaly_reason", "oil_pressure", "coolant_temp",
                "gen_freq", "gen_voltage_avg", "voltage_imbalance_pct", "generator_soh"
            ]].tail(20),
            use_container_width=True,
        )
    else:
        st.write("No anomalies up to the selected row.")

    with st.expander("Processed data preview"):
        st.dataframe(history.tail(50), use_container_width=True)

    if auto:
        if st.session_state.row_idx < len(df) - 1:
            st.session_state.row_idx += 1
        time.sleep(speed)
        st.rerun()


if __name__ == "__main__":
    main()
