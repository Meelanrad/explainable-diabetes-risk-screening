# Data

The CSV files are intentionally excluded from GitHub to avoid duplicating the official dataset.

Run:

```bash
python src/fetch_data.py
```

This downloads UCI dataset 891, validates the expected 253,680 rows and 21 predictors, and writes `cdc_diabetes_health_indicators.csv`. The training script then creates the reproducible 60,000-record analytical sample locally.

Source: [CDC Diabetes Health Indicators, UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/891/cdc+diabetes+health+indicators), DOI [10.24432/C53919](https://doi.org/10.24432/C53919).

