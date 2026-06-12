"""
Digital Twin health model for the instructor-provided diesel generator datalogs.

Important note:
The real files do not contain vibration, exhaust temperature, winding temperature,
or insulation resistance. Therefore this twin uses only the available real sensors:
oil pressure, coolant temperature, generator voltage/frequency/current and battery voltage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional

import numpy as np
import pandas as pd


def clip01(value: float) -> float:
    if pd.isna(value):
        return np.nan
    return float(max(0.0, min(1.0, value)))


def higher_is_better(value: float, fault_low: float, healthy_low: float) -> float:
    """0 below fault_low, 1 above healthy_low."""
    if pd.isna(value):
        return np.nan
    return clip01((value - fault_low) / (healthy_low - fault_low))


def band_score(value: float, center: float, good_width: float, fault_width: float) -> float:
    """
    Score a value around a baseline.
    1 inside +/- good_width, then linearly decreases to 0 at +/- fault_width.
    """
    if pd.isna(value) or pd.isna(center):
        return np.nan
    deviation = abs(value - center)
    if deviation <= good_width:
        return 1.0
    return clip01(1.0 - (deviation - good_width) / max(1e-9, (fault_width - good_width)))


def lower_is_better(value: float, healthy_high: float, fault_high: float) -> float:
    """1 below healthy_high, 0 above fault_high."""
    if pd.isna(value):
        return np.nan
    if value <= healthy_high:
        return 1.0
    return clip01(1.0 - (value - healthy_high) / max(1e-9, fault_high - healthy_high))


@dataclass
class Baselines:
    nominal_frequency_hz: float = 50.0
    nominal_phase_voltage_v: float = 230.0
    nominal_battery_v: float = 28.0
    oil_healthy_bar: float = 3.0
    oil_fault_bar: float = 1.0
    coolant_center_c: float = 83.0
    coolant_good_width_c: float = 12.0
    coolant_fault_width_c: float = 35.0


@dataclass
class DigitalTwin:
    """Component-level and system-level SoH calculation."""

    baselines: Baselines = field(default_factory=Baselines)
    calibrated: bool = False

    def fit_baselines(self, df: pd.DataFrame) -> "DigitalTwin":
        """
        Learn nominal frequency, voltage, battery and coolant values from running rows.
        This prevents the real dataset's no-load 51.5 Hz normal value from being flagged as faulty.
        """
        running = df[df.get("running", False) == True].copy()
        if len(running) == 0:
            return self

        def med(col: str, fallback: float, min_valid: Optional[float] = None) -> float:
            if col not in running:
                return fallback
            s = pd.to_numeric(running[col], errors="coerce").dropna()
            if min_valid is not None:
                s = s[s > min_valid]
            return float(s.median()) if len(s) else fallback

        self.baselines.nominal_frequency_hz = med("gen_freq", self.baselines.nominal_frequency_hz, min_valid=5)
        self.baselines.nominal_phase_voltage_v = med("gen_voltage_avg", self.baselines.nominal_phase_voltage_v, min_valid=50)
        self.baselines.nominal_battery_v = med("battery_voltage", self.baselines.nominal_battery_v, min_valid=5)
        self.baselines.coolant_center_c = med("coolant_temp", self.baselines.coolant_center_c, min_valid=20)
        self.calibrated = True
        return self

    def engine_health_row(self, row: pd.Series) -> Dict[str, float]:
        """Engine / combustion side health based on real available sensors."""
        if not bool(row.get("running", False)):
            return {
                "oil_score": np.nan,
                "coolant_score": np.nan,
                "engine_frequency_score": np.nan,
                "battery_score": np.nan,
                "engine_soh": np.nan,
            }

        b = self.baselines
        oil_score = higher_is_better(row.get("oil_pressure"), b.oil_fault_bar, b.oil_healthy_bar)
        coolant_score = band_score(row.get("coolant_temp"), b.coolant_center_c, b.coolant_good_width_c, b.coolant_fault_width_c)
        frequency_score = band_score(row.get("gen_freq"), b.nominal_frequency_hz, good_width=0.5, fault_width=5.0)
        battery_score = band_score(row.get("battery_voltage"), b.nominal_battery_v, good_width=1.5, fault_width=6.0)

        weights = {
            "oil_score": 0.35,
            "coolant_score": 0.25,
            "engine_frequency_score": 0.25,
            "battery_score": 0.15,
        }
        scores = {
            "oil_score": oil_score,
            "coolant_score": coolant_score,
            "engine_frequency_score": frequency_score,
            "battery_score": battery_score,
        }
        engine_soh = np.nansum([scores[k] * w for k, w in weights.items()]) / np.nansum(
            [w for k, w in weights.items() if not pd.isna(scores[k])]
        )
        scores["engine_soh"] = clip01(engine_soh)
        return scores

    def generator_health_row(self, row: pd.Series) -> Dict[str, float]:
        """Alternator / generator electrical health based on real available sensors."""
        if not bool(row.get("running", False)):
            return {
                "voltage_score": np.nan,
                "voltage_balance_score": np.nan,
                "generator_frequency_score": np.nan,
                "current_balance_score": np.nan,
                "electrical_soh": np.nan,
            }

        b = self.baselines
        voltage_score = band_score(row.get("gen_voltage_avg"), b.nominal_phase_voltage_v, good_width=5.0, fault_width=35.0)
        voltage_balance_score = lower_is_better(row.get("voltage_imbalance_pct"), healthy_high=2.0, fault_high=10.0)
        frequency_score = band_score(row.get("gen_freq"), b.nominal_frequency_hz, good_width=0.5, fault_width=5.0)

        # If the generator is unloaded, current readings around zero should not be treated as imbalance faults.
        if row.get("gen_current_avg", 0) < 1:
            current_balance_score = 1.0
        else:
            current_balance_score = lower_is_better(row.get("current_imbalance_pct"), healthy_high=5.0, fault_high=25.0)

        weights = {
            "voltage_score": 0.35,
            "voltage_balance_score": 0.25,
            "generator_frequency_score": 0.25,
            "current_balance_score": 0.15,
        }
        scores = {
            "voltage_score": voltage_score,
            "voltage_balance_score": voltage_balance_score,
            "generator_frequency_score": frequency_score,
            "current_balance_score": current_balance_score,
        }
        electrical_soh = np.nansum([scores[k] * w for k, w in weights.items()]) / np.nansum(
            [w for k, w in weights.items() if not pd.isna(scores[k])]
        )
        scores["electrical_soh"] = clip01(electrical_soh)
        return scores

    def compute_health(self, df: pd.DataFrame, fit_baselines: bool = True) -> pd.DataFrame:
        if fit_baselines or not self.calibrated:
            self.fit_baselines(df)

        out = df.copy()
        engine_scores = out.apply(self.engine_health_row, axis=1, result_type="expand")
        electrical_scores = out.apply(self.generator_health_row, axis=1, result_type="expand")
        out = pd.concat([out, engine_scores, electrical_scores], axis=1)
        out["generator_soh"] = out[["engine_soh", "electrical_soh"]].mean(axis=1, skipna=True)
        out.loc[~out["running"], "generator_soh"] = np.nan

        out["health_status"] = "OFFLINE"
        out.loc[out["running"] & (out["generator_soh"] >= 0.80), "health_status"] = "NORMAL"
        out.loc[out["running"] & (out["generator_soh"] < 0.80) & (out["generator_soh"] >= 0.60), "health_status"] = "DEGRADING"
        out.loc[out["running"] & (out["generator_soh"] < 0.60), "health_status"] = "CRITICAL"
        return out
