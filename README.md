# Diesel-Electric Generator Digital Twin — Fixed Capstone Prototype

This package is the corrected version of the capstone prototype. It integrates the instructor-provided real generator datalog CSV files instead of relying only on fully synthetic sensor simulation.

## What this project does

1. Reads raw generator CSV datalogs with Turkish column names.
2. Cleans and standardizes the data into English engineering variables.
3. Computes Engine SoH, Electrical/Generator SoH and overall Generator SoH.
4. Detects explainable anomalies such as low oil pressure, frequency deviation, voltage deviation and phase imbalance.
5. Estimates Remaining Useful Life using a transparent trend-based method.
6. Displays everything in a Streamlit dashboard with datalog replay.

## Important academic positioning

The provided real CSV files are **not complete run-to-failure datasets**. Therefore, the RUL module should be presented as a **trend-based demonstrative estimator**, not as a fully trained industrial prognostics model.

Recommended wording for the report:

> This study initially used synthetic sensor streams to develop the digital twin architecture. After real generator datalog files were provided, the system was adapted to process real operating data. Since the available real dataset does not include complete run-to-failure behavior, RUL estimation is implemented as a trend-based demonstrative estimator rather than a fully trained degradation model.

## Folder structure

```text
.
├── dashboard.py
├── requirements.txt
├── data
│   ├── raw                 # instructor-provided CSV files
│   └── processed           # generated outputs
├── docs
│   ├── Capstone_Project_Original_Outline.docx
│   └── What_To_Tell_Advisor_TR.md
├── src
│   ├── real_data_preprocessor.py
│   ├── digital_twin.py
│   ├── anomaly_detector.py
│   ├── rul_predictor.py
│   ├── run_pipeline.py
│   └── synthetic_sensor_simulator.py
└── archive/original_code   # original uploaded scripts, kept for comparison
```

## Installation

```bash
pip install -r requirements.txt
```

## Run the full processing pipeline

From the project root:

```bash
python src/run_pipeline.py --input data/raw/20251017.CSV --output-dir data/processed --master-only
```

This creates:

- `data/processed/health_data_real.csv`
- `data/processed/anomaly_events.csv`
- `data/processed/summary.json`

## Run the dashboard

```bash
streamlit run dashboard.py
```

The dashboard lets you select one of the raw CSV files and replay the datalog row-by-row.

## Main engineering assumptions

- The raw files do not include vibration, exhaust temperature, winding temperature, insulation resistance or fuel consumption.
- Therefore, the corrected model uses the sensors that are actually available: oil pressure, coolant temperature, phase voltages, generator frequency, currents and battery voltage.
- Generator speed is estimated as `rpm ≈ frequency × 30`, assuming a 4-pole generator.
- Offline/stopped rows are not treated as health failures.
- Nominal voltage and frequency are calibrated from running rows in the selected datalog.

## Report-ready contribution statement

This project demonstrates a simulation-to-real-data digital twin workflow for a diesel-electric generator. The final prototype processes real datalog files, computes component-level and system-level health scores, detects explainable anomalies, and visualizes operational health in an interactive dashboard. The RUL estimator is intentionally kept as a simple transparent trend model because the available data does not include full degradation-to-failure trajectories.
