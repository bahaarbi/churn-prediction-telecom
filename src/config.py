"""Configuration commune : chemins, variables d'environnement et préparation des données.

Aucune information de connexion n'est écrite dans le code : tout passe par
des variables d'environnement (voir le fichier .env.example).
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

try:  # python-dotenv est optionnel
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = Path(os.getenv("DATA_PATH", ROOT_DIR / "data" / "sample_churn.csv"))
MODELS_DIR = ROOT_DIR / "models"
OUTPUT_DIR = ROOT_DIR / "output"
REPORTS_DIR = ROOT_DIR / "reports"

RANDOM_STATE = 42
TARGET_RECALL = float(os.getenv("TARGET_RECALL", "0.80"))

# Seuils de segmentation du risque (probabilité de churn, en %)
RISK_HIGH = 65
RISK_MEDIUM = 35

# Liste blanche des 19 variables utilisées par les modèles.
# Les colonnes qui révèlent la cible (Churn Score, Churn Reason, Customer Status,
# Satisfaction Score, CLTV...) sont volontairement exclues pour éviter toute fuite.
FEATURES = [
    "gender",
    "seniorcitizen",
    "partner",
    "dependents",
    "tenure",
    "phoneservice",
    "multiplelines",
    "internetservice",
    "onlinesecurity",
    "onlinebackup",
    "deviceprotection",
    "techsupport",
    "streamingtv",
    "streamingmovies",
    "contract",
    "paperlessbilling",
    "paymentmethod",
    "monthlycharges",
    "totalcharges",
]


def get_connection_string() -> str:
    """Construit la chaîne SQLAlchemy de SQL Server à partir des variables d'environnement."""
    server = os.getenv("DB_SERVER")
    database = os.getenv("DB_NAME", "Telco_DW")
    driver = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server").replace(" ", "+")
    if not server:
        raise RuntimeError("DB_SERVER n'est pas défini : copiez .env.example en .env et complétez-le.")

    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    if user and password:
        return f"mssql+pyodbc://{user}:{password}@{server}/{database}?driver={driver}"
    return f"mssql+pyodbc://@{server}/{database}?driver={driver}&trusted_connection=yes"


def load_raw(path: str | Path | None = None) -> pd.DataFrame:
    """Charge le fichier CSV brut (structure du jeu IBM Telco Customer Churn)."""
    return pd.read_csv(path or DATA_PATH)


def prepare_ml(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Nettoie les données et renvoie (X encodé, y) pour la modélisation."""
    data = df.copy()
    data.columns = [c.strip().lower() for c in data.columns]

    data["totalcharges"] = pd.to_numeric(data["totalcharges"], errors="coerce")
    data["totalcharges"] = data["totalcharges"].fillna(data["totalcharges"].median())

    y = data["churn"].apply(
        lambda v: 1 if str(v).strip().lower() in {"yes", "1", "true", "churned"} else 0
    )
    X = pd.get_dummies(data[[c for c in FEATURES if c in data.columns]], drop_first=True)
    return X.astype(float), y.astype(int)
