# Local execution screenshots for the course report

These steps create genuine evidence from the project on this computer. The
screenshots should be placed in the appendix so the ten-page main report stays
focused on the analysis.

## Screenshot 1 — complete local reproducibility check

1. Open Terminal.
2. Make the Terminal window wide enough to show the full table.
3. Paste and run:

   ```bash
   cd "/Users/mellan/Documents/Uni Paper/explainable-diabetes-risk-screening"
   clear
   .venv-run/bin/python scripts/run_local_evidence.py
   ```

4. Wait until the final disclaimer and line of equals signs appear.
5. Take a selected-area screenshot with **Shift–Command–4** and include:
   - the command printed at the top of the result;
   - the local project path;
   - the dataset split;
   - the model-result table;
   - the `6 passed` test result.
6. Save it as `local_reproducibility_check.png`.

Suggested report caption:

> **Figure C2. Local execution of the reproducibility workflow.** The command
> retrained logistic regression and KNN from the local CSV, regenerated the
> saved artifacts, evaluated the models on the untouched 12,000-record test
> set, and completed six automated checks on the author's computer.

## Screenshot 2 — working prediction interface

1. In Terminal, from the same project folder, run:

   ```bash
   .venv-run/bin/python -m streamlit run app.py
   ```

2. Open the local address shown by Streamlit, normally
   `http://localhost:8501`.
3. Enter a clearly labelled fictional example profile and press
   **Generate educational screening result**.
4. Capture the prediction, score, largest model contributions, and medical
   disclaimer. Do not use information from a real patient.
5. Save it as `streamlit_local_prediction.png`.

Suggested report caption:

> **Figure C3. Local Streamlit prediction demonstration.** A fictional input
> profile was processed by the saved logistic-regression pipeline on the
> author's computer. The interface displays the model score, educational
> threshold result, largest log-odds contributions, and non-diagnostic warning.

## Honest AI-assistance statement

Recommended wording for the implementation section or declaration:

> Codex was used as a programming assistant to help structure, debug, and
> document the Python implementation. I directed the research design, selected
> the dataset and course-aligned models, reviewed the preprocessing and
> evaluation decisions, and ran and verified the complete workflow locally.
> All numerical results, figures, and screenshots in this report were generated
> from the submitted repository rather than invented by the AI tool.

Do not describe the implementation as entirely handwritten if that is not
accurate. The academically stronger claim is that the work was AI-assisted,
student-directed, locally executed, checked, and understood.

## Optional screenshot 3 — inspect the local dataset

Run:

```bash
clear
.venv-run/bin/python scripts/inspect_dataset.py
```

This demonstrates that the submitted code can load and inspect the actual CSV
on the computer. Suggested caption:

> **Figure C4. Local inspection of the CDC/BRFSS dataset.** The submitted
> Python code loaded the local CSV and verified its row count, predictor count,
> missing-cell count, and imbalanced reported-status distribution.

## Optional screenshot 4 — execute the saved model

Run:

```bash
clear
.venv-run/bin/python scripts/demo_prediction.py
```

This loads the saved pipeline and evaluates a fictional profile. Suggested
caption:

> **Figure C5. Local execution of the saved prediction pipeline.** A fictional
> profile was passed through the saved logistic-regression pipeline, producing
> a model score, threshold result, and the largest feature contributions. The
> example is educational and not a diagnosis.

## Optional code excerpt in Terminal

If a code screenshot is specifically requested, show the model-training block
with line numbers:

```bash
clear
nl -ba src/train_models.py | sed -n '372,444p'
```

Do not use more than one code-only screenshot. A code listing shows what was
written, while the three execution screenshots above provide stronger evidence
that the project actually works.
