"""Rerun the project locally and print a compact reproducibility record.

This helper is intended for a human-readable terminal demonstration. It calls
the same training program used to generate the repository artifacts and then
runs the automated tests. It does not contain alternative model logic.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run_training() -> tuple[dict, float]:
    """Execute the real training pipeline and return its JSON summary."""
    environment = os.environ.copy()
    environment.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".mplconfig"))
    environment.setdefault("LOKY_MAX_CPU_COUNT", "1")

    started = perf_counter()
    completed = subprocess.run(
        [sys.executable, "src/train_models.py"],
        cwd=PROJECT_ROOT,
        env=environment,
        check=True,
        capture_output=True,
        text=True,
    )
    elapsed = perf_counter() - started
    return json.loads(completed.stdout), elapsed


def run_tests() -> tuple[str, float]:
    """Run the repository's automated checks and return pytest's final line."""
    started = perf_counter()
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    elapsed = perf_counter() - started
    final_line = completed.stdout.strip().splitlines()[-1]
    return final_line, elapsed


def main() -> None:
    print("=" * 72)
    print("LOCAL REPRODUCIBILITY CHECK — DIABETES RISK-PATTERN SCREENING")
    print("=" * 72)
    print("Command: .venv-run/bin/python scripts/run_local_evidence.py")
    print(f"Project: {PROJECT_ROOT}")
    print(f"Python:  {platform.python_version()}")
    print("\n[1/2] Retraining logistic regression and KNN from the local CSV ...")

    metadata, training_seconds = run_training()
    print(f"      Completed in {training_seconds:.1f} seconds")
    print(
        "      Dataset: "
        f"{metadata['full_dataset_rows']:,} full rows; "
        f"{metadata['train_rows']:,} train; {metadata['test_rows']:,} untouched test"
    )
    print(
        "      Selected model: "
        f"{metadata['selected_model']} at threshold {metadata['decision_threshold']:.2f}"
    )

    print("\n      Untouched test-set results")
    print("      Model                 Recall    F1     ROC-AUC    Avg precision")
    print("      " + "-" * 61)
    for result in metadata["test_results"]:
        print(
            f"      {result['model']:<21}"
            f"{result['recall']:>7.3f}  "
            f"{result['f1']:>6.3f}  "
            f"{result['roc_auc']:>8.3f}  "
            f"{result['average_precision']:>13.3f}"
        )

    print("\n[2/2] Running automated artifact and prediction checks ...")
    test_summary, test_seconds = run_tests()
    print(f"      {test_summary} ({test_seconds:.1f} seconds)")
    print("\nSaved model and figures were regenerated on this computer.")
    print("Educational prototype only — not a diagnosis or clinical device.")
    print("=" * 72)


if __name__ == "__main__":
    main()
