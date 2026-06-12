"""Trend-based Remaining Useful Life estimator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

import numpy as np
import pandas as pd


@dataclass
class RULResult:
    rul_steps: Optional[int]
    rul_hours: Optional[float]
    slope_per_step: Optional[float]
    current_soh: Optional[float]
    message: str

    def as_dict(self) -> Dict[str, Optional[float] | str]:
        return {
            "rul_steps": self.rul_steps,
            "rul_hours": self.rul_hours,
            "slope_per_step": self.slope_per_step,
            "current_soh": self.current_soh,
            "message": self.message,
        }


class RULPredictor:
    """
    Demonstrative linear trend RUL estimator.

    The real datalog is not a run-to-failure dataset, so this should be presented as a
    trend-based demonstrator, not as a fully trained prognostics model.
    """

    def __init__(self, failure_threshold: float = 0.60, window: int = 60, rolling_window: int = 10, min_degradation_slope: float = 1e-5):
        self.failure_threshold = failure_threshold
        self.window = window
        self.rolling_window = rolling_window
        self.min_degradation_slope = min_degradation_slope
        self.y: Optional[np.ndarray] = None
        self.sample_period_seconds: float = 6.0

    def fit(self, df: pd.DataFrame, soh_col: str = "generator_soh") -> "RULPredictor":
        work = df[df.get("running", True) == True].copy()
        if soh_col not in work:
            self.y = None
            return self

        y = pd.to_numeric(work[soh_col], errors="coerce").dropna()
        if len(y) < max(self.window, self.rolling_window + 2):
            self.y = None
            return self

        smooth = y.rolling(self.rolling_window, min_periods=self.rolling_window).mean().dropna()
        self.y = smooth.values[-self.window:] if len(smooth) >= self.window else smooth.values

        # Estimate sample period from timestamps if available.
        if "timestamp" in work.columns:
            t = pd.to_datetime(work["timestamp"], errors="coerce").dropna().sort_values()
            if len(t) > 3:
                diffs = t.diff().dt.total_seconds().dropna()
                diffs = diffs[(diffs > 0) & (diffs < 3600)]
                if len(diffs):
                    self.sample_period_seconds = float(diffs.median())
        return self

    def predict(self) -> RULResult:
        if self.y is None or len(self.y) < 3:
            return RULResult(None, None, None, None, "Not enough running SoH history for RUL estimation")

        y = self.y
        x = np.arange(len(y))
        slope, intercept = np.polyfit(x, y, 1)
        current_soh = float(y[-1])

        if current_soh <= self.failure_threshold:
            return RULResult(0, 0.0, float(slope), current_soh, "Already below failure threshold")

        if slope >= -self.min_degradation_slope:
            return RULResult(None, None, float(slope), current_soh, "No meaningful decreasing SoH trend detected; RUL is not finite in this window")

        steps = int(max(0, np.ceil((self.failure_threshold - current_soh) / slope)))
        hours = steps * self.sample_period_seconds / 3600.0
        return RULResult(steps, hours, float(slope), current_soh, "Trend-based RUL estimate")

    # Backward-compatible method name for the original dashboard style.
    def train(self, df: pd.DataFrame) -> None:
        self.fit(df)

    def predict_rul(self) -> Optional[int]:
        return self.predict().rul_steps
