# Project decisions

This file records the main choices I made so that the analysis can be understood without reading every line of code.

## Why I used a 60,000-record analytical sample

The source dataset has 253,680 rows. I kept the full file for data-quality checks and descriptive figures, but used a fixed, stratified sample of 60,000 rows for model comparison. KNN must compare new records with many stored training records, so repeated cross-validation on the complete dataset was unnecessarily slow for a laptop-based course project. The sample is large enough for a meaningful comparison and preserves the original positive-class proportion. The random seed is fixed at 42 so the same records are selected each time.

## Why I selected logistic regression and KNN

Both algorithms were covered in the course and suit a labelled two-class problem. Logistic regression gives a score that can be inspected through its coefficients. KNN gives a useful contrast because it classifies a record using similar training records instead of learning one coefficient for each feature. KNN is treated as a course-aligned comparator, not automatically as the best model.

## Why scaling matters

KNN uses distances. Without scaling, a variable with a wider numeric range, such as BMI, could dominate a binary variable simply because its numbers are larger. Scaling is fitted inside each training fold, together with median imputation, so test information cannot leak into preprocessing. The same pipeline also keeps logistic-regression coefficients on a more comparable scale.

## Why accuracy alone was misleading

Only about 13.9% of the analytical records have the positive reported-status label. A model can therefore obtain high accuracy by predicting the majority class most of the time while missing many positive records. I report precision, recall, specificity, F1, ROC-AUC, average precision and confusion counts so that this behaviour is visible.

## Why I examined a different logistic threshold

The standard 0.50 rule produced high accuracy but very low recall. I therefore used five-fold out-of-fold probabilities from the training data to compare logistic thresholds before looking at the test results. The recall target of 0.75 is **an educational design objective used to demonstrate threshold-dependent screening trade-offs; it is not a clinically validated operating requirement.** The selected threshold is locked before the untouched test set is evaluated. KNN remains a comparator evaluated with its default 0.50 rule; its threshold is not tuned on the test set.

## What the model does and does not predict

The target records whether respondents reported no diabetes or were placed in the combined prediabetes/diabetes category. The data are cross-sectional and contain no later follow-up. The model therefore classifies a survey pattern associated with reported status. It does not predict who will develop diabetes in the future, and it cannot diagnose diabetes. A real diagnosis requires suitable clinical tests and professional interpretation.

## Why repeated survey profiles were retained

The dataset uses many binary and grouped answers, so different respondents can produce identical rows. These are repeated response profiles, not confirmed duplicate people. Removing them would also change how common those profiles are in the survey. I retained them and acknowledge that similar profiles appearing across a random split may make KNN performance somewhat optimistic.

## Main limitations

- The target is self-reported and combines prediabetes with diabetes.
- There are no glucose, A1C or longitudinal outcome measurements.
- The data come from a 2015 US survey and may not generalize to other populations or years.
- Income, education and healthcare-access variables can reflect structural inequalities.
- The screening threshold has not been clinically validated or externally calibrated.
- Internal test performance is not evidence that the system is safe for medical use.
