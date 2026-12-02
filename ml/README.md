# ML (owner: Amal)

No-show risk model: XGBoost on the Kaggle "Medical Appointment No Shows" data, with a logistic regression baseline.

```bash
python data/download.py      # or put KaggleV2-May-2016.csv in data/raw/ by hand
python -m ml.train           # fits both models, picks the threshold, writes artifacts/
python -m ml.evaluate        # opens the test days ONCE, writes reports/ and adds test numbers to the card
python -m ml.score           # writes real predictions for the app's upcoming appointments (uses .env DATABASE_URL)
```

| File | What it does |
| --- | --- |
| `notebooks/eda.ipynb` | Data exploration: what we cleaned, which columns we kept or dropped, and why |
| `features.py` | Cleaning, history features, and the feature function shared by training and scoring |
| `train.py` | Date-based split, baseline + XGBoost, threshold on validation |
| `evaluate.py` | Test metrics, confusion matrix, results by group, error analysis, SHAP plots |
| `predict.py` | Score + band + plain-word reasons (XGBoost's built-in SHAP, no `shap` needed at runtime) |
| `score.py` | Loads appointments from the app database and saves `Prediction` rows (`model_version` = `xgb-v1`) |
| `artifacts/model_card.json` | Data window, features, threshold and all metrics (kept in Git) |
| `artifacts/model.joblib` | The trained model (not in Git, about 0.5 MB; rebuild with `ml.train`, it's deterministic) |
| `reports/` | `evaluation.md` and the plots used in the main README |

Rules: split by appointment date, history features from past appointments only, threshold chosen on validation, test set opened once. `ml.evaluate` refuses to run a second time unless you pass `--force`. Retraining with `ml.train` clears the test section of the model card.
