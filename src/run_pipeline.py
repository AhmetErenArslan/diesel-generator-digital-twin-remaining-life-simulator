"""End-to-end processing pipeline for the fixed capstone project."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

import pandas as pd

from anomaly_detector import AnomalyDetector
from digital_twin import DigitalTwin
from real_data_preprocessor import preprocess_datalog, preprocess_many
from rul_predictor import RULPredictor


def process_files(input_files: List[Path], output_dir: Path, master_only: bool = False) -> pd.DataFrame:
    output_dir.mkdir(parents=True, exist_ok=True)

    if master_only:
        df = preprocess_datalog(input_files[0])
    else:
        df = preprocess_many(input_files)

    twin = DigitalTwin().fit_baselines(df)
    df = twin.compute_health(df, fit_baselines=False)

    detector = AnomalyDetector().fit_baselines(df)
    df = detector.detect(df, fit_baselines=False)

    # RUL is computed on the whole resulting dataframe for a summary only.
    rul = RULPredictor().fit(df).predict()

    health_path = output_dir / "health_data_real.csv"
    anomalies_path = output_dir / "anomaly_events.csv"
    summary_path = output_dir / "summary.json"

    df.to_csv(health_path, index=False)
    df[df["anomaly"]].to_csv(anomalies_path, index=False)

    running_df = df[df["running"]]
    summary = {
        "rows_total": int(len(df)),
        "rows_running": int(len(running_df)),
        "input_files": [str(p) for p in input_files],
        "nominal_frequency_hz": twin.baselines.nominal_frequency_hz,
        "nominal_phase_voltage_v": twin.baselines.nominal_phase_voltage_v,
        "nominal_battery_v": twin.baselines.nominal_battery_v,
        "coolant_center_c": twin.baselines.coolant_center_c,
        "mean_generator_soh_running": float(running_df["generator_soh"].mean()) if len(running_df) else None,
        "min_generator_soh_running": float(running_df["generator_soh"].min()) if len(running_df) else None,
        "anomaly_count": int(df["anomaly"].sum()),
        "critical_anomaly_count": int((df["anomaly_severity"] == "CRITICAL").sum()),
        "rul": rul.as_dict(),
        "note": "RUL is trend-based because the real datalog is not a complete run-to-failure dataset.",
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"Saved processed health data: {health_path}")
    print(f"Saved anomaly events:       {anomalies_path}")
    print(f"Saved summary:              {summary_path}")
    print(json.dumps(summary, indent=2))
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Run real-data digital twin pipeline.")
    parser.add_argument("--input", nargs="*", help="Raw CSV file(s). If omitted, data/raw/*.CSV is used.")
    parser.add_argument("--output-dir", default="data/processed", help="Output directory")
    parser.add_argument("--master-only", action="store_true", help="Use only the first input file")
    args = parser.parse_args()

    if args.input:
        input_files = [Path(p) for p in args.input]
    else:
        input_files = sorted(Path("data/raw").glob("*.CSV"))
        # Prefer the longest master file first for --master-only mode.
        input_files = sorted(input_files, key=lambda p: (p.name != "20251017.CSV", p.name))

    if not input_files:
        raise SystemExit("No input CSV files found.")

    process_files(input_files, Path(args.output_dir), master_only=args.master_only)


if __name__ == "__main__":
    main()
