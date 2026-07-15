"""Streamlit interface for the saved educational diabetes screening model."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

from src.project_config import FRIENDLY_NAMES

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "diabetes_screening_pipeline.joblib"
METADATA_PATH = ROOT / "models" / "model_metadata.json"

st.set_page_config(page_title="Diabetes Risk Pattern Screening", page_icon="🩺", layout="wide")

st.markdown(
    """
    <style>
    .main {background-color: #f8fafc;}
    .result-card {padding: 1.2rem; border-radius: 0.8rem; background: #eef6f6; border-left: 6px solid #1f8a8a;}
    .warning-card {padding: 1.2rem; border-radius: 0.8rem; background: #fff4ec; border-left: 6px solid #c8553d;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def load_artifacts():
    return joblib.load(MODEL_PATH), json.loads(METADATA_PATH.read_text())


def yes_no(label: str, help_text: str | None = None) -> int:
    return int(st.selectbox(label, ["No", "Yes"], help=help_text) == "Yes")


st.title("Explainable Diabetes Risk-Pattern Screening")
st.caption("A course project using CDC/BRFSS lifestyle and general-health indicators")
st.info("This educational prototype recognizes patterns associated with reported diabetes status. It does not diagnose diabetes or predict whether a person will develop diabetes in the future.")

if not MODEL_PATH.exists() or not METADATA_PATH.exists():
    st.error("Model artifacts are missing. Run `python src/train_models.py` first.")
    st.stop()

model, metadata = load_artifacts()

with st.form("screening_form"):
    st.subheader("Enter the respondent profile")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("**Clinical history**")
        high_bp = yes_no("High blood pressure")
        high_chol = yes_no("High cholesterol")
        chol_check = yes_no("Cholesterol checked in the past 5 years")
        bmi = st.number_input("BMI", min_value=10.0, max_value=100.0, value=27.0, step=0.1)
        stroke = yes_no("History of stroke")
        heart = yes_no("Heart disease or heart attack")
        diff_walk = yes_no("Serious difficulty walking")
    with col2:
        st.markdown("**Lifestyle and access**")
        smoker = yes_no("Smoked at least 100 cigarettes in lifetime")
        activity = yes_no("Physical activity in the past 30 days")
        fruits = yes_no("Consumes fruit daily")
        veggies = yes_no("Consumes vegetables daily")
        alcohol = yes_no("Heavy alcohol consumption")
        healthcare = yes_no("Has healthcare coverage")
        cost = yes_no("Could not see a doctor because of cost")
    with col3:
        st.markdown("**General and demographic profile**")
        gen_health_label = st.selectbox("General health", ["Excellent", "Very good", "Good", "Fair", "Poor"], index=2)
        gen_health = ["Excellent", "Very good", "Good", "Fair", "Poor"].index(gen_health_label) + 1
        ment_health = st.slider("Poor mental-health days (past 30)", 0, 30, 0)
        phys_health = st.slider("Poor physical-health days (past 30)", 0, 30, 0)
        sex_label = st.selectbox("Sex code used by the dataset", ["Female", "Male"])
        sex = int(sex_label == "Male")
        age_options = ["18–24", "25–29", "30–34", "35–39", "40–44", "45–49", "50–54", "55–59", "60–64", "65–69", "70–74", "75–79", "80+"]
        age = age_options.index(st.selectbox("Age group", age_options, index=6)) + 1
        education_options = ["Never/kindergarten", "Grades 1–8", "Grades 9–11", "High-school graduate", "Some college", "College graduate"]
        education = education_options.index(st.selectbox("Education", education_options, index=4)) + 1
        income_options = ["< $10k", "$10k–<15k", "$15k–<20k", "$20k–<25k", "$25k–<35k", "$35k–<50k", "$50k–<75k", "$75k+"]
        income = income_options.index(st.selectbox("Annual household income", income_options, index=5)) + 1

    submitted = st.form_submit_button("Evaluate risk pattern", use_container_width=True)

if submitted:
    row = pd.DataFrame(
        [{
            "HighBP": high_bp, "HighChol": high_chol, "CholCheck": chol_check, "BMI": bmi,
            "Smoker": smoker, "Stroke": stroke, "HeartDiseaseorAttack": heart, "PhysActivity": activity,
            "Fruits": fruits, "Veggies": veggies, "HvyAlcoholConsump": alcohol, "AnyHealthcare": healthcare,
            "NoDocbcCost": cost, "GenHlth": gen_health, "MentHlth": ment_health, "PhysHlth": phys_health,
            "DiffWalk": diff_walk, "Sex": sex, "Age": age, "Education": education, "Income": income,
        }]
    )
    probability = float(model.predict_proba(row)[0, 1])
    threshold = float(metadata["decision_threshold"])
    elevated = probability >= threshold

    if elevated:
        st.markdown(f'<div class="warning-card"><h3>Elevated diabetes-associated pattern</h3><p>Model score: <strong>{probability:.1%}</strong> (screening threshold {threshold:.0%})</p></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="result-card"><h3>No elevated diabetes-associated pattern detected</h3><p>Model score: <strong>{probability:.1%}</strong> (screening threshold {threshold:.0%})</p></div>', unsafe_allow_html=True)

    transformed = model.named_steps["preprocessing"].transform(row)[0]
    coefficients = model.named_steps["model"].coef_[0]
    contributions = pd.Series(transformed * coefficients, index=metadata["feature_order"]).sort_values(key=np.abs, ascending=False).head(5)
    st.subheader("Largest contributions to the model’s log-odds score")
    st.caption(
        "Positive contributions increase the model’s estimated log-odds for the positive "
        "survey-status class; negative contributions reduce it. These are model associations, "
        "not causal effects."
    )
    for feature, value in contributions.items():
        st.write(f"• **{FRIENDLY_NAMES[feature]}:** {value:+.3f}")

    st.warning("Do not use this result to make medical decisions. Diabetes assessment requires appropriate clinical testing and professional interpretation.")
