"""Rule-based anomaly detection for real diesel generator datalogs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import numpy as np
import pandas as pd


@dataclass
class AnomalyLimits:
    oil_low_bar: float = 2.5
    oil_critical_bar: float = 1.5
    coolant_high_c: float = 95.0
    coolant_critical_c: float = 100.0
    voltage_imbalance_warn_pct: float = 5.0
    voltage_imbalance_critical_pct: float = 10.0
    voltage_deviation_warn_v: float = 15.0
    voltage_deviation_critical_v: float = 35.0
    frequency_deviation_warn_hz: float = 1.5
    frequency_deviation_critical_hz: float = 4.0
    battery_low_v: float = 24.0


class AnomalyDetector:
    """
    Detect anomalies using transparent engineering rules.

    This is preferred for the capstone report because the available instructor data is not
    labelled as normal/fault for every row. Each alert has an explainable reason.
    """

    def __init__(self, limits: AnomalyLimits | None = None):
        self.limits = limits or AnomalyLimits()
        self.nominal_frequency_hz = 50.0
        self.nominal_voltage_v = 230.0

    def fit_baselines(self, df: pd.DataFrame) -> "AnomalyDetector":
        running = df[df.get("running", False) == True]
        if len(running):
            freq = pd.to_numeric(running.get("gen_freq"), errors="coerce")
            volt = pd.to_numeric(running.get("gen_voltage_avg"), errors="coerce")
            freq = freq[freq > 5].dropna()
            volt = volt[volt > 50].dropna()
            if len(freq):
                self.nominal_frequency_hz = float(freq.median())
            if len(volt):
                self.nominal_voltage_v = float(volt.median())
        return self

    def explain_row(self, row: pd.Series) -> List[str]:
        reasons: List[str] = []
        L = self.limits

        if not bool(row.get("running", False)):
            # Offline rows are operating state, not health anomalies.
            return reasons

        oil = row.get("oil_pressure", np.nan)
        coolant = row.get("coolant_temp", np.nan)
        voltage = row.get("gen_voltage_avg", np.nan)
        freq = row.get("gen_freq", np.nan)
        v_imb = row.get("voltage_imbalance_pct", np.nan)
        batt = row.get("battery_voltage", np.nan)

        if pd.notna(oil):
            if oil < L.oil_critical_bar:
                reasons.append("Critical low oil pressure")
            elif oil < L.oil_low_bar:
                reasons.append("Low oil pressure")

        if pd.notna(coolant):
            if coolant > L.coolant_critical_c:
                reasons.append("Critical high coolant temperature")
            elif coolant > L.coolant_high_c:
                reasons.append("High coolant temperature")

        if pd.notna(freq):
            dev = abs(freq - self.nominal_frequency_hz)
            if dev > L.frequency_deviation_critical_hz:
                reasons.append("Critical frequency deviation")
            elif dev > L.frequency_deviation_warn_hz:
                reasons.append("Frequency deviation")

        if pd.notna(voltage):
            dev = abs(voltage - self.nominal_voltage_v)
            if dev > L.voltage_deviation_critical_v:
                reasons.append("Critical generator voltage deviation")
            elif dev > L.voltage_deviation_warn_v:
                reasons.append("Generator voltage deviation")

        if pd.notna(v_imb):
            if v_imb > L.voltage_imbalance_critical_pct:
                reasons.append("Critical phase voltage imbalance")
            elif v_imb > L.voltage_imbalance_warn_pct:
                reasons.append("Phase voltage imbalance")

        if pd.notna(batt) and batt < L.battery_low_v:
            reasons.append("Low battery voltage")

        return reasons

    def detect(self, df: pd.DataFrame, fit_baselines: bool = True) -> pd.DataFrame:
        if fit_baselines:
            self.fit_baselines(df)

        out = df.copy()
        reason_lists = out.apply(self.explain_row, axis=1)
        out["anomaly_reason"] = reason_lists.apply(lambda items: " | ".join(items) if items else "")
        out["anomaly"] = out["anomaly_reason"].astype(bool)

        # Severity is useful in dashboard and tables.
        out["anomaly_severity"] = "NONE"
        out.loc[out["anomaly"], "anomaly_severity"] = "WARNING"
        out.loc[out["anomaly_reason"].str.contains("Critical", case=False, na=False), "anomaly_severity"] = "CRITICAL"
        return out
