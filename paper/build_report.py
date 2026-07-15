from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
PAPER_DIR = ROOT / "paper"
FIGURES = ROOT / "results" / "figures"
METADATA = json.loads((ROOT / "models" / "model_metadata.json").read_text())
OUTPUT = PAPER_DIR / "Explainable_Diabetes_Risk_Screening_Mehrdad_Babak_Rad.docx"

NAVY = "16324F"
TEAL = "1F8A8A"
PALE_TEAL = "E8F4F4"
PALE_BLUE = "EEF3F8"
GOLD = "E0A458"
PALE_GOLD = "FFF4E5"
RED = "C8553D"
GREY = "64748B"


def shade(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=90, start=100, bottom=90, end=100) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run("Page ")
    run.font.size = Pt(9)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for node in (begin, instr, separate, text, end):
        run._r.append(node)


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def keep_with_next(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    keep = OxmlElement("w:keepNext")
    p_pr.append(keep)


def add_text_with_citations(paragraph, text: str, bold: bool = False, italic: bool = False) -> None:
    parts = re.split(r"(\{\{[0-9,\-]+\}\})", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("{{") and part.endswith("}}"):
            run = paragraph.add_run(part[2:-2])
            run.font.superscript = True
            run.font.size = Pt(8)
        else:
            run = paragraph.add_run(part)
            run.bold = bold
            run.italic = italic


def add_paragraph(doc, text: str, *, style=None, align=None, space_after=5, first_indent=True):
    p = doc.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    add_text_with_citations(p, text)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if first_indent and style is None:
        p.paragraph_format.first_line_indent = Cm(0.5)
    return p


def add_heading(doc, text: str, level=1):
    p = doc.add_paragraph(text, style=f"Heading {level}")
    keep_with_next(p)
    return p


def add_bullets(doc, items, level=0):
    for item in items:
        p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
        add_text_with_citations(p, item)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.08


def add_figure(doc, path: Path, caption: str, width: float):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Inches(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(5)
    run = cap.add_run(caption)
    run.italic = True
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor.from_string(GREY)
    return cap


def add_table(doc, headers, rows, widths=None, font_size=8.5):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False
    header = table.rows[0]
    set_repeat_table_header(header)
    for i, value in enumerate(headers):
        cell = header.cells[i]
        shade(cell, NAVY)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_margins(cell)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(str(value))
        r.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)
        r.font.size = Pt(font_size)
        if widths:
            cell.width = Inches(widths[i])
    for row_index, row_values in enumerate(rows):
        cells = table.add_row().cells
        for i, value in enumerate(row_values):
            cell = cells[i]
            set_cell_margins(cell)
            if row_index % 2:
                shade(cell, "F5F7FA")
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(value))
            r.font.size = Pt(font_size)
            if widths:
                cell.width = Inches(widths[i])
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def add_table_caption(doc, text: str):
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(5)
    run = cap.add_run(text)
    run.italic = True
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor.from_string(GREY)
    return cap


def add_code_listing(doc, code: str, caption: str):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False
    cell = table.cell(0, 0)
    shade(cell, "F3F4F6")
    set_cell_margins(cell, top=90, start=120, bottom=90, end=120)
    cell.width = Inches(6.85)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(code.strip())
    r.font.name = "Courier New"
    r._element.rPr.rFonts.set(qn("w:ascii"), "Courier New")
    r._element.rPr.rFonts.set(qn("w:hAnsi"), "Courier New")
    r.font.size = Pt(7.2)
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(5)
    rr = cap.add_run(caption)
    rr.italic = True
    rr.font.size = Pt(8.3)
    rr.font.color.rgb = RGBColor.from_string(GREY)
    return cap


def add_callout(doc, title: str, text: str, fill=PALE_TEAL, accent=TEAL):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    shade(cell, fill)
    set_cell_margins(cell, top=130, start=160, bottom=130, end=160)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(title)
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(accent)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = 1.08
    add_text_with_citations(p2, text)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def page_break(doc):
    doc.add_page_break()


doc = Document()
section = doc.sections[0]
section.top_margin = Cm(1.6)
section.bottom_margin = Cm(1.55)
section.left_margin = Cm(1.8)
section.right_margin = Cm(1.8)
section.header_distance = Cm(0.65)
section.footer_distance = Cm(0.65)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Arial"
normal.font.size = Pt(11)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
normal.paragraph_format.line_spacing = 1.15
normal.paragraph_format.space_after = Pt(5)

for style_name in ("List Bullet", "List Bullet 2"):
    styles[style_name].font.name = "Arial"
    styles[style_name].font.size = Pt(10.2)

for name, size, color in (("Title", 20, NAVY), ("Heading 1", 15, NAVY), ("Heading 2", 12, TEAL), ("Heading 3", 11, NAVY)):
    style = styles[name]
    style.font.name = "Arial"
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor.from_string(color)
    style.paragraph_format.space_before = Pt(5)
    style.paragraph_format.space_after = Pt(4)

header = section.header.paragraphs[0]
header.text = "DIGITAL HEALTH DATA ANALYTICS & AI  |  INDIVIDUAL PROJECT REPORT"
header.alignment = WD_ALIGN_PARAGRAPH.LEFT
header.runs[0].font.size = Pt(8)
header.runs[0].font.bold = True
header.runs[0].font.color.rgb = RGBColor.from_string(GREY)
add_page_number(section.footer.paragraphs[0])

# PAGE 1 — title and introduction
title = doc.add_paragraph(style="Title")
title.alignment = WD_ALIGN_PARAGRAPH.LEFT
title.paragraph_format.space_before = Pt(4)
title.paragraph_format.space_after = Pt(2)
title.add_run("Explainable Diabetes Risk Screening from Lifestyle and Health Indicators")
subtitle = doc.add_paragraph()
subtitle.paragraph_format.space_after = Pt(8)
r = subtitle.add_run("A comparison of logistic regression and K-nearest neighbours")
r.bold = True
r.font.size = Pt(13)
r.font.color.rgb = RGBColor.from_string(TEAL)

info = doc.add_table(rows=2, cols=3)
info.alignment = WD_TABLE_ALIGNMENT.LEFT
info.autofit = False
for cell in info.rows[0].cells:
    shade(cell, NAVY)
for idx, value in enumerate(["Author", "Student ID", "Submission date"]):
    p = info.rows[0].cells[idx].paragraphs[0]
    rr = p.add_run(value)
    rr.bold = True
    rr.font.color.rgb = RGBColor(255, 255, 255)
    rr.font.size = Pt(8.5)
for idx, value in enumerate(["Mehrdad Babak Rad", "[INSERT STUDENT ID]", "16 July 2026"]):
    shade(info.rows[1].cells[idx], PALE_BLUE)
    p = info.rows[1].cells[idx].paragraphs[0]
    rr = p.add_run(value)
    rr.font.size = Pt(9)
for row in info.rows:
    for cell in row.cells:
        set_cell_margins(cell)
doc.add_paragraph().paragraph_format.space_after = Pt(0)

add_heading(doc, "1. Introduction", 1)
add_heading(doc, "1.1 Big data", 2)
add_paragraph(doc, "Big data is not defined only by file size. It describes data environments in which scale, speed, heterogeneity and analytical complexity exceed the comfortable limits of traditional processing. Gandomi and Haider group these characteristics around volume, velocity and variety, while also discussing veracity and value as practical concerns.{{1}} In digital health, these dimensions appear in electronic records, surveys, imaging, laboratory systems, wearable sensors and patient-generated data. The useful output is therefore not the stored data itself, but trustworthy information produced through a controlled analytical process.")
add_paragraph(doc, "The project dataset illustrates several of these dimensions. It contains 253,680 survey records and 21 predictors in one tabular file: moderate by contemporary industry standards, but large enough that repeated cross-validation and distance-based learning have real computational consequences. Its variables combine binary history items, ordinal categories and continuous-like counts. This variety also creates semantic risk: a code such as Age=7 or GenHlth=4 is meaningful only when its data dictionary is retained.")
add_callout(doc, "Project question", "How effectively can routinely collected lifestyle and general-health indicators classify adults with a reported diabetes status using logistic regression and K-nearest neighbours, and which model provides the best balance of recall, F1-score, ROC-AUC and interpretability?")

# PAGE 2 — architecture
page_break(doc)
add_heading(doc, "1.2 Big-data architecture", 2)
add_paragraph(doc, "A big-data architecture converts sources into usable analytical outputs through identifiable layers. Pääkkönen and Pakkala describe a reference architecture spanning data sources, extraction, loading, processing, analysis, visualisation and management.{{2}} The categories are useful even when the implementation runs on one laptop: architecture is a separation of responsibilities, not a claim that every project needs a distributed cluster.")
add_paragraph(doc, "In this implementation, the UCI repository is the source layer; the validated CSV is the ingestion and storage layer; pandas and scikit-learn pipelines form the processing and analytics layer; PNG charts, CSV result tables and the Streamlit interface form the consumption layer. Reproducibility controls—including a fixed seed, explicit feature order, stored metadata and version-pinned dependencies—cross all layers. A future production architecture could replace the local CSV with governed storage and scheduled pipelines without changing the model’s conceptual role.")
add_heading(doc, "1.3 Data analytics as a bridge", 2)
add_paragraph(doc, "Data analytics includes descriptive, diagnostic, predictive and prescriptive uses. Recommendation systems illustrate how large behavioural datasets become operational decisions: Amazon’s item-to-item method precomputes product similarities for responsive recommendations,{{3}} while YouTube’s architecture combined candidate generation and ranking around large-scale user activity.{{4}} These examples are not medical models, but they demonstrate a general design principle: data preparation, an algorithm and an output must be connected by an architecture that matches the decision context.")
add_paragraph(doc, "For the present study, descriptive analytics establishes class balance and feature distributions; predictive analytics compares two supervised classifiers; and explanatory analytics inspects standardized logistic coefficients. No prescriptive medical advice is generated. This boundary matters because the target is self-reported status rather than a laboratory-confirmed diagnosis, and the cross-sectional data contain no future follow-up.")
add_bullets(doc, [
    "Descriptive layer: dataset dimensions, class distribution, missingness and associations.",
    "Predictive layer: logistic regression and KNN trained on labelled records.",
    "Evaluation layer: confusion matrix, accuracy, precision, recall, specificity, F1 and ROC-AUC.",
    "Delivery layer: a saved pipeline and interface that returns a risk-pattern result with a disclaimer.",
])

# PAGE 3 — digital health + motivation
page_break(doc)
add_heading(doc, "1.4 Digital health, analytics and artificial intelligence", 2)
add_paragraph(doc, "Digital health supplies the sociotechnical setting in which health data are captured and used. Data analytics turns those data into summaries or predictions, while artificial intelligence and machine learning provide methods that can learn relationships from examples. Chen and Decary argue that health leaders need to understand AI’s capabilities, implementation requirements and limits rather than treating it as an autonomous solution.{{5}} Consequently, this project evaluates the complete pipeline and its intended use, not only one accuracy number.")
add_paragraph(doc, "Health data also introduce privacy, equity and economic questions. Bodas-Sagi and Labeaga describe opportunities from large health datasets together with risks involving governance, security and unequal benefit.{{6}} A technically functional classifier can still be inappropriate if labels are weak, access barriers are encoded as predictors, or errors fall disproportionately on groups not represented in the development data. This report therefore treats the output as educational risk-pattern screening and separates implemented functionality from any future clinical system.")
add_heading(doc, "2. Motivation scenario", 1)
add_paragraph(doc, "Type 2 diabetes may remain unrecognized, and risk-factor assessment can help decide who should receive established clinical testing. The American Diabetes Association recommends risk assessment or validated calculators for asymptomatic adults, but diagnosis requires A1C or plasma-glucose criteria and, without unequivocal hyperglycaemia, confirmation.{{7}} A low-cost digital prototype could use information already present in a health questionnaire to flag a diabetes-associated pattern and encourage appropriate follow-up. It must not tell a user that diabetes is present or predict when it will develop.")
add_paragraph(doc, "The scenario is a public-health or educational intake setting. A respondent enters 21 indicators covering blood pressure, cholesterol, BMI, activity, general health, age, education, income and access to care. A trained model returns either “elevated diabetes-associated pattern” or “no elevated pattern detected,” together with a model score and the strongest contributors. Because a missed positive-status record can create false reassurance, recall is prioritized while specificity and precision remain visible.")
add_callout(doc, "Outcome definition", "The model predicts the dataset label—0 for no reported diabetes and 1 for reported prediabetes or diabetes. It does not observe future disease development, laboratory values or treatment outcomes.", fill=PALE_GOLD, accent=RED)

# PAGE 4 — solution architecture
page_break(doc)
add_heading(doc, "3. Proposed solution and algorithms", 1)
add_heading(doc, "3.1 Model-based system", 2)
add_paragraph(doc, "The solution follows the course’s model-based prediction pattern: labelled training data are processed by learning algorithms to produce trained models; new input data are then passed to the saved model to generate output. Figure 1 shows the implemented components. Table 1 maps the implementation to the alternatives in the course diagram. An MCP agent is not claimed because no LLM orchestrates tools in this project; adding an unimplemented agent would weaken reproducibility rather than strengthen the classification solution.")
add_table(doc,
    ["Course component", "Used", "Evidence in this project"],
    [
        ["Supervised model", "Yes", "Logistic regression and KNN trained from labelled records"],
        ["Analytics pipeline", "Yes", "Validation, sampling, preprocessing, tuning and evaluation"],
        ["Prediction interface", "Yes", "Saved logistic pipeline loaded by Streamlit"],
        ["Plain LLM API", "No", "No generated medical output or external AI service"],
        ["MCP agent workflow", "No", "Not needed for the implemented model-based prediction task"],
    ], widths=[1.65, .65, 4.5], font_size=7.7)
add_table_caption(doc, "Table 1. Coverage of the model, pipeline, interface and optional LLM/MCP components.")
add_figure(doc, FIGURES / "system_architecture.png", "Figure 1. Implemented model-based architecture and data flow.", 5.65)
add_heading(doc, "3.2 Data flow", 2)
add_bullets(doc, [
    "Acquire the official UCI version of the CDC Diabetes Health Indicators dataset and validate its schema.",
    "Retain 253,680 records for description; draw a stratified 60,000-record analytical sample and an 80:20 split.",
    "Fit median imputation and standardization inside each model pipeline so test information cannot influence preprocessing.",
    "Tune KNN and select the logistic screening threshold using training data only; evaluate once on the locked test set.",
    "Save the selected pipeline, decision threshold and feature order; load them in Streamlit for new-input classification.",
])
add_paragraph(doc, "The saved artefact is a scikit-learn Pipeline rather than a bare estimator, so the interface applies the same imputation and scaling learned during training.")

# PAGE 5 — algorithms
page_break(doc)
add_heading(doc, "3.3 Algorithm selection", 2)
add_paragraph(doc, "Logistic regression is the primary model because the target has two classes and the method yields a continuous score through the logistic function. For predictors x and coefficients β, the model estimates p=1/(1+e⁻ᶻ), where z=β₀+Σβᵢxᵢ. Coefficients can be inspected after standardization, which supports a transparent discussion of direction and relative magnitude. The coefficients are associations conditional on the included variables; they are not causal effects.")
add_paragraph(doc, "K-nearest neighbours provides a similarity-based comparison aligned with the module. It stores training observations and classifies a new record from the labels of nearby standardized records. The original nearest-neighbour formulation is nonparametric,{{8}} but results depend strongly on scaling, K and weighting. Training-only grid search tested K∈{3,5,7,9,11,15,21,31} with uniform and inverse-distance weighting. It selected K=3 with distance weighting before the comparator was refitted on all 48,000 training records.")
add_table(doc,
    ["Decision", "Logistic regression", "KNN"],
    [
        ["Learning", "Estimates coefficients", "Stores reference records"],
        ["Interpretability", "Coefficient direction and score", "Explanation by similar neighbours"],
        ["Main tuning", "Decision threshold", "K and weighting"],
        ["Scaling needed", "Yes, for stable comparison", "Yes, essential for distances"],
        ["Prediction cost", "Very low", "Higher as reference set grows"],
        ["Expected role", "Selected screening baseline", "Course-aligned comparator"],
    ], widths=[1.5, 2.65, 2.65], font_size=8.5)
add_table_caption(doc, "Table 2. Comparison of the two implemented supervised algorithms.")
add_heading(doc, "3.4 Evaluation and selection rule", 2)
add_paragraph(doc, "Accuracy alone is unsuitable for the imbalanced target because a classifier can appear strong by favouring the majority class. Precision measures the fraction of positive predictions that are correct; recall measures the fraction of positive-status records detected; specificity measures correctly rejected negative records; F1 balances precision and recall; and ROC-AUC measures ranking across thresholds. Precision–recall behaviour is especially informative when the positive class is uncommon.{{9}}")
add_paragraph(doc, "The default threshold of 0.50 was evaluated as a baseline. Separately, five-fold out-of-fold probabilities from training data were searched from 0.05 to 0.95. Among thresholds meeting a recall target of 0.75, the threshold with the highest F1 was selected. This produced 0.15, which was locked before test evaluation. The final model was selected for screening utility, interpretability and reproducibility—not for the highest raw accuracy.")

# PAGE 6 — data description
page_break(doc)
add_heading(doc, "4. Data description", 1)
add_paragraph(doc, "The CDC Diabetes Health Indicators dataset is available from the UCI Machine Learning Repository under DOI 10.24432/C53919.{{10}} It is derived from the 2015 Behavioral Risk Factor Surveillance System (BRFSS), a telephone survey combining landline and cellular responses. CDC documentation reports 441,456 records in the complete 2015 BRFSS release;{{11}} the prepared UCI binary dataset contains 253,680 records, 21 predictors and one target.")
add_figure(doc, FIGURES / "class_distribution.png", "Figure 2. Full-dataset class distribution: 218,334 negative and 35,346 positive-status records.", 5.45)
add_paragraph(doc, "The target Diabetes_binary equals 0 for no reported diabetes and 1 for respondents categorized as prediabetes or diabetes. It is based on reported status, not a prospective outcome. Predictors include health history (high blood pressure, high cholesterol, stroke, heart disease), lifestyle (smoking, activity, diet and alcohol), access (coverage and cost barrier), general health, BMI, age, sex, education and income. Binary variables use 0/1; Age, Education, Income and GenHlth are ordinal codes; BMI and numbers of poor mental/physical-health days are numeric.")
add_table(doc,
    ["Quality check", "Verified result", "Treatment"],
    [
        ["Rows / predictors", "253,680 / 21", "Full file retained for description"],
        ["Missing cells", "0", "Median imputer retained for robust deployment"],
        ["Positive class", "35,346 (13.93%)", "Stratified sampling and splitting"],
        ["Repeated complete rows", "Present", "Retained: coarse surveys can yield identical profiles"],
        ["Model sample", "60,000", "Fixed seed 42; same sample for both algorithms"],
        ["File format", "CSV", "Schema and feature order validated"],
    ], widths=[1.6, 2.0, 3.2], font_size=7.8)
add_table_caption(doc, "Table 3. Verified dataset characteristics and analytical treatment.")
add_paragraph(doc, "The main limitations originate from meaning rather than missing cells: self-report can be incorrect; the target combines prediabetes with diabetes; survey categories lose clinical detail; no A1C or glucose measurements are present; and observations are cross-sectional. Repeated rows were retained because identical coded responses can represent different respondents. Similar profiles across a random split may make KNN evaluation optimistic, so external validation remains necessary.")

# PAGE 7 — implementation
add_heading(doc, "5. Implementation", 1)
add_heading(doc, "5.1 Reproducible software pipeline", 2)
add_paragraph(doc, "The implementation was run locally in Python 3.12 with pandas, NumPy, scikit-learn, matplotlib, joblib, pytest and Streamlit.{{12}} Codex assisted with code structure, debugging and documentation; I directed the research question, dataset choice, model comparison, threshold rationale and medical scope, then ran and verified the complete workflow on my computer. Package versions and exact commands are retained in the repository.")
add_code_listing(doc, """
def make_pipeline(model):
    preprocessing = ColumnTransformer([
        ("numeric", Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler())
        ]), FEATURES)
    ])
    return Pipeline([("preprocessing", preprocessing), ("model", model)])

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=TEST_SIZE, stratify=y, random_state=RANDOM_SEED
)
""", "Listing 1. Leakage-resistant preprocessing pipeline and stratified split from src/train_models.py.")
add_heading(doc, "5.2 Leakage control and threshold selection", 2)
add_paragraph(doc, "Preprocessing was fitted only within training folds. Five-fold out-of-fold logistic probabilities selected the 0.15 threshold from training data, while a separate training subset was used for KNN grid search. The untouched test set did not participate in either decision.")
add_code_listing(doc, """
oof_probability = cross_val_predict(
    logistic, X_train, y_train, cv=cv, method="predict_proba", n_jobs=1
)[:, 1]
screening_threshold, threshold_table = choose_threshold(
    y_train.to_numpy(), oof_probability, SCREENING_RECALL_TARGET
)
grid = GridSearchCV(
    knn,
    {"model__n_neighbors": KNN_NEIGHBORS,
     "model__weights": KNN_WEIGHTS},
    scoring="recall", cv=StratifiedKFold(3, shuffle=True, random_state=42)
)
""", "Listing 2. Training-only threshold selection and KNN tuning from src/train_models.py.")
add_paragraph(doc, "Five-fold logistic cross-validation produced mean ROC-AUC 0.822. The 0.862 mean accuracy but 0.145 recall at the default rule exposed the class-imbalance problem and motivated threshold analysis. The 0.75 recall target is an educational design objective, not a clinically validated operating requirement.")

# PAGE 8 — results
page_break(doc)
add_heading(doc, "5.3 Test-set results and deployed model", 2)
add_paragraph(doc, "The locked test set contained 12,000 records, including 1,672 positive-status records. Table 4 reports the final metrics. Logistic regression ranked cases better than tuned KNN (ROC-AUC 0.825 versus 0.669; average precision 0.420 versus 0.240). At the default 0.50 rule, both models still missed most positive-status records.")
add_table(doc,
    ["Model / rule", "Acc.", "Prec.", "Recall", "Spec.", "F1", "AUC", "AP"],
    [
        ["Logistic, 0.50", "0.866", "0.569", "0.151", "0.981", "0.239", "0.825", "0.420"],
        ["Logistic, 0.15", "0.745", "0.321", "0.743", "0.745", "0.448", "0.825", "0.420"],
        ["KNN, K=3", "0.831", "0.345", "0.234", "0.928", "0.279", "0.669", "0.240"],
    ], widths=[1.55, .64, .64, .64, .64, .64, .64, .64], font_size=7.7)
add_table_caption(doc, "Table 4. Performance on the untouched 12,000-record test set.")
add_paragraph(doc, "Lowering the logistic threshold from 0.50 to 0.15 increased true positives from 253 to 1,243 and reduced false negatives from 1,419 to 429. False positives increased from 192 to 2,633, so the rule is defensible only for an educational screening prompt followed by proper testing.")
add_code_listing(doc, """
probability = float(model.predict_proba(row)[0, 1])
threshold = float(metadata["decision_threshold"])
elevated = probability >= threshold

transformed = model.named_steps["preprocessing"].transform(row)[0]
coefficients = model.named_steps["model"].coef_[0]
contributions = pd.Series(
    transformed * coefficients, index=metadata["feature_order"]
).sort_values(key=np.abs, ascending=False).head(5)
""", "Listing 3. Saved-pipeline prediction and record-level explanation from app.py.")
add_paragraph(doc, "The Streamlit interface uses this saved pipeline to display a model score, threshold result and five largest log-odds contributions. A fictional local demonstration produced a 25.0% score against the 15% educational threshold. Six automated tests verified feature order, repeatable prediction, missing-value handling and required outputs.")
add_callout(doc, "Implemented output", "A working local model and Streamlit interface, with saved artefacts and genuine test results. No database, clinical integration, mobile app, continuous monitoring or regulatory validation is claimed.")

# PAGE 9 — SWOT and value
page_break(doc)
add_heading(doc, "6. Discussion", 1)
add_heading(doc, "6.1 SWOT analysis", 2)
swot = doc.add_table(rows=2, cols=2)
swot.alignment = WD_TABLE_ALIGNMENT.CENTER
swot.autofit = False
swot_data = [
    ("STRENGTHS", PALE_TEAL, TEAL, ["Large official survey-derived dataset", "Leakage-resistant pipelines", "Interpretable logistic baseline", "Recall-oriented threshold chosen before testing", "Working interface and reproducible repository"]),
    ("WEAKNESSES", "FDEDE8", RED, ["Self-reported combined target", "Cross-sectional rather than longitudinal", "Low precision at screening threshold", "No laboratory measurements", "Repeated coded profiles and US-only source"]),
    ("OPPORTUNITIES", PALE_BLUE, NAVY, ["External and subgroup validation", "Probability calibration", "Prospective clinical-feature data", "Integration with referral pathways", "Monitoring drift and fairness"]),
    ("THREATS", PALE_GOLD, "A36A16", ["False reassurance or alarm", "Automation bias", "Privacy/security failures", "Changing population prevalence", "Use outside the model’s intended context"]),
]
for cell, (heading, fill, color, items) in zip([swot.cell(0,0), swot.cell(0,1), swot.cell(1,0), swot.cell(1,1)], swot_data):
    shade(cell, fill)
    set_cell_margins(cell, top=130, start=150, bottom=130, end=150)
    cell.width = Inches(3.35)
    p = cell.paragraphs[0]
    r = p.add_run(heading)
    r.bold = True
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor.from_string(color)
    for item in items:
        pp = cell.add_paragraph(style="List Bullet")
        pp.paragraph_format.space_after = Pt(0)
        pp.paragraph_format.line_spacing = 1.0
        rr = pp.add_run(item)
        rr.font.size = Pt(8.2)
doc.add_paragraph().paragraph_format.space_after = Pt(0)
add_table_caption(doc, "Table 5. SWOT analysis of the implemented educational screening prototype.")

add_heading(doc, "6.2 Contribution of analytics and AI", 2)
add_paragraph(doc, "The analytical contribution is not a claim of clinical superiority. It is a transparent demonstration that threshold choice can matter more to screening behaviour than the headline accuracy. The 0.50 logistic model had 86.6% accuracy but only 15.1% recall; the selected rule traded some majority-class performance for 74.3% recall. Reporting both prevents the common error of presenting an imbalanced classifier as useful based only on accuracy.")
add_paragraph(doc, "AI contributes pattern recognition across 21 variables, while the surrounding data architecture contributes validation, repeatability and delivery. Logistic coefficients indicate that poorer general-health rating, higher BMI, high blood pressure, age, cholesterol checks and high cholesterol had among the largest positive standardized coefficients. These directions are plausible associations, but the model cannot establish that changing one variable will change an individual’s disease status.")
add_heading(doc, "6.3 Practical value", 2)
add_paragraph(doc, "The prototype’s value is educational and workflow-oriented: it can demonstrate how questionnaire data become a trained model, how class imbalance changes evaluation and why a positive screening output must lead to established diagnostic testing. ADA guidance makes the boundary explicit: diabetes diagnosis relies on A1C or plasma-glucose criteria and usually requires confirmation.{{7}} Therefore the app’s safest role is to support learning or prompt professional follow-up, never to replace it.")

# PAGE 10 — limitations and conclusion
page_break(doc)
add_heading(doc, "6.4 Limitations, ethics and future validation", 2)
add_paragraph(doc, "Internal test performance does not establish clinical validity. The UCI preparation is based on 2015 US survey data; population prevalence, measurement practices and access patterns may differ elsewhere or over time. Income, education, healthcare coverage and cost barriers can encode structural inequity. Before any real-world use, performance should be evaluated by age, sex, race/ethnicity and socioeconomic groups; thresholds should be calibrated to the intended setting; and a prospective study should measure referral completion and harm, not only classification metrics.")
add_paragraph(doc, "Privacy controls would need data minimisation, lawful purpose, access control, encryption, retention limits and audit trails. Human factors are equally important: labels should say “pattern,” explanations should avoid causal language, and users should be told that a low score cannot exclude diabetes. The interface intentionally stores no submitted profile. Production deployment, database integration and clinical decision support remain future work.")
add_heading(doc, "7. Conclusion", 1)
add_paragraph(doc, "This project implemented and tested a complete model-based pipeline for classifying reported diabetes status from 21 CDC/BRFSS lifestyle and health indicators. On an untouched 12,000-record test set, logistic regression achieved ROC-AUC 0.825 and outperformed tuned KNN’s 0.669. The default threshold produced high accuracy but unacceptable recall. A training-only screening threshold of 0.15 increased recall to 0.743 and F1 to 0.448 while retaining specificity of 0.745. Logistic regression was selected because it offered the strongest balance of ranking, screening sensitivity, interpretability and prediction speed.")
add_paragraph(doc, "The model’s answer is solid but deliberately narrow: it identifies a cross-sectional pattern associated with the dataset’s reported status. It does not show that respondents later developed diabetes, it does not diagnose current disease and it cannot establish causation. The reproducible code, saved model, genuine charts and working interface demonstrate the course concepts while preserving those medical limitations.")
add_callout(doc, "Connection to the author’s published research", "The present report establishes a course-aligned, interpretable baseline on a different dataset. Prior work by the author and collaborators investigated diabetes prediction using multilayer perceptrons and particle-swarm-based hybrid optimisation on the 768-record Pima dataset.{{13}} The publication is related research, not reused implementation evidence; together, the works show progression from transparent baselines to specialised optimisation methods.", fill=PALE_BLUE, accent=NAVY)
add_paragraph(doc, "Repository: https://github.com/Meelanrad/explainable-diabetes-risk-screening", align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False, space_after=0)

# REFERENCES — excluded from 10-page main limit
page_break(doc)
add_heading(doc, "References", 1)
references = [
    "1. Gandomi A, Haider M. Beyond the hype: big data concepts, methods, and analytics. Int J Inf Manag. 2015;35(2):137-144. doi:10.1016/j.ijinfomgt.2014.10.007",
    "2. Pääkkönen P, Pakkala D. Reference architecture and classification of technologies, products and services for big data systems. Big Data Res. 2015;2(4):166-186. doi:10.1016/j.bdr.2015.01.001",
    "3. Linden G, Smith B, York J. Amazon.com recommendations: item-to-item collaborative filtering. IEEE Internet Comput. 2003;7(1):76-80. doi:10.1109/MIC.2003.1167344",
    "4. Davidson J, Liebald B, Liu J, et al. The YouTube video recommendation system. In: Proceedings of the Fourth ACM Conference on Recommender Systems. ACM; 2010:293-296. doi:10.1145/1864708.1864770",
    "5. Chen M, Decary M. Artificial intelligence in healthcare: an essential guide for health leaders. Healthc Manage Forum. 2020;33(1):10-18. doi:10.1177/0840470419873123",
    "6. Bodas-Sagi DJ, Labeaga JM. Big data and health economics: opportunities, challenges and risks. Int J Interact Multimed Artif Intell. 2017;4(4):47-52. doi:10.9781/ijimai.2017.03.001",
    "7. American Diabetes Association Professional Practice Committee for Diabetes. 2. Diagnosis and classification of diabetes: Standards of Care in Diabetes—2026. Diabetes Care. 2026;49(suppl 1):S27-S49. doi:10.2337/dc26-S002",
    "8. Cover TM, Hart PE. Nearest neighbor pattern classification. IEEE Trans Inf Theory. 1967;13(1):21-27. doi:10.1109/TIT.1967.1053964",
    "9. Saito T, Rehmsmeier M. The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. PLoS One. 2015;10(3):e0118432. doi:10.1371/journal.pone.0118432",
    "10. CDC Diabetes Health Indicators [dataset]. UCI Machine Learning Repository; 2017. doi:10.24432/C53919",
    "11. Centers for Disease Control and Prevention. 2015 BRFSS survey data and documentation. Accessed July 13, 2026. https://www.cdc.gov/brfss/annual_data/annual_2015.html",
    "12. Pedregosa F, Varoquaux G, Gramfort A, et al. Scikit-learn: machine learning in Python. J Mach Learn Res. 2011;12:2825-2830.",
    "13. Ghorbani H, Babak Rad M, Hovhannisyan HS, et al. Enhancing diabetes mellitus prediction and surveillance: a hybrid machine learning approach. Int J Appl Eng Technol. 2023;5(4):2448-2457. https://romanpub.com/resources/ijaet20v5-4-2023-246.pdf",
]
for ref in references:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.55)
    p.paragraph_format.first_line_indent = Cm(-0.55)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(ref)
    r.font.size = Pt(9.2)

# APPENDIX
page_break(doc)
add_heading(doc, "Appendix A. Additional model evidence", 1)
add_figure(doc, FIGURES / "model_comparison.png", "Figure A1. Complete test-set metric comparison.", 6.8)
add_figure(doc, FIGURES / "precision_recall_curves.png", "Figure A2. Precision-recall curves and class-prevalence reference.", 5.8)

page_break(doc)
add_heading(doc, "Appendix A. Additional model evidence (continued)", 1)
add_figure(doc, FIGURES / "threshold_tradeoff.png", "Figure A3. Training-only threshold analysis.", 5.8)
add_figure(doc, FIGURES / "confusion_matrices.png", "Figure A4. Untouched-test confusion matrices.", 6.8)

page_break(doc)
add_heading(doc, "Appendix A. Additional model evidence (continued)", 1)
add_figure(doc, FIGURES / "knn_tuning.png", "Figure A5. KNN grid-search results on the training subset.", 5.8)
add_figure(doc, FIGURES / "logistic_coefficients.png", "Figure A6. Largest standardized logistic coefficients; direction is not causation.", 5.8)

page_break(doc)
add_heading(doc, "Appendix B. Data dictionary", 1)
dictionary_rows = [
    ("HighBP", "0/1", "Ever told high blood pressure"),
    ("HighChol", "0/1", "Ever told high cholesterol"),
    ("CholCheck", "0/1", "Cholesterol check in past 5 years"),
    ("BMI", "integer", "Body mass index"),
    ("Smoker", "0/1", "At least 100 cigarettes in lifetime"),
    ("Stroke", "0/1", "Ever told had a stroke"),
    ("HeartDiseaseorAttack", "0/1", "Coronary disease or myocardial infarction"),
    ("PhysActivity", "0/1", "Physical activity in past 30 days"),
    ("Fruits / Veggies", "0/1", "Daily fruit / vegetable consumption"),
    ("HvyAlcoholConsump", "0/1", "Heavy alcohol-consumption category"),
    ("AnyHealthcare", "0/1", "Any healthcare coverage"),
    ("NoDocbcCost", "0/1", "Could not see doctor because of cost"),
    ("GenHlth", "1–5", "Excellent to poor general-health rating"),
    ("MentHlth", "0–30", "Poor mental-health days"),
    ("PhysHlth", "0–30", "Poor physical-health days"),
    ("DiffWalk", "0/1", "Serious difficulty walking"),
    ("Sex", "0/1", "Dataset sex code"),
    ("Age", "1–13", "Five-year age groups; 80+ final category"),
    ("Education", "1–6", "Education category"),
    ("Income", "1–8", "Household income category"),
    ("Diabetes_binary", "0/1", "Target: no diabetes / prediabetes or diabetes"),
]
add_table(doc, ["Variable", "Coding", "Meaning"], dictionary_rows, widths=[2.0, 1.0, 3.8], font_size=8.1)

page_break(doc)
add_heading(doc, "Appendix C. Reproducibility and submission evidence", 1)
add_paragraph(doc, "Repository: https://github.com/Meelanrad/explainable-diabetes-risk-screening", first_indent=False)
add_figure(doc, FIGURES / "streamlit_interface.png", "Figure C1. Working Streamlit interface loaded from the saved model artefact.", 7.0)

page_break(doc)
add_heading(doc, "Appendix C. Reproducibility and submission evidence (continued)", 1)
add_table(doc,
    ["Artefact", "Location / purpose"],
    [
        ["README.md", "Purpose, dataset, architecture, exact commands, results and limitations"],
        ["requirements.txt", "Pinned Python dependencies"],
        ["src/fetch_data.py", "Official UCI acquisition, validation and provenance"],
        ["src/train_models.py", "Sampling, pipelines, tuning, evaluation, model saving and charts"],
        ["app.py", "Streamlit input and result interface"],
        ["models/", "Serialized pipeline and threshold metadata"],
        ["results/", "CSV metrics and generated PNG figures"],
        ["scripts/", "Local dataset inspection, fictional prediction and reproducibility demonstrations"],
        ["tests/", "Automated artefact and prediction checks; 6 tests passed"],
    ], widths=[2.0, 4.8], font_size=8.5)
add_heading(doc, "Run commands", 2)
for command in [
    "python3 -m venv .venv",
    "source .venv/bin/activate",
    "pip install -r requirements.txt",
    "python src/fetch_data.py",
    "python src/train_models.py",
    "pytest -q",
    "streamlit run app.py",
]:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.space_after = Pt(2)
    shade_cell = doc.add_table(rows=1, cols=1).cell(0, 0)
    shade(shade_cell, "F3F4F6")
    set_cell_margins(shade_cell, top=55, start=90, bottom=55, end=90)
    r = shade_cell.paragraphs[0].add_run(command)
    r.font.name = "Courier New"
    r.font.size = Pt(8.5)

doc.core_properties.title = "Explainable Diabetes Risk Screening from Lifestyle and Health Indicators"
doc.core_properties.subject = "Digital Health Data Analytics and Artificial Intelligence individual project report"
doc.core_properties.author = "Mehrdad Babak Rad"
doc.core_properties.keywords = "digital health, diabetes, logistic regression, KNN, BRFSS, machine learning"
doc.core_properties.comments = "Generated from verified project results; student should review and personalize before submission."

PAPER_DIR.mkdir(parents=True, exist_ok=True)
doc.save(OUTPUT)
print(OUTPUT)
