"""Entraînement et comparaison de 3 modèles, puis choix du seuil de décision.

Démarche :
1. Découpage stratifié 80 % entraînement / 20 % test.
2. Validation croisée (5 plis) sur l'entraînement : ROC-AUC de chaque modèle.
3. Choix du seuil sur les probabilités hors-pli : le seuil le plus élevé qui atteint
   le Recall cible (TARGET_RECALL, 0,80 par défaut). En prévention du churn, rater
   un client qui part coûte plus cher qu'une action de rétention inutile.
4. Évaluation finale, une seule fois, sur le jeu de test.

Sorties : models/best_model.joblib, reports/metrics.json, reports/roc_curves.png
"""
from __future__ import annotations

import argparse
import json

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from config import MODELS_DIR, RANDOM_STATE, REPORTS_DIR, TARGET_RECALL, load_raw, prepare_ml


def build_models() -> dict:
    return {
        "Régression logistique": make_pipeline(
            StandardScaler(), LogisticRegression(max_iter=2000, random_state=RANDOM_STATE)
        ),
        "Random Forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=RANDOM_STATE),
        "XGBoost": XGBClassifier(
            n_estimators=300, learning_rate=0.05, max_depth=4,
            subsample=0.9, colsample_bytree=0.9, eval_metric="logloss", random_state=RANDOM_STATE,
        ),
    }


def pick_threshold(y_true: np.ndarray, proba: np.ndarray, target_recall: float) -> float:
    """Seuil le plus élevé dont le Recall atteint la cible (précision maximale à Recall fixé)."""
    for t in np.arange(0.95, 0.04, -0.01):
        if recall_score(y_true, proba >= t) >= target_recall:
            return round(float(t), 2)
    return 0.05


def scores(y_true, proba, threshold) -> dict:
    pred = (proba >= threshold).astype(int)
    return {
        "seuil": threshold,
        "recall": round(recall_score(y_true, pred), 3),
        "precision": round(precision_score(y_true, pred, zero_division=0), 3),
        "f1": round(f1_score(y_true, pred), 3),
        "accuracy": round(accuracy_score(y_true, pred), 3),
        "roc_auc": round(roc_auc_score(y_true, proba), 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", help="Chemin du CSV (par défaut DATA_PATH ou data/sample_churn.csv)")
    parser.add_argument("--target-recall", type=float, default=TARGET_RECALL)
    args = parser.parse_args()

    X, y = prepare_ml(load_raw(args.data))
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
    )
    print(f"Données : {len(X)} clients, taux de churn {y.mean():.1%}")

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    results, fitted = {}, {}
    plt.figure(figsize=(6, 5))

    for name, model in build_models().items():
        oof = cross_val_predict(model, X_train, y_train, cv=cv, method="predict_proba")[:, 1]
        threshold = pick_threshold(y_train.values, oof, args.target_recall)

        model.fit(X_train, y_train)
        proba_test = model.predict_proba(X_test)[:, 1]
        fitted[name] = model

        results[name] = {
            "roc_auc_cv": round(roc_auc_score(y_train, oof), 3),
            "test_seuil_0_5": scores(y_test, proba_test, 0.5),
            "test_seuil_choisi": scores(y_test, proba_test, threshold),
        }
        fpr, tpr, _ = roc_curve(y_test, proba_test)
        plt.plot(fpr, tpr, label=f"{name} (AUC = {results[name]['test_seuil_choisi']['roc_auc']:.2f})")

    plt.plot([0, 1], [0, 1], "--", color="grey", linewidth=1)
    plt.xlabel("Taux de faux positifs")
    plt.ylabel("Taux de vrais positifs (Recall)")
    plt.title("Courbes ROC sur le jeu de test")
    plt.legend(loc="lower right")
    plt.tight_layout()

    best = max(results, key=lambda n: results[n]["roc_auc_cv"])
    MODELS_DIR.mkdir(exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)
    plt.savefig(REPORTS_DIR / "roc_curves.png", dpi=120)
    joblib.dump(
        {
            "model": fitted[best],
            "name": best,
            "threshold": results[best]["test_seuil_choisi"]["seuil"],
            "columns": list(X.columns),
        },
        MODELS_DIR / "best_model.joblib",
    )
    with open(REPORTS_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump({"meilleur_modele": best, "recall_cible": args.target_recall, "modeles": results}, f, ensure_ascii=False, indent=2)

    print(f"\n{'Modèle':<24}{'AUC (CV)':>9}{'Seuil':>7}{'Recall':>8}{'Précision':>11}{'AUC test':>10}")
    for name, r in results.items():
        t = r["test_seuil_choisi"]
        print(f"{name:<24}{r['roc_auc_cv']:>9.3f}{t['seuil']:>7.2f}{t['recall']:>8.3f}{t['precision']:>11.3f}{t['roc_auc']:>10.3f}")
    print(f"\nMeilleur modèle (ROC-AUC en validation croisée) : {best}")
    print("Résultats enregistrés dans reports/ et models/")


if __name__ == "__main__":
    main()
