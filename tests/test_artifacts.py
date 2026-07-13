import json
from pathlib import Path

import joblib
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def test_saved_model_and_metadata_are_consistent():
    metadata = json.loads((ROOT / "models" / "model_metadata.json").read_text())
    model = joblib.load(ROOT / "models" / "diabetes_screening_pipeline.joblib")
    row = pd.DataFrame([{feature: 0 for feature in metadata["feature_order"]}])
    row["BMI"] = 25
    row["GenHlth"] = 3
    row["Age"] = 7
    row["Education"] = 5
    row["Income"] = 6
    probability = float(model.predict_proba(row)[0, 1])
    assert 0.0 <= probability <= 1.0
    assert 0.0 < metadata["decision_threshold"] < 1.0


def test_required_result_files_exist():
    required = [
        "model_comparison.csv",
        "logistic_cross_validation.csv",
        "threshold_analysis.csv",
        "knn_grid_search.csv",
        "figures/class_distribution.png",
        "figures/model_comparison.png",
        "figures/confusion_matrices.png",
        "figures/roc_curves.png",
        "figures/system_architecture.png",
        "figures/streamlit_interface.png",
    ]
    for relative in required:
        assert (ROOT / "results" / relative).exists(), relative
