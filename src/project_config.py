from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"
RESULTS_DIR = ROOT / "results"
FIGURES_DIR = RESULTS_DIR / "figures"

DATA_FILE = DATA_DIR / "cdc_diabetes_health_indicators.csv"
MODEL_FILE = MODEL_DIR / "diabetes_screening_pipeline.joblib"
METADATA_FILE = MODEL_DIR / "model_metadata.json"

TARGET = "Diabetes_binary"
RANDOM_SEED = 42
ANALYSIS_SAMPLE_SIZE = 60_000
TEST_SIZE = 0.20
KNN_TUNING_SAMPLE_SIZE = 12_000
SCREENING_RECALL_TARGET = 0.75
SCREENING_RECALL_TARGET_DESCRIPTION = (
    "An educational design objective used to demonstrate threshold-dependent "
    "screening trade-offs; it is not a clinically validated operating requirement."
)
KNN_NEIGHBORS = [3, 5, 7, 9, 11, 15, 21, 31]
KNN_WEIGHTS = ["uniform", "distance"]

FEATURES = [
    "HighBP",
    "HighChol",
    "CholCheck",
    "BMI",
    "Smoker",
    "Stroke",
    "HeartDiseaseorAttack",
    "PhysActivity",
    "Fruits",
    "Veggies",
    "HvyAlcoholConsump",
    "AnyHealthcare",
    "NoDocbcCost",
    "GenHlth",
    "MentHlth",
    "PhysHlth",
    "DiffWalk",
    "Sex",
    "Age",
    "Education",
    "Income",
]

FRIENDLY_NAMES = {
    "HighBP": "High blood pressure",
    "HighChol": "High cholesterol",
    "CholCheck": "Cholesterol checked in past 5 years",
    "BMI": "Body mass index (BMI)",
    "Smoker": "Smoked at least 100 cigarettes",
    "Stroke": "History of stroke",
    "HeartDiseaseorAttack": "Heart disease or heart attack",
    "PhysActivity": "Physical activity in past 30 days",
    "Fruits": "Consumes fruit daily",
    "Veggies": "Consumes vegetables daily",
    "HvyAlcoholConsump": "Heavy alcohol consumption",
    "AnyHealthcare": "Has healthcare coverage",
    "NoDocbcCost": "Could not see doctor because of cost",
    "GenHlth": "General health rating",
    "MentHlth": "Poor mental-health days",
    "PhysHlth": "Poor physical-health days",
    "DiffWalk": "Serious difficulty walking",
    "Sex": "Sex code",
    "Age": "Age category",
    "Education": "Education category",
    "Income": "Income category",
}
