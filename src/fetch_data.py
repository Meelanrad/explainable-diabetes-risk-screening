"""Download and validate the official UCI CDC/BRFSS dataset."""

from __future__ import annotations

import json

import pandas as pd
from ucimlrepo import fetch_ucirepo

from project_config import DATA_DIR, DATA_FILE, FEATURES, TARGET


def fetch_and_save() -> pd.DataFrame:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dataset = fetch_ucirepo(id=891)
    features = dataset.data.features.copy()
    targets = dataset.data.targets.copy()

    if TARGET not in targets.columns and targets.shape[1] == 1:
        targets.columns = [TARGET]

    frame = pd.concat([features, targets[[TARGET]]], axis=1)
    missing = [column for column in FEATURES + [TARGET] if column not in frame.columns]
    if missing:
        raise ValueError(f"Dataset is missing expected columns: {missing}")

    frame = frame[FEATURES + [TARGET]]
    if len(frame) != 253_680:
        raise ValueError(f"Expected 253,680 rows, received {len(frame):,}")
    if frame[TARGET].nunique() != 2:
        raise ValueError("Target must contain exactly two classes")

    frame.to_csv(DATA_FILE, index=False)
    provenance = {
        "dataset": "CDC Diabetes Health Indicators",
        "uci_id": 891,
        "uci_doi": "10.24432/C53919",
        "source_url": "https://archive.ics.uci.edu/dataset/891/cdc+diabetes+health+indicators",
        "rows": int(frame.shape[0]),
        "predictors": int(len(FEATURES)),
        "target": TARGET,
        "missing_values": int(frame.isna().sum().sum()),
    }
    (DATA_DIR / "provenance.json").write_text(json.dumps(provenance, indent=2))
    return frame


if __name__ == "__main__":
    data = fetch_and_save()
    print(f"Saved {data.shape[0]:,} rows and {data.shape[1]} columns to {DATA_FILE}")

