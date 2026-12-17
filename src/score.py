"""Scoring : probabilité de churn, prédiction et niveau de risque pour chaque client.

Utilise le modèle et le seuil enregistrés par train_evaluate.py, puis produit
output/churn_predictions.csv, la source de la page « Prédictions ML » de Power BI.
"""
from __future__ import annotations

import argparse

import joblib
import numpy as np

from config import MODELS_DIR, OUTPUT_DIR, RISK_HIGH, RISK_MEDIUM, load_raw, prepare_ml


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", help="Chemin du CSV (par défaut DATA_PATH ou data/sample_churn.csv)")
    args = parser.parse_args()

    bundle = joblib.load(MODELS_DIR / "best_model.joblib")
    df = load_raw(args.data)
    X, _ = prepare_ml(df)
    X = X.reindex(columns=bundle["columns"], fill_value=0.0)

    proba = bundle["model"].predict_proba(X)[:, 1] * 100
    out = df.copy()
    out["Churn_Probability"] = np.round(proba, 2)
    out["Churn_Prediction"] = np.where(proba >= bundle["threshold"] * 100, "Oui", "Non")
    out["Risk_Level"] = np.select(
        [proba >= RISK_HIGH, proba >= RISK_MEDIUM],
        ["Risque Élevé", "Risque Moyen"],
        default="Risque Faible",
    )

    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / "churn_predictions.csv"
    out.to_csv(path, index=False)

    print(f"Modèle : {bundle['name']} (seuil de décision {bundle['threshold']:.2f})")
    print(out["Risk_Level"].value_counts().to_string())
    high = out["Risk_Level"] == "Risque Élevé"
    print(f"MRR à risque (clients à risque élevé) : {out.loc[high, 'MonthlyCharges'].sum():,.2f}")
    print(f"Fichier généré : {path}")


if __name__ == "__main__":
    main()
