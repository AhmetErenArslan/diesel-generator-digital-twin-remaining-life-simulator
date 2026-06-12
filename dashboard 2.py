import streamlit as st
import pandas as pd
from rul_predictor import RULPredictor
from anomaly_detector import AnomalyDetector
import time

st.set_page_config(layout="wide")

placeholder = st.empty()

while True:

    with placeholder.container():

        try:
            df = pd.read_csv("health_data.csv")

            detector = AnomalyDetector()
            df = detector.detect(df)

            latest = df.iloc[-1]

            st.title("🚀 Digital Twin Dashboard")

            # =========================
            # SIDEBAR (TÜM DEĞERLER)
            # =========================
            st.sidebar.header("📊 Live Sensor Values")

            for col in [
                "coolant_temp","oil_pressure","vibration","exhaust_temp",
                "rpm","winding_temp","voltage","current",
                "insulation_resistance","bearing_vibration"
            ]:
                st.sidebar.metric(col, f"{latest[col]:.2f}")

            # =========================
            # HEALTH
            # =========================
            c1, c2, c3 = st.columns(3)

            c1.metric("Engine SoH", f"{latest['engine_soh']*100:.2f}%")
            c2.metric("Alternator SoH", f"{latest['alternator_soh']*100:.2f}%")
            c3.metric("Generator SoH", f"{latest['generator_soh']*100:.2f}%")

            # =========================
            # STATUS + ANOMALY
            # =========================
            col1, col2 = st.columns(2)

            with col1:
                if latest["generator_soh"] < 0.6:
                    st.error("CRITICAL")
                elif latest["generator_soh"] < 0.75:
                    st.warning("DEGRADING")
                else:
                    st.success("NORMAL")

            with col2:
                if latest["anomaly"]:
                    st.error("⚠️ Anomaly detected")
                    st.write("Reason:", latest["anomaly_reason"])
                else:
                    st.success("No anomaly")

            # =========================
            # RUL
            # =========================
            predictor = RULPredictor()
            predictor.train(df)

            st.metric("RUL", f"{predictor.predict_rul(len(df))} cycles")

            # =========================
            # TREND
            # =========================
            df["oil_trend"] = df["oil_pressure"].rolling(50).mean()
            df["vibration_trend"] = df["vibration"].rolling(50).mean()

            col1, col2 = st.columns(2)

            with col1:
                st.write("Oil Pressure")
                st.line_chart(df[["oil_pressure", "oil_trend"]])

            with col2:
                st.write("Vibration")
                st.line_chart(df[["vibration", "vibration_trend"]])

            # =========================
            # HEALTH TREND
            # =========================
            st.subheader("Health Trend")

            st.line_chart(df[[
                "engine_soh",
                "alternator_soh",
                "generator_soh"
            ]])

            # =========================
            # ANOMALY TABLE
            # =========================
            st.subheader("Recent Anomalies")

            st.dataframe(df[df["anomaly"]][[
                "timestamp",
                "anomaly_reason",
                "efficiency",
                "vibration"
            ]].tail())

        except:
            st.write("Waiting for data...")

    time.sleep(2)