"""Load the saved pipeline and run one fictional educational prediction."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.project_config import FEATURES, FRIENDLY_NAMES, METADATA_FILE, MODEL_FILE  # noqa: E402


FICTIONAL_PROFILE = {
    "HighBP": 1,
    "HighChol": 1,
    "CholCheck": 1,
    "BMI": 31.0,
    "Smoker": 1,
    "Stroke": 0,
    "HeartDiseaseorAttack": 0,
    "PhysActivity": 1,
    "Fruits": 1,
    "Veggies": 1,
    "HvyAlcoholConsump": 0,
    "AnyHealthcare": 1,
    "NoDocbcCost": 0,
    "GenHlth": 3,
    "MentHlth": 2,
    "PhysHlth": 4,
    "DiffWalk": 0,
    "Sex": 1,
    "Age": 8,
    "Education": 5,
    "Income": 6,
}


def main() -> None:
    model = joblib.load(MODEL_FILE)
    metadata = json.loads(METADATA_FILE.read_text())
    row = pd.DataFrame([FICTIONAL_PROFILE], columns=FEATURES)

    probability = float(model.predict_proba(row)[0, 1])
    threshold = float(metadata["decision_threshold"])
    message = "Elevated associated pattern" if probability >= threshold else "No elevated associated pattern"

    transformed = model.named_steps["preprocessing"].transform(row)[0]
    coefficients = model.named_steps["model"].coef_[0]
    contributions = (
        pd.Series(transformed * coefficients, index=FEATURES)
        .sort_values(key=np.abs, ascending=False)
        .head(5)
    )

    print("=" * 72)
    print("LOCAL SAVED-MODEL DEMONSTRATION — FICTIONAL PROFILE")
    print("=" * 72)
    print(f"Model artifact: {MODEL_FILE}")
    print("\nSelected fictional inputs")
    print("  High blood pressure: Yes     High cholesterol: Yes")
    print("  BMI: 31.0                    General health: Good")
    print("  Physical activity: Yes       Age category: 55–59")
    print(f"\nModel score:     {probability:.1%}")
    print(f"Threshold:       {threshold:.0%}")
    print(f"Displayed result: {message}")
    print("\nLargest contributions to the model's log-odds score")
    for feature, value in contributions.items():
        print(f"  {FRIENDLY_NAMES[feature]:<43} {value:+.3f}")
    print("\nThe prediction was produced by the saved pipeline on this computer.")
    print("Fictional educational example only — not medical advice or diagnosis.")
    print("=" * 72)


if __name__ == "__main__":
    main()
