import pandas as pd
from sklearn.ensemble import IsolationForest


class AnomalyDetector:

    def __init__(self):
        self.model = IsolationForest(contamination=0.05, random_state=42)

    def add_features(self, df):

        df["power_est"] = df["voltage"] * df["current"]
        df["efficiency"] = df["power_est"] / df["rpm"]
        df["vibration_ratio"] = df["vibration"] / df["rpm"]
        df["thermal_stress"] = df["winding_temp"] / df["coolant_temp"]

        return df

    def explain_anomaly(self, row):

        reasons = []

        if row["efficiency"] < 10:
            reasons.append("Low efficiency (energy production problem)")

        if row["vibration"] > 0.6:
            reasons.append("High vibration (mechanical issue)")

        if row["oil_pressure"] < 3.0:
            reasons.append("Low oil pressure (lubrication issue)")

        if row["thermal_stress"] > 1:
            reasons.append("Overheating (thermal stress high)")

        if len(reasons) == 0:
            return "Unknown anomaly"

        return " | ".join(reasons)

    def detect(self, df):

        df = self.add_features(df)

        features = df[[
            "coolant_temp","oil_pressure","vibration",
            "voltage","current","rpm",
            "efficiency","vibration_ratio","thermal_stress"
        ]]

        preds = self.model.fit_predict(features)

        df["anomaly"] = preds == -1

        # açıklama ekle
        df["anomaly_reason"] = df.apply(
            lambda row: self.explain_anomaly(row) if row["anomaly"] else "",
            axis=1
        )

        return df