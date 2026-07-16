import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from src.project_config import FEATURES, KNN_NEIGHBORS, KNN_WEIGHTS


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def artifacts():
    metadata = json.loads((ROOT / "models" / "model_metadata.json").read_text())
    model = joblib.load(ROOT / "models" / "diabetes_screening_pipeline.joblib")
    return model, metadata


def fixed_input() -> pd.DataFrame:
    row = {feature: 0 for feature in FEATURES}
    row.update(
        {
            "HighBP": 1,
            "HighChol": 1,
            "CholCheck": 1,
            "BMI": 31.0,
            "Smoker": 1,
            "PhysActivity": 1,
            "Fruits": 1,
            "Veggies": 1,
            "AnyHealthcare": 1,
            "GenHlth": 3,
            "MentHlth": 2,
            "PhysHlth": 4,
            "Sex": 1,
            "Age": 8,
            "Education": 5,
            "Income": 6,
        }
    )
    return pd.DataFrame([row], columns=FEATURES)


def test_saved_feature_order_matches_configuration(artifacts):
    _, metadata = artifacts
    assert metadata["feature_order"] == FEATURES


def test_fixed_prediction_is_reproducible_and_valid(artifacts):
    model, metadata = artifacts
    row = fixed_input()
    first = float(model.predict_proba(row)[0, 1])
    second = float(model.predict_proba(row)[0, 1])
    assert first == pytest.approx(second, abs=1e-12)
    assert 0.0 <= first <= 1.0
    assert 0.0 < float(metadata["decision_threshold"]) < 1.0


def test_missing_numeric_value_is_imputed(artifacts):
    model, _ = artifacts
    row = fixed_input()
    row.loc[0, "BMI"] = np.nan
    probability = float(model.predict_proba(row)[0, 1])
    assert np.isfinite(probability)
    assert 0.0 <= probability <= 1.0


def test_required_result_files_exist():
    required = [
        "model_comparison.csv",
        "logistic_cross_validation.csv",
        "threshold_analysis.csv",
        "knn_grid_search.csv",
        "average_precision.csv",
        "figures/class_distribution.png",
        "figures/threshold_tradeoff.png",
        "figures/model_comparison.png",
        "figures/confusion_matrices.png",
        "figures/roc_curves.png",
        "figures/precision_recall_curves.png",
        "figures/knn_tuning.png",
        "figures/logistic_coefficients.png",
        "figures/system_architecture.png",
        "figures/streamlit_input_form.png",
        "figures/streamlit_prediction_result.png",
        "figures/local_reproducibility_check.png",
        "figures/code_pipeline_vscode_final.png",
        "figures/code_training_tuning_vscode_final.png",
        "figures/code_app_prediction_vscode_final.png",
    ]
    for relative in required:
        assert (ROOT / "results" / relative).exists(), relative


def test_average_precision_outputs_are_consistent(artifacts):
    _, metadata = artifacts
    table = pd.read_csv(ROOT / "results" / "average_precision.csv")
    assert set(table["model"]) == {"Logistic regression", "KNN"}
    assert table["average_precision"].between(0.0, 1.0).all()
    stored = metadata["average_precision"]
    for row in table.itertuples(index=False):
        assert row.average_precision == pytest.approx(stored[row.model], abs=1e-12)


def test_knn_grid_contains_every_configured_candidate():
    table = pd.read_csv(ROOT / "results" / "knn_grid_search.csv")
    assert set(table["param_model__n_neighbors"].astype(int)) == set(KNN_NEIGHBORS)
    assert set(table["param_model__weights"]) == set(KNN_WEIGHTS)
    assert len(table) == len(KNN_NEIGHBORS) * len(KNN_WEIGHTS)
