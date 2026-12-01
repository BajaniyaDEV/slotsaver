"""Evaluate the trained model on the held-out test days. Run once, after training.

    python -m ml.evaluate            # refuses if test results already exist
    python -m ml.evaluate --force    # only after retraining for a real reason (note it in the README)

Writes ml/reports/evaluation.md, the SHAP and confusion-matrix plots, and adds the
test numbers to ml/artifacts/model_card.json.
"""

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import shap  # noqa: E402
from sklearn.metrics import ConfusionMatrixDisplay, confusion_matrix  # noqa: E402

from .features import build_features, load_dataset  # noqa: E402
from .predict import load_model, score_features  # noqa: E402
from .train import CARD_PATH, metrics_at, split_by_date  # noqa: E402

REPORTS = Path(__file__).resolve().parent / "reports"
AGE_BANDS = [(0, 17, "0-17"), (18, 39, "18-39"), (40, 64, "40-64"), (65, 200, "65+")]


def age_band(age: int) -> str:
    return next(label for lo, hi, label in AGE_BANDS if lo <= age <= hi)


def group_table(test: pd.DataFrame, flagged: np.ndarray, column: str) -> pd.DataFrame:
    frame = pd.DataFrame({"group": test[column].to_numpy(), "y": test["no_show"].to_numpy(), "flag": flagged})
    rows = []
    for name, g in frame.groupby("group"):
        hits = g[(g.flag == 1) & (g.y == 1)]
        rows.append({
            column: name,
            "rows": len(g),
            "no_show_rate": g.y.mean(),
            "flag_rate": g.flag.mean(),
            "recall": len(hits) / max(g.y.sum(), 1),
            "precision": len(hits) / max(g.flag.sum(), 1),
        })
    return pd.DataFrame(rows).round(3)


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    card = json.loads(CARD_PATH.read_text(encoding="utf-8"))
    if "test" in card and not args.force:
        print("Test results already exist in model_card.json. The test set is meant to be opened once;"
              " use --force only if you retrained for a reason you can explain.")
        return 1

    bundle = load_model()
    df = load_dataset()
    splits = split_by_date(df)
    train, test = splits["train"], splits["test"]
    X_train, X_test = build_features(train), build_features(test)
    y_train, y_test = train["no_show"].to_numpy(), test["no_show"].to_numpy()

    results = {}
    for name, model in [("baseline_logreg", bundle["baseline"]), ("xgboost", bundle["model"])]:
        t = card["results"][name]["threshold"]
        results[name] = {
            "threshold": t,
            "train": metrics_at(y_train, model.predict_proba(X_train)[:, 1], t),
            "test": metrics_at(y_test, model.predict_proba(X_test)[:, 1], t),
        }

    scored = score_features(X_test, bundle)
    flagged = (scored["risk_score"] >= bundle["threshold"]).astype(int).to_numpy()
    REPORTS.mkdir(exist_ok=True)

    cm = confusion_matrix(y_test, flagged)
    ConfusionMatrixDisplay(cm, display_labels=["showed up", "no-show"]).plot(cmap="Blues", colorbar=False)
    plt.title(f"XGBoost on test days, threshold {bundle['threshold']:.2f}")
    plt.xlabel("Model")
    plt.ylabel("Actual")
    plt.tight_layout()
    plt.savefig(REPORTS / "confusion_matrix.png", dpi=150)
    plt.close()

    sample = X_test.sample(n=min(3000, len(X_test)), random_state=0)
    shap_values = shap.TreeExplainer(bundle["model"]).shap_values(sample)
    shap.summary_plot(shap_values, sample, show=False, max_display=len(sample.columns))
    plt.title("What pushes the no-show risk up or down (test sample)")
    plt.tight_layout()
    plt.savefig(REPORTS / "shap_summary.png", dpi=150)
    plt.close()
    importance = (
        pd.DataFrame({"feature": sample.columns,
                      "mean_abs_shap": np.abs(shap_values).mean(axis=0).astype(float)})
        .sort_values("mean_abs_shap", ascending=False)
        .round(4)
    )

    test = test.assign(age_band=test["age"].map(age_band))
    groups = {col: group_table(test, flagged, col) for col in ["gender", "scholarship", "age_band"]}

    # Error analysis: what do missed no-shows and false alarms look like?
    errors = X_test.assign(y=y_test, flag=flagged)
    kinds = {
        "caught (TP)": errors[(errors.flag == 1) & (errors.y == 1)],
        "missed (FN)": errors[(errors.flag == 0) & (errors.y == 1)],
        "false alarm (FP)": errors[(errors.flag == 1) & (errors.y == 0)],
        "correct no-flag (TN)": errors[(errors.flag == 0) & (errors.y == 0)],
    }
    error_table = pd.DataFrame([
        {
            "outcome": kind,
            "rows": len(part),
            "same_day_share": part["same_day"].mean(),
            "median_lead_days": part["lead_days"].median(),
            "median_age": part["age"].median(),
            "had_earlier_no_show": (part["prior_no_shows"] > 0).mean(),
        }
        for kind, part in kinds.items()
    ]).round(3)

    rng = np.random.default_rng(0)
    examples = []
    for kind in ["caught (TP)", "false alarm (FP)", "missed (FN)"]:
        idx = rng.choice(kinds[kind].index)
        x, s = X_test.loc[idx], scored.loc[idx]
        examples.append(
            f"- **{kind}**: age {x['age']:.0f}, booked {x['lead_days']:.0f} days ahead, "
            f"{x['prior_no_shows']:.0f} of {x['prior_appts']:.0f} earlier appointments missed. "
            f"Risk {s['risk_score']:.2f} ({s['risk_band']}). "
            f"Reasons shown: {', '.join(s['top_reasons']) or 'none'}."
        )

    card["test"] = results
    card["test_confusion_matrix"] = {"tn": int(cm[0, 0]), "fp": int(cm[0, 1]), "fn": int(cm[1, 0]),
                                     "tp": int(cm[1, 1])}
    card["band_rule"] = f"high >= {bundle['threshold']:.2f} (threshold), medium >= 0.20, else low"
    CARD_PATH.write_text(json.dumps(card, indent=2) + "\n", encoding="utf-8")

    shown = ["roc_auc", "pr_auc", "precision", "recall", "f1", "flag_rate", "lift"]
    summary = pd.DataFrame([
        {"model": name, "split": split, **{k: r[split][k] for k in shown}}
        for name, r in results.items() for split in ["train", "test"]
    ])
    report = [
        "# Model evaluation (test days)",
        "",
        f"Generated by `python -m ml.evaluate`. Model `{bundle['version']}`, threshold "
        f"{bundle['threshold']:.2f}. Test days {card['splits']['test']['from']} to "
        f"{card['splits']['test']['to']} ({len(test):,} appointments, "
        f"{y_test.mean():.1%} no-shows).",
        "",
        "## Baseline vs XGBoost",
        "",
        md_table(summary),
        "",
        "## Confusion matrix (XGBoost)",
        "",
        "![confusion matrix](confusion_matrix.png)",
        "",
        "## By patient group (XGBoost, test)",
        "",
        *[part for col, table in groups.items() for part in (f"### {col}", "", md_table(table), "")],
        "## Errors",
        "",
        md_table(error_table),
        "",
        "## SHAP",
        "",
        "![shap summary](shap_summary.png)",
        "",
        md_table(importance),
        "",
        "## Example predictions",
        "",
        *examples,
        "",
    ]
    (REPORTS / "evaluation.md").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
