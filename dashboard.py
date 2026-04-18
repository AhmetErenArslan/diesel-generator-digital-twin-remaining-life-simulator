import streamlit as st
import pandas as pd
from rul_predictor import RULPredictor

# load data
df = pd.read_csv("health_data.csv")

st.title("Digital Twin - Predictive Maintenance Dashboard")

# latest values
latest = df.iloc[-1]

# =========================
# HEALTH METRICS
# =========================
st.subheader("System Health")

col1, col2, col3 = st.columns(3)

col1.metric("Engine SoH", f"{latest['engine_soh']*100:.2f}%")
col2.metric("Alternator SoH", f"{latest['alternator_soh']*100:.2f}%")
col3.metric("Generator SoH", f"{latest['generator_soh']*100:.2f}%")

# =========================
# ALERT SYSTEM
# =========================
st.subheader("System Status")

if latest["generator_soh"] < 0.6:
    st.error("CRITICAL: Generator health is below threshold!")
elif latest["generator_soh"] < 0.75:
    st.warning("Warning: Generator health is degrading")
else:
    st.success("System operating normally")

# =========================
# RUL PREDICTION
# =========================
st.subheader("RUL Prediction")

predictor = RULPredictor()
predictor.train(df)

rul = predictor.predict_rul(len(df))

st.metric("Remaining Useful Life", f"{rul} cycles")

# =========================
# SENSOR GRAPHS
# =========================
st.subheader("Sensor Trends")

st.line_chart(df[[
    "coolant_temp",
    "oil_pressure",
    "vibration"
]])

# =========================
# HEALTH GRAPHS
# =========================
st.subheader("Health Trends")

st.line_chart(df[[
    "engine_soh",
    "alternator_soh",
    "generator_soh"
]])