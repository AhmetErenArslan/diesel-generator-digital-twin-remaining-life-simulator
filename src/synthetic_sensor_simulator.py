"""Optional synthetic data simulator kept only as a fallback/demo.

The main project now uses instructor-provided real datalog CSV files. This simulator is not
used by default, but it remains useful if a fully controlled degradation experiment is needed.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import random

import numpy as np
import pandas as pd


class SensorSimulator:
    def __init__(self):
        self.time = datetime.now()
        self.coolant_temp = 45.0
        self.oil_pressure = 3.8
        self.gen_freq = 51.5
        self.gen_voltage_avg = 230.0
        self.battery_voltage = 28.0
        self.vibration = 0.20
        self.insulation_resistance = 150.0

    @staticmethod
    def add_noise(value: float, sigma: float) -> float:
        return float(value + np.random.normal(0, sigma))

    def simulate_degradation(self) -> None:
        self.oil_pressure -= 0.0002
        self.vibration += 0.00005
        self.insulation_resistance -= 0.005
        if self.coolant_temp < 83:
            self.coolant_temp += 0.05

    def temporary_fault_factor(self) -> float:
        # Returns a transient spike, not a permanently accumulated jump.
        return random.uniform(0.15, 0.45) if random.random() < 0.02 else 0.0

    def generate_step(self) -> dict:
        self.simulate_degradation()
        vibration_spike = self.temporary_fault_factor()
        row = {
            "timestamp": self.time,
            "running": True,
            "oil_pressure": self.add_noise(self.oil_pressure, 0.03),
            "coolant_temp": self.add_noise(self.coolant_temp, 0.3),
            "battery_voltage": self.add_noise(self.battery_voltage, 0.05),
            "gen_freq": self.add_noise(self.gen_freq, 0.05),
            "gen_v1": self.add_noise(230, 1.0),
            "gen_v2": self.add_noise(230, 1.0),
            "gen_v3": self.add_noise(230, 1.0),
            "vibration": self.add_noise(self.vibration + vibration_spike, 0.01),
            "insulation_resistance": self.add_noise(self.insulation_resistance, 0.5),
        }
        self.time += timedelta(seconds=6)
        return row

    def generate(self, n_steps: int = 1000) -> pd.DataFrame:
        rows = [self.generate_step() for _ in range(n_steps)]
        df = pd.DataFrame(rows)
        df["gen_voltage_avg"] = df[["gen_v1", "gen_v2", "gen_v3"]].mean(axis=1)
        df["voltage_imbalance_pct"] = ((df[["gen_v1", "gen_v2", "gen_v3"]].max(axis=1) - df[["gen_v1", "gen_v2", "gen_v3"]].min(axis=1)) / df["gen_voltage_avg"] * 100)
        df["gen_current_avg"] = 0.0
        df["current_imbalance_pct"] = 0.0
        df["rpm_estimated"] = df["gen_freq"] * 30
        return df


if __name__ == "__main__":
    out = Path("data/processed/synthetic_demo_data.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    df = SensorSimulator().generate(1000)
    df.to_csv(out, index=False)
    print(f"Saved {out}")
