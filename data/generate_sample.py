"""Génère un jeu de données 100 % FICTIF : data/sample_churn.csv.

Il reprend les 52 colonnes et les types du jeu public IBM « Telco Customer Churn »,
pour que l'ETL, l'entraînement et le scoring tournent de bout en bout.
Aucune ligne ne correspond à un client réel : toutes les valeurs sont tirées au
hasard (graine fixe), avec quelques tendances réalistes (contrat mensuel, fibre et
faible ancienneté augmentent le churn) pour que les modèles aient un signal à apprendre.

Usage : python data/generate_sample.py [--rows 1000] [--seed 42]
"""
from __future__ import annotations

import argparse
import string
from pathlib import Path

import numpy as np
import pandas as pd

CITIES = {  # ville fictive -> (code postal, latitude, longitude) approximatifs
    "Los Angeles": (90001, 34.05, -118.24),
    "San Diego": (92101, 32.72, -117.16),
    "San Jose": (95112, 37.34, -121.89),
    "Sacramento": (95814, 38.58, -121.49),
    "San Francisco": (94102, 37.77, -122.42),
    "Fresno": (93721, 36.74, -119.78),
    "Oakland": (94607, 37.80, -122.27),
    "Bakersfield": (93301, 35.37, -119.02),
}
CHURN_REASONS = {
    "Competitor": ["Competitor made better offer", "Competitor had better devices", "Competitor offered more data"],
    "Dissatisfaction": ["Network reliability", "Product dissatisfaction", "Service dissatisfaction"],
    "Attitude": ["Attitude of support person", "Attitude of service provider"],
    "Price": ["Price too high", "Extra data charges", "Long distance charges"],
    "Other": ["Moved", "Don't know", "Deceased"],
}


def generate(n: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    yes_no = lambda p: np.where(rng.random(n) < p, "Yes", "No")  # noqa: E731

    ids = [
        f"{rng.integers(0, 10000):04d}-{''.join(rng.choice(list(string.ascii_uppercase), 5))}"
        for _ in range(n)
    ]
    gender = rng.choice(["Male", "Female"], n)
    age = rng.integers(19, 81, n)
    senior = (age >= 65).astype(int)
    partner = yes_no(0.48)
    dependents = yes_no(0.25)
    contract = rng.choice(["Month-to-month", "One year", "Two year"], n, p=[0.55, 0.21, 0.24])
    tenure = np.where(
        contract == "Month-to-month", rng.integers(0, 40, n),
        np.where(contract == "One year", rng.integers(6, 65, n), rng.integers(12, 73, n)),
    )

    phone = yes_no(0.9)
    multiple = np.where(phone == "No", "No phone service", yes_no(0.45))
    internet = rng.choice(["Fiber optic", "DSL", "No"], n, p=[0.44, 0.34, 0.22])
    no_net = internet == "No"
    net_opt = lambda p: np.where(no_net, "No internet service", yes_no(p))  # noqa: E731
    security, backup, device, tech = net_opt(0.35), net_opt(0.4), net_opt(0.4), net_opt(0.35)
    tv, movies = net_opt(0.5), net_opt(0.5)
    paperless = yes_no(0.6)
    payment = rng.choice(
        ["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"],
        n, p=[0.34, 0.23, 0.22, 0.21],
    )

    base = np.select([internet == "Fiber optic", internet == "DSL"], [70.0, 45.0], 20.0)
    extras = sum((s == "Yes") * 5.0 for s in (security, backup, device, tech, tv, movies, multiple))
    monthly = np.round(base + extras + rng.normal(0, 3, n), 2).clip(18.25, 118.75)
    total = np.round(monthly * tenure * rng.uniform(0.95, 1.05, n), 2)

    # Probabilité de churn fictive (logistique) avec des effets plausibles
    logit = (
        -1.6
        + 1.5 * (contract == "Month-to-month") - 1.0 * (contract == "Two year")
        + 0.8 * (internet == "Fiber optic") + 0.5 * (payment == "Electronic check")
        - 0.035 * tenure + 0.4 * senior - 0.4 * (tech == "Yes") - 0.3 * (security == "Yes")
        + rng.normal(0, 0.5, n)
    )
    churned = rng.random(n) < 1 / (1 + np.exp(-logit))

    churn_score = np.where(churned, rng.integers(65, 101, n), rng.integers(5, 81, n))
    category = np.where(churned, rng.choice(list(CHURN_REASONS), n, p=[0.45, 0.17, 0.16, 0.11, 0.11]), None)
    reason = [rng.choice(CHURN_REASONS[c]) if c else None for c in category]
    status = np.where(churned, "Churned", np.where(tenure <= 3, "Joined", "Stayed"))

    city = rng.choice(list(CITIES), n)
    zip_code = np.array([CITIES[c][0] + int(rng.integers(0, 60)) for c in city])
    lat = np.round([CITIES[c][1] + rng.normal(0, 0.08) for c in city], 6)
    lon = np.round([CITIES[c][2] + rng.normal(0, 0.08) for c in city], 6)

    referrals = np.where(rng.random(n) < 0.45, rng.integers(1, 11, n), 0)
    avg_ld = np.where(phone == "Yes", np.round(rng.uniform(1, 50, n), 2), 0.0)
    avg_gb = np.where(no_net, 0, rng.integers(2, 86, n))
    refunds = np.where(rng.random(n) < 0.08, np.round(rng.uniform(1, 50, n), 2), 0.0)
    extra_data = np.where((~no_net) & (rng.random(n) < 0.1), rng.integers(1, 15, n) * 10, 0)
    total_ld = np.round(avg_ld * tenure, 2)

    df = pd.DataFrame({
        "customerID": ids,
        "gender": gender,
        "SeniorCitizen": senior,
        "Partner": partner,
        "Dependents": dependents,
        "tenure": tenure,
        "PhoneService": phone,
        "MultipleLines": multiple,
        "InternetService": internet,
        "OnlineSecurity": security,
        "OnlineBackup": backup,
        "DeviceProtection": device,
        "TechSupport": tech,
        "StreamingTV": tv,
        "StreamingMovies": movies,
        "Contract": contract,
        "PaperlessBilling": paperless,
        "PaymentMethod": payment,
        "MonthlyCharges": monthly,
        # Comme dans le jeu source : texte, vide pour les clients à 0 mois d'ancienneté
        "TotalCharges": np.where(tenure == 0, " ", total.astype(str)),
        "Churn": np.where(churned, "Yes", "No"),
        "churn_rate": churned.astype(int),
        "Churn Score": churn_score,
        "CLTV": rng.integers(2003, 6501, n),
        "Churn Reason": reason,
        "Count": 1,
        "Country": "United States",
        "State": "California",
        "City": city,
        "Zip Code": zip_code,
        "Lat Long": [f"{a}, {b}" for a, b in zip(lat, lon)],
        "Latitude": lat,
        "Longitude": lon,
        "Age": age,
        "Under 30": np.where(age < 30, "Yes", "No"),
        "Married": partner,
        "Referred a Friend": np.where(referrals > 0, "Yes", "No"),
        "Number of Referrals": referrals,
        "Offer": rng.choice(["None", "Offer A", "Offer B", "Offer C", "Offer D", "Offer E"], n,
                            p=[0.55, 0.07, 0.12, 0.06, 0.09, 0.11]),
        "Avg Monthly Long Distance Charges": avg_ld,
        "Avg Monthly GB Download": avg_gb,
        "Streaming Music": net_opt(0.35).astype(object),
        "Premium Tech Support": tech,
        "Unlimited Data": net_opt(0.67).astype(object),
        "Total Refunds": refunds,
        "Total Extra Data Charges": extra_data,
        "Total Long Distance Charges": total_ld,
        "Total Revenue": np.round(total + total_ld + extra_data - refunds, 2),
        "Satisfaction Score": np.where(churned, rng.integers(1, 4, n), rng.integers(3, 6, n)),
        "Customer Status": status,
        "Churn Score.1": churn_score,
        "Churn Category": category,
    })
    # Le jeu source utilise "No" (et non "No internet service") pour ces deux colonnes
    for col in ("Streaming Music", "Unlimited Data"):
        df[col] = df[col].replace("No internet service", "No")
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rows", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    df = generate(args.rows, args.seed)
    path = Path(__file__).resolve().parent / "sample_churn.csv"
    df.to_csv(path, index=False)
    print(f"{len(df)} lignes fictives générées -> {path} (taux de churn {df['churn_rate'].mean():.1%})")


if __name__ == "__main__":
    main()
