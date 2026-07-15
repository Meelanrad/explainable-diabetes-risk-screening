"""Run reproducible analysis, model comparison, evaluation, and chart creation."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    average_precision_score,
    auc,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_curve,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict, cross_validate, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from project_config import (
    ANALYSIS_SAMPLE_SIZE,
    DATA_FILE,
    FEATURES,
    FIGURES_DIR,
    FRIENDLY_NAMES,
    KNN_TUNING_SAMPLE_SIZE,
    KNN_NEIGHBORS,
    KNN_WEIGHTS,
    METADATA_FILE,
    MODEL_DIR,
    MODEL_FILE,
    RANDOM_SEED,
    RESULTS_DIR,
    SCREENING_RECALL_TARGET,
    SCREENING_RECALL_TARGET_DESCRIPTION,
    TARGET,
    TEST_SIZE,
)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.labelsize": 10,
        "figure.facecolor": "white",
        "axes.facecolor": "#F8FAFC",
        "axes.edgecolor": "#CBD5E1",
        "axes.grid": True,
        "grid.alpha": 0.25,
    }
)

NAVY = "#16324F"
TEAL = "#1F8A8A"
GOLD = "#E0A458"
RED = "#C8553D"
GREY = "#64748B"


@dataclass
class ModelResult:
    model: str
    threshold: float
    accuracy: float
    precision: float
    recall: float
    specificity: float
    f1: float
    roc_auc: float
    average_precision: float
    tn: int
    fp: int
    fn: int
    tp: int
    prediction_seconds: float


def ensure_dirs() -> None:
    for path in (MODEL_DIR, RESULTS_DIR, FIGURES_DIR):
        path.mkdir(parents=True, exist_ok=True)


def make_pipeline(model) -> Pipeline:
    preprocessing = ColumnTransformer(
        [("numeric", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), FEATURES)],
        remainder="drop",
        verbose_feature_names_out=False,
    )
    return Pipeline([("preprocessing", preprocessing), ("model", model)])


def stratified_sample(data: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    if len(data) <= n:
        return data.sample(frac=1, random_state=seed).reset_index(drop=True)
    sampled, _ = train_test_split(
        data,
        train_size=n,
        stratify=data[TARGET],
        random_state=seed,
    )
    return sampled.reset_index(drop=True)


def evaluate(name: str, y_true, probability, threshold: float, seconds: float) -> ModelResult:
    prediction = (np.asarray(probability) >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, prediction, labels=[0, 1]).ravel()
    specificity = tn / (tn + fp) if tn + fp else 0.0
    return ModelResult(
        model=name,
        threshold=float(threshold),
        accuracy=float(accuracy_score(y_true, prediction)),
        precision=float(precision_score(y_true, prediction, zero_division=0)),
        recall=float(recall_score(y_true, prediction, zero_division=0)),
        specificity=float(specificity),
        f1=float(f1_score(y_true, prediction, zero_division=0)),
        roc_auc=float(roc_auc_score(y_true, probability)),
        average_precision=float(average_precision_score(y_true, probability)),
        tn=int(tn),
        fp=int(fp),
        fn=int(fn),
        tp=int(tp),
        prediction_seconds=float(seconds),
    )


def choose_threshold(y_true, probability, recall_target: float) -> tuple[float, pd.DataFrame]:
    rows = []
    for threshold in np.arange(0.05, 0.951, 0.01):
        pred = (probability >= threshold).astype(int)
        rows.append(
            {
                "threshold": round(float(threshold), 2),
                "precision": precision_score(y_true, pred, zero_division=0),
                "recall": recall_score(y_true, pred, zero_division=0),
                "f1": f1_score(y_true, pred, zero_division=0),
            }
        )
    table = pd.DataFrame(rows)
    eligible = table[table["recall"] >= recall_target]
    selected = eligible.sort_values(["f1", "precision"], ascending=False).iloc[0] if not eligible.empty else table.sort_values("recall", ascending=False).iloc[0]
    return float(selected["threshold"]), table


def save_figure(name: str) -> None:
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / name, dpi=300, bbox_inches="tight")
    plt.close()


def plot_data_overview(data: pd.DataFrame) -> None:
    counts = data[TARGET].value_counts().sort_index()
    labels = ["No reported diabetes", "Prediabetes/diabetes"]
    plt.figure(figsize=(7.2, 4.2))
    bars = plt.bar(labels, counts.values, color=[NAVY, TEAL], width=0.58)
    plt.ylabel("Number of respondents")
    plt.title("Class distribution in the full CDC/BRFSS dataset")
    for bar, value in zip(bars, counts.values):
        plt.text(bar.get_x() + bar.get_width() / 2, value + 3000, f"{value:,}\n({value/len(data):.1%})", ha="center", va="bottom")
    plt.ylim(0, max(counts.values) * 1.18)
    save_figure("class_distribution.png")

    correlations = data[FEATURES + [TARGET]].corr(method="spearman")[TARGET].drop(TARGET).sort_values()
    colors = [RED if value < 0 else TEAL for value in correlations]
    plt.figure(figsize=(8.2, 6.8))
    plt.barh([FRIENDLY_NAMES[x] for x in correlations.index], correlations.values, color=colors)
    plt.axvline(0, color="#334155", linewidth=0.8)
    plt.xlabel("Spearman association with reported diabetes status")
    plt.title("Unadjusted feature–target associations")
    save_figure("feature_target_association.png")


def plot_thresholds(table: pd.DataFrame, selected: float) -> None:
    plt.figure(figsize=(7.4, 4.5))
    for column, color in [("precision", NAVY), ("recall", RED), ("f1", TEAL)]:
        plt.plot(table["threshold"], table[column], label=column.title(), color=color, linewidth=2)
    plt.axvline(selected, color=GOLD, linestyle="--", linewidth=2, label=f"Selected threshold = {selected:.2f}")
    plt.xlabel("Decision threshold")
    plt.ylabel("Score")
    plt.ylim(0, 1.02)
    plt.title("Logistic-regression threshold trade-off (training data only)")
    plt.legend(frameon=False)
    save_figure("threshold_tradeoff.png")


def plot_knn_tuning(results: pd.DataFrame) -> None:
    plt.figure(figsize=(7.4, 4.5))
    for weights, group in results.groupby("param_model__weights"):
        group = group.sort_values("param_model__n_neighbors")
        plt.plot(
            group["param_model__n_neighbors"].astype(int),
            group["mean_test_score"],
            marker="o",
            linewidth=2,
            label=f"Weights: {weights}",
        )
    plt.xlabel("Number of neighbours (K)")
    plt.ylabel("Mean cross-validated recall")
    plt.title("KNN hyperparameter selection on the training subset")
    plt.xticks(sorted(results["param_model__n_neighbors"].astype(int).unique()))
    plt.legend(frameon=False)
    save_figure("knn_tuning.png")


def plot_evaluation(results: list[ModelResult], y_test, probabilities: dict[str, np.ndarray]) -> None:
    table = pd.DataFrame([asdict(item) for item in results])
    metrics = ["accuracy", "precision", "recall", "specificity", "f1", "roc_auc", "average_precision"]
    plotted = table.set_index("model")[metrics].T
    plotted.index = ["Accuracy", "Precision", "Recall", "Specificity", "F1", "ROC-AUC", "Avg. precision"]
    ax = plotted.plot(kind="bar", figsize=(10, 5.2), color=[NAVY, TEAL, GOLD])
    ax.set_ylim(0, 1.03)
    ax.set_ylabel("Score")
    ax.set_title("Untouched test-set model comparison")
    ax.legend(title="", bbox_to_anchor=(1.02, 1), loc="upper left", frameon=False)
    plt.xticks(rotation=18, ha="right")
    save_figure("model_comparison.png")

    fig, axes = plt.subplots(1, len(results), figsize=(12, 3.7))
    for ax, result in zip(axes, results):
        cm = np.array([[result.tn, result.fp], [result.fn, result.tp]])
        ConfusionMatrixDisplay(cm, display_labels=["No", "Yes"]).plot(
            ax=ax, cmap="Blues", colorbar=False, values_format="d"
        )
        ax.set_title(result.model)
        ax.grid(False)
    fig.suptitle("Confusion matrices on the untouched test set", y=1.03, fontsize=13)
    save_figure("confusion_matrices.png")

    plt.figure(figsize=(7.2, 5))
    for name, probability in probabilities.items():
        fpr, tpr, _ = roc_curve(y_test, probability)
        plt.plot(fpr, tpr, linewidth=2, label=f"{name} (AUC {auc(fpr, tpr):.3f})")
    plt.plot([0, 1], [0, 1], linestyle="--", color=GREY, label="Chance")
    plt.xlabel("False-positive rate")
    plt.ylabel("True-positive rate (recall)")
    plt.title("Receiver operating characteristic curves")
    plt.legend(frameon=False, loc="lower right")
    save_figure("roc_curves.png")

    average_precision_rows = []
    positive_rate = float(np.mean(y_test))
    plt.figure(figsize=(7.2, 5))
    for name, probability in probabilities.items():
        precision, recall, _ = precision_recall_curve(y_test, probability)
        average_precision = float(average_precision_score(y_test, probability))
        average_precision_rows.append({"model": name, "average_precision": average_precision})
        plt.plot(recall, precision, linewidth=2, label=f"{name} (AP {average_precision:.3f})")
    plt.axhline(positive_rate, linestyle="--", color=GREY, label=f"Positive prevalence ({positive_rate:.3f})")
    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title("Precision–recall curves on the untouched test set")
    plt.xlim(0, 1.01)
    plt.ylim(0, 1.01)
    plt.legend(frameon=False, loc="upper right")
    save_figure("precision_recall_curves.png")
    pd.DataFrame(average_precision_rows).to_csv(RESULTS_DIR / "average_precision.csv", index=False)


def plot_coefficients(pipeline: Pipeline) -> pd.DataFrame:
    coefficients = pipeline.named_steps["model"].coef_[0]
    table = pd.DataFrame({"feature": FEATURES, "coefficient": coefficients})
    table["absolute"] = table["coefficient"].abs()
    shown = table.nlargest(12, "absolute").sort_values("coefficient")
    plt.figure(figsize=(8, 5.8))
    plt.barh([FRIENDLY_NAMES[x] for x in shown["feature"]], shown["coefficient"], color=[RED if x < 0 else TEAL for x in shown["coefficient"]])
    plt.axvline(0, color="#334155", linewidth=0.8)
    plt.xlabel("Standardized logistic-regression coefficient")
    plt.title("Largest model coefficients (direction, not causation)")
    save_figure("logistic_coefficients.png")
    return table.sort_values("absolute", ascending=False).drop(columns="absolute")


def plot_architecture() -> None:
    fig, ax = plt.subplots(figsize=(13.4, 5.7))
    ax.set_xlim(0, 13.4)
    ax.set_ylim(0, 5.7)
    ax.axis("off")

    def add_path(y: float, labels: list[str], colors: list[str]) -> None:
        xs = [0.35, 3.0, 5.65, 8.3, 10.95]
        width, height = 2.05, 0.95
        for index, (x, label, color) in enumerate(zip(xs, labels, colors)):
            ax.add_patch(
                plt.Rectangle((x, y), width, height, facecolor=color, edgecolor="none", alpha=0.97)
            )
            ax.text(
                x + width / 2,
                y + height / 2,
                label,
                color="white",
                ha="center",
                va="center",
                fontsize=9.2,
                fontweight="bold",
            )
            if index < len(labels) - 1:
                ax.annotate(
                    "",
                    xy=(xs[index + 1] - 0.12, y + height / 2),
                    xytext=(x + width + 0.12, y + height / 2),
                    arrowprops=dict(arrowstyle="->", color=GOLD, lw=2.0),
                )

    training_labels = [
        "CDC/BRFSS\ndataset",
        "Validation, split\nand preprocessing",
        "Logistic regression\nand KNN training",
        "Training-only evaluation\nand model selection",
        "Saved model\nartefact",
    ]
    inference_labels = [
        "New questionnaire\ninput",
        "Saved preprocessing\nand model",
        "Probability\nscore",
        "Locked threshold\nrule",
        "Risk-pattern message\nand explanation",
    ]
    add_path(3.55, training_labels, [NAVY, NAVY, TEAL, NAVY, TEAL])
    add_path(1.05, inference_labels, [NAVY, TEAL, NAVY, NAVY, TEAL])
    ax.text(0.35, 5.08, "Model-based diabetes survey-pattern classifier", fontsize=15, fontweight="bold", color=NAVY)
    ax.text(0.35, 4.67, "TRAINING PATH", color=TEAL, fontsize=10.5, fontweight="bold")
    ax.text(0.35, 2.17, "INFERENCE PATH (STREAMLIT USES THE SAVED ARTEFACT)", color=TEAL, fontsize=10.5, fontweight="bold")
    ax.annotate(
        "selected artefact",
        xy=(11.98, 2.15),
        xytext=(11.98, 3.48),
        ha="center",
        va="center",
        fontsize=8.5,
        color=GREY,
        arrowprops=dict(arrowstyle="->", color=GREY, lw=1.5, linestyle="--"),
    )
    save_figure("system_architecture.png")


def main() -> None:
    ensure_dirs()
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Run src/fetch_data.py first; missing {DATA_FILE}")

    full = pd.read_csv(DATA_FILE)
    full = full[FEATURES + [TARGET]]
    plot_data_overview(full)
    plot_architecture()

    summary = {
        "full_rows": int(len(full)),
        "columns": int(full.shape[1]),
        "predictors": len(FEATURES),
        "missing_values": int(full.isna().sum().sum()),
        "duplicate_rows": int(full.duplicated().sum()),
        "positive_count": int(full[TARGET].sum()),
        "positive_rate": float(full[TARGET].mean()),
    }
    (RESULTS_DIR / "dataset_summary.json").write_text(json.dumps(summary, indent=2))

    sample = stratified_sample(full, ANALYSIS_SAMPLE_SIZE, RANDOM_SEED)
    sample.to_csv(DATA_FILE.parent / "analysis_sample_60000.csv", index=False)
    X = sample[FEATURES]
    y = sample[TARGET].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        stratify=y,
        random_state=RANDOM_SEED,
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    logistic = make_pipeline(LogisticRegression(max_iter=2000, solver="liblinear", random_state=RANDOM_SEED))
    cv_scores = cross_validate(
        logistic,
        X_train,
        y_train,
        cv=cv,
        scoring=["accuracy", "precision", "recall", "f1", "roc_auc"],
        n_jobs=1,
    )
    cv_table = pd.DataFrame(cv_scores)
    cv_table.to_csv(RESULTS_DIR / "logistic_cross_validation.csv", index=False)

    oof_probability = cross_val_predict(logistic, X_train, y_train, cv=cv, method="predict_proba", n_jobs=1)[:, 1]
    screening_threshold, threshold_table = choose_threshold(y_train.to_numpy(), oof_probability, SCREENING_RECALL_TARGET)
    threshold_table.to_csv(RESULTS_DIR / "threshold_analysis.csv", index=False)
    plot_thresholds(threshold_table, screening_threshold)

    logistic.fit(X_train, y_train)
    start = time.perf_counter()
    logistic_probability = logistic.predict_proba(X_test)[:, 1]
    logistic_seconds = time.perf_counter() - start
    logistic_default = evaluate("Logistic (0.50)", y_test, logistic_probability, 0.50, logistic_seconds)
    logistic_screening = evaluate(f"Logistic ({screening_threshold:.2f})", y_test, logistic_probability, screening_threshold, logistic_seconds)

    tuning_frame = stratified_sample(pd.concat([X_train, y_train], axis=1), KNN_TUNING_SAMPLE_SIZE, RANDOM_SEED + 1)
    knn = make_pipeline(KNeighborsClassifier())
    # KNN tuning is restricted to a training-only subset. Its final test result
    # uses the classifier's default 0.50 probability decision rule; the test set
    # is not used to choose K, weighting, or a KNN-specific threshold.
    grid = GridSearchCV(
        knn,
        param_grid={"model__n_neighbors": KNN_NEIGHBORS, "model__weights": KNN_WEIGHTS},
        scoring="recall",
        cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=RANDOM_SEED),
        n_jobs=1,
        return_train_score=False,
    )
    grid.fit(tuning_frame[FEATURES], tuning_frame[TARGET].astype(int))
    grid_results = pd.DataFrame(grid.cv_results_)
    grid_results.to_csv(RESULTS_DIR / "knn_grid_search.csv", index=False)
    plot_knn_tuning(grid_results)

    best_knn = clone(grid.best_estimator_)
    best_knn.fit(X_train, y_train)
    start = time.perf_counter()
    knn_probability = best_knn.predict_proba(X_test)[:, 1]
    knn_seconds = time.perf_counter() - start
    knn_result = evaluate(f"KNN (K={grid.best_params_['model__n_neighbors']})", y_test, knn_probability, 0.50, knn_seconds)

    results = [logistic_default, logistic_screening, knn_result]
    pd.DataFrame([asdict(item) for item in results]).to_csv(RESULTS_DIR / "model_comparison.csv", index=False)
    plot_evaluation(
        results,
        y_test,
        {"Logistic regression": logistic_probability, "KNN": knn_probability},
    )
    coefficient_table = plot_coefficients(logistic)
    coefficient_table.to_csv(RESULTS_DIR / "logistic_coefficients.csv", index=False)

    joblib.dump(logistic, MODEL_FILE)
    metadata = {
        "selected_model": "LogisticRegression",
        "decision_threshold": screening_threshold,
        "feature_order": FEATURES,
        "random_seed": RANDOM_SEED,
        "full_dataset_rows": int(len(full)),
        "analysis_sample_rows": int(len(sample)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "positive_rate_analysis_sample": float(y.mean()),
        "selection_reason": "Course-aligned, interpretable baseline with a training-only threshold selected to prioritize recall.",
        "threshold_selection": {
            "recall_target": SCREENING_RECALL_TARGET,
            "recall_target_interpretation": SCREENING_RECALL_TARGET_DESCRIPTION,
            "method": "Five-fold out-of-fold logistic-regression probabilities from training data only.",
        },
        "knn_decision_rule": "Course-aligned comparator evaluated at the default 0.50 rule; no KNN threshold was tuned on the test set.",
        "best_knn_parameters": grid.best_params_,
        "average_precision": {
            "Logistic regression": float(average_precision_score(y_test, logistic_probability)),
            "KNN": float(average_precision_score(y_test, knn_probability)),
        },
        "logistic_cv_mean": {column: float(cv_table[column].mean()) for column in cv_table if column.startswith("test_")},
        "test_results": [asdict(item) for item in results],
    }
    METADATA_FILE.write_text(json.dumps(metadata, indent=2))

    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
