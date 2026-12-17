"""ETL : CSV brut -> schéma en étoile -> Data Warehouse SQL Server (Telco_DW).

Exemples :
    python src/etl_load_dw.py --dry-run   # construit les tables et les exporte en CSV dans output/dw/
    python src/etl_load_dw.py             # charge les tables dans SQL Server (variables du fichier .env)
"""
from __future__ import annotations

import argparse

import pandas as pd

from config import OUTPUT_DIR, get_connection_string, load_raw


def transform(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Nettoie les données et construit les 5 dimensions et la table de faits."""
    df = df.copy()

    # A. Nettoyage et formatage des types
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"].astype(str).str.strip(), errors="coerce").fillna(0)
    df["Offer"] = df["Offer"].fillna("Aucune")
    df["Churn Reason"] = df["Churn Reason"].fillna("Non applicable")
    df["Churn Category"] = df["Churn Category"].fillna("Non applicable")
    df["SeniorCitizen_Label"] = df["SeniorCitizen"].map({0: "Non", 1: "Oui"})
    df["Churn_Flag"] = df["Churn"].map({"Yes": 1, "No": 0}).fillna(0).astype(int)

    # B. Dimensions
    dim_client = df[[
        "customerID", "gender", "Age", "Under 30", "SeniorCitizen_Label",
        "Married", "Dependents", "Number of Referrals",
    ]].copy()
    dim_client.columns = [
        "customerID", "gender", "Age", "Under30", "SeniorCitizen",
        "Married", "Dependents", "Number_of_Referrals",
    ]

    dim_loc = df[["Zip Code", "City", "State", "Country", "Latitude", "Longitude"]].drop_duplicates().reset_index(drop=True)
    dim_loc.columns = ["Zip_Code", "City", "State", "Country", "Latitude", "Longitude"]
    dim_loc["id_localisation"] = dim_loc.index + 1

    dim_contrat = df[["Contract", "PaperlessBilling", "PaymentMethod", "Offer"]].drop_duplicates().reset_index(drop=True)
    dim_contrat.columns = ["Contract_Type", "PaperlessBilling", "PaymentMethod", "Offer"]
    dim_contrat["id_contrat"] = dim_contrat.index + 1

    service_cols = [
        "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
        "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
        "StreamingMovies", "Streaming Music", "Unlimited Data",
    ]
    dim_services = df[service_cols].drop_duplicates().reset_index(drop=True)
    dim_services.columns = [c.replace(" ", "") for c in service_cols]
    dim_services["id_services"] = dim_services.index + 1

    dim_churn = df[["Customer Status", "Churn Category", "Churn Reason"]].drop_duplicates().reset_index(drop=True)
    dim_churn.columns = ["Customer_Status", "Churn_Category", "Churn_Reason"]
    dim_churn["id_statut_churn"] = dim_churn.index + 1

    # C. Table de faits
    fact = df.rename(columns={
        "Zip Code": "Zip_Code",
        "Contract": "Contract_Type",
        "Streaming Music": "StreamingMusic",
        "Unlimited Data": "UnlimitedData",
        "Customer Status": "Customer_Status",
        "Churn Category": "Churn_Category",
        "Churn Reason": "Churn_Reason",
        "Total Revenue": "Total_Revenue",
        "Satisfaction Score": "Satisfaction_Score",
        "Churn Score": "Churn_Score",
    })
    fact = fact.merge(dim_loc, on=["Zip_Code", "City", "State", "Country", "Latitude", "Longitude"], how="left")
    fact = fact.merge(dim_contrat, on=["Contract_Type", "PaperlessBilling", "PaymentMethod", "Offer"], how="left")
    fact = fact.merge(dim_services, on=list(dim_services.columns.drop("id_services")), how="left")
    fact = fact.merge(dim_churn, on=["Customer_Status", "Churn_Category", "Churn_Reason"], how="left")

    fact_abonnement = fact[[
        "customerID", "id_localisation", "id_contrat", "id_services", "id_statut_churn",
        "tenure", "MonthlyCharges", "TotalCharges", "Total_Revenue",
        "Satisfaction_Score", "Churn_Score", "CLTV", "Churn_Flag",
    ]]

    return {
        "Dim_Client": dim_client,
        "Dim_Localisation": dim_loc,
        "Dim_Contrat": dim_contrat,
        "Dim_Services": dim_services,
        "Dim_Statut_Churn": dim_churn,
        "Fact_Abonnement": fact_abonnement,
    }


def load_to_sql(tables: dict[str, pd.DataFrame]) -> None:
    """Charge les tables dans SQL Server (les clés IDENTITY sont générées par la base)."""
    from sqlalchemy import create_engine

    engine = create_engine(get_connection_string())
    identity_keys = {
        "Dim_Localisation": "id_localisation",
        "Dim_Contrat": "id_contrat",
        "Dim_Services": "id_services",
        "Dim_Statut_Churn": "id_statut_churn",
    }
    for name, table in tables.items():
        to_load = table.drop(columns=[identity_keys[name]]) if name in identity_keys else table
        to_load.to_sql(name, con=engine, if_exists="append", index=False)
        print(f"  {name} : {len(to_load)} lignes chargées")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", help="Chemin du CSV source (par défaut DATA_PATH ou data/sample_churn.csv)")
    parser.add_argument("--dry-run", action="store_true", help="Exporte les tables en CSV au lieu de charger SQL Server")
    args = parser.parse_args()

    df = load_raw(args.data)
    print(f"Extraction : {len(df)} lignes")
    tables = transform(df)
    print("Transformation terminée")

    if args.dry_run:
        out = OUTPUT_DIR / "dw"
        out.mkdir(parents=True, exist_ok=True)
        for name, table in tables.items():
            table.to_csv(out / f"{name}.csv", index=False)
            print(f"  {name} : {len(table)} lignes -> {out / (name + '.csv')}")
    else:
        load_to_sql(tables)
        print("Alimentation du Data Warehouse terminée")


if __name__ == "__main__":
    main()
