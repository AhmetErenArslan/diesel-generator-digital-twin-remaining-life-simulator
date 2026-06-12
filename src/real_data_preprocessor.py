"""
Real generator datalog preprocessing utilities.

The instructor-provided CSV files use Turkish column names and ';' as a separator.
This module converts those raw datalog files into a clean English-column dataframe
that can be used by the digital twin, anomaly detector, RUL estimator and dashboard.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional

import numpy as np
import pandas as pd

RAW_TO_CLEAN_COLUMNS = {
    "Datalog ZamanI": "timestamp_raw",
    "Bara V1": "bus_v1",
    "Bara V2": "bus_v2",
    "Bara V3": "bus_v3",
    "Bara Frek": "bus_freq",
    "Jen V1": "gen_v1",
    "Jen V2": "gen_v2",
    "Jen V3": "gen_v3",
    "Jen Frek": "gen_freq",
    "Jen I1": "gen_i1",
    "Jen I2": "gen_i2",
    "Jen I3": "gen_i3",
    "Jen kWh": "gen_kwh",
    "Yag BasInc": "oil_pressure_panel",
    "J1939 Yag BasInc": "oil_pressure_j1939",
    "Sog. Suyu SIcaklIk": "coolant_temp_panel",
    "J1939 Sog. Suyu SIcaklIk": "coolant_temp_j1939",
    "Konf AG1": "config_ag1",
    "Konf AG2": "config_ag2",
    "Kabin SIcaklIk": "cabin_temp",
    "Batarya V": "battery_voltage",
    "CalIsma Saat_Dakika": "runtime_raw",
}

NUMERIC_COLUMNS = [
    "bus_v1", "bus_v2", "bus_v3", "bus_freq",
    "gen_v1", "gen_v2", "gen_v3", "gen_freq",
    "gen_i1", "gen_i2", "gen_i3", "gen_kwh",
    "oil_pressure_panel", "oil_pressure_j1939",
    "coolant_temp_panel", "coolant_temp_j1939",
    "config_ag1", "config_ag2", "cabin_temp", "battery_voltage",
]


def _to_numeric(series: pd.Series) -> pd.Series:
    """Convert dirty numeric strings to numeric values."""
    return pd.to_numeric(
        series.astype(str)
        .str.strip()
        .str.replace(",", ".", regex=False)
        .replace({"-----": np.nan, "nan": np.nan, "None": np.nan, "": np.nan}),
        errors="coerce",
    )


def _combine_prefer_j1939(j1939: pd.Series, panel: pd.Series) -> pd.Series:
    """
    Prefer J1939 values when available, otherwise use panel values.
    Zeros are kept, because zero is meaningful when the generator is stopped.
    """
    return j1939.combine_first(panel)


def _mean_phase_values(df: pd.DataFrame, columns: Iterable[str]) -> pd.Series:
    cols = list(columns)
    return df[cols].mean(axis=1, skipna=True)


def _imbalance_percent(df: pd.DataFrame, columns: Iterable[str], avg_col: str) -> pd.Series:
    cols = list(columns)
    max_val = df[cols].max(axis=1, skipna=True)
    min_val = df[cols].min(axis=1, skipna=True)
    avg_val = df[avg_col].replace(0, np.nan)
    return ((max_val - min_val) / avg_val * 100).replace([np.inf, -np.inf], np.nan).fillna(0)


def _parse_runtime_minutes(runtime: Optional[str]) -> Optional[float]:
    """Convert strings such as '1_59' to total minutes."""
    if runtime is None or pd.isna(runtime):
        return np.nan
    text = str(runtime).strip()
    if "_" not in text:
        return np.nan
    try:
        hours, minutes = text.split("_", 1)
        return int(hours) * 60 + int(minutes)
    except Exception:
        return np.nan


def load_raw_datalog(path: str | Path) -> pd.DataFrame:
    """Load one instructor-provided raw CSV file."""
    path = Path(path)
    df = pd.read_csv(path, sep=";", na_values=["-----"], engine="python")
    df = df.drop(columns=[c for c in df.columns if str(c).startswith("Unnamed")], errors="ignore")
    df.columns = [str(c).strip().strip('"') for c in df.columns]
    return df


def preprocess_datalog(path: str | Path, scenario_name: Optional[str] = None) -> pd.DataFrame:
    """
    Convert a raw datalog into the standardized project dataframe.

    Main outputs:
    - timestamp
    - oil_pressure
    - coolant_temp
    - gen_voltage_avg
    - gen_freq
    - gen_current_avg
    - voltage_imbalance_pct
    - current_imbalance_pct
    - rpm_estimated
    - running
    """
    path = Path(path)
    raw = load_raw_datalog(path)
    df = raw.rename(columns=RAW_TO_CLEAN_COLUMNS).copy()

    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            df[col] = _to_numeric(df[col])

    if "timestamp_raw" not in df.columns:
        raise ValueError(f"Missing timestamp column in {path}")

    df["timestamp"] = pd.to_datetime(df["timestamp_raw"], format="%d.%m.%Y %H:%M:%S", errors="coerce")
    df["row_id"] = np.arange(len(df))
    df["source_file"] = path.name
    df["scenario"] = scenario_name or path.stem

    # Use the CAN/J1939 value when it exists, otherwise the panel value.
    df["oil_pressure"] = _combine_prefer_j1939(df.get("oil_pressure_j1939"), df.get("oil_pressure_panel"))
    df["coolant_temp"] = _combine_prefer_j1939(df.get("coolant_temp_j1939"), df.get("coolant_temp_panel"))

    # Electrical derived values.
    df["gen_voltage_avg"] = _mean_phase_values(df, ["gen_v1", "gen_v2", "gen_v3"])
    df["gen_current_avg"] = _mean_phase_values(df, ["gen_i1", "gen_i2", "gen_i3"])
    df["bus_voltage_avg"] = _mean_phase_values(df, ["bus_v1", "bus_v2", "bus_v3"])
    df["voltage_imbalance_pct"] = _imbalance_percent(df, ["gen_v1", "gen_v2", "gen_v3"], "gen_voltage_avg")
    df["current_imbalance_pct"] = _imbalance_percent(df, ["gen_i1", "gen_i2", "gen_i3"], "gen_current_avg")

    # For a 4-pole generator, rpm ~= frequency * 30. This is only an estimate.
    df["rpm_estimated"] = df["gen_freq"] * 30.0

    df["runtime_minutes"] = df.get("runtime_raw", pd.Series(index=df.index, dtype=object)).apply(_parse_runtime_minutes)

    # Running condition is deliberately conservative to avoid treating shutdown rows as failures.
    df["running"] = (
        (df["gen_freq"].fillna(0) > 5)
        & (df["gen_voltage_avg"].fillna(0) > 50)
        & (df["oil_pressure"].fillna(0) > 0.5)
    )

    # Elapsed seconds from beginning of file.
    first_valid_time = df["timestamp"].dropna().min()
    if pd.isna(first_valid_time):
        df["elapsed_seconds"] = np.arange(len(df))
    else:
        df["elapsed_seconds"] = (df["timestamp"] - first_valid_time).dt.total_seconds()

    # Order columns: clean project columns first, original converted columns afterwards.
    first_cols = [
        "row_id", "timestamp", "elapsed_seconds", "source_file", "scenario", "running",
        "oil_pressure", "coolant_temp", "battery_voltage", "cabin_temp",
        "gen_v1", "gen_v2", "gen_v3", "gen_voltage_avg", "voltage_imbalance_pct",
        "gen_freq", "rpm_estimated", "gen_i1", "gen_i2", "gen_i3", "gen_current_avg",
        "current_imbalance_pct", "gen_kwh", "bus_v1", "bus_v2", "bus_v3", "bus_voltage_avg",
        "bus_freq", "runtime_raw", "runtime_minutes",
    ]
    remaining_cols = [c for c in df.columns if c not in first_cols]
    return df[first_cols + remaining_cols]


def preprocess_many(paths: Iterable[str | Path]) -> pd.DataFrame:
    frames = [preprocess_datalog(path) for path in paths]
    if not frames:
        raise ValueError("No files were provided.")
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Preprocess generator datalog CSV files.")
    parser.add_argument("input", nargs="+", help="Raw CSV file(s)")
    parser.add_argument("--output", default="data/processed/cleaned_real_data.csv")
    args = parser.parse_args()

    out = preprocess_many(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(output_path, index=False)
    print(f"Saved {len(out)} rows to {output_path}")
