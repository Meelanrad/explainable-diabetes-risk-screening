"""Print a concise, reproducible inspection of the local CDC/BRFSS CSV."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.project_config import DATA_FILE, FEATURES, TARGET  # noqa: E402


def main() -> None:
    data = pd.read_csv(DATA_FILE)
    target_counts = data[TARGET].astype(int).value_counts().sort_index()
    missing_cells = int(data[[*FEATURES, TARGET]].isna().sum().sum())

    print("=" * 68)
    print("LOCAL DATASET INSPECTION — CDC/BRFSS DIABETES INDICATORS")
    print("=" * 68)
    print(f"CSV file:       {DATA_FILE}")
    print(f"Rows:           {len(data):,}")
    print(f"Predictors:     {len(FEATURES)}")
    print(f"Target column:  {TARGET}")
    print(f"Missing cells:  {missing_cells:,}")
    print("\nReported-status target distribution")
    print(f"  Class 0 — no reported diabetes:          {target_counts.get(0, 0):>7,}")
    print(f"  Class 1 — prediabetes/diabetes reported: {target_counts.get(1, 0):>7,}")
    print(f"  Positive-label prevalence:               {data[TARGET].mean():>7.1%}")
    print("\nFirst eight predictor names")
    print("  " + ", ".join(FEATURES[:8]))
    print("\nInspection completed from the CSV stored on this computer.")
    print("=" * 68)


if __name__ == "__main__":
    main()
