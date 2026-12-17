# Tableau de bord Power BI

Le fichier `.pbix` n'est pas publié, car il embarque l'intégralité des données. Cette page décrit le modèle, les mesures DAX et les trois pages du rapport. Les captures proviennent du jeu public IBM, et le détail client est masqué.

## Modèle de données

- **Source DW** : les 6 tables de `Telco_DW` (SQL Server), importées via `Sql.Database(<serveur>, "Telco_DW")`
- **Source ML** : `churn_predictions.csv`, produit par `src/score.py`
- **Relations** : `Fact_Abonnement` → 5 dimensions (plusieurs-à-un, filtrage simple), sur `customerID`, `id_localisation`, `id_contrat`, `id_services` et `id_statut_churn`
- **Power Query** : remplacement de `Oui`/`Non` par `Yes`/`No` dans `Dim_Client[SeniorCitizen]`

![Schéma du data warehouse](schema_data_warehouse.png)

## Mesures DAX

### Table `_Mesures` (data warehouse)

```dax
Total Clients = DISTINCTCOUNT(Fact_Abonnement[customerID])

Clients Churn = CALCULATE([Total Clients], Fact_Abonnement[Churn_Flag] = 1)

Taux de Churn = DIVIDE([Clients Churn], [Total Clients], 0)

Revenu Perdu Churn = CALCULATE(SUM(Fact_Abonnement[MonthlyCharges]), Fact_Abonnement[Churn_Flag] = 1)

Satisfaction Moyenne = AVERAGE(Fact_Abonnement[Satisfaction_Score])

Ancienneté Moyenne = AVERAGE(Fact_Abonnement[tenure])
```

### Table `Mesures DAX ML` (prédictions)

```dax
% Clients Risque Eleve =
DIVIDE(
    CALCULATE(COUNTROWS(telco_churn_predictions), telco_churn_predictions[Risk_Level] = "Risque Élevé"),
    COUNTROWS(telco_churn_predictions),
    0
)

CA Menacé =
CALCULATE(SUM(telco_churn_predictions[MonthlyCharges]), telco_churn_predictions[Risk_Level] = "Risque Élevé")
```

`Revenu Perdu Churn` et `CA Menacé` additionnent des `MonthlyCharges` : ce sont des revenus **mensuels récurrents** (MRR), perdus ou menacés.

## Pages du rapport

### 1. Analyse d'attrition
Cartes : Total Clients, Clients Churn, Taux de Churn, Revenu Perdu Churn, Satisfaction Moyenne.
Visuels : motifs de résiliation, résiliations par technologie Internet, taux de churn par type de contrat.
Filtres : ville, profil senior, mode de paiement.

![Analyse d'attrition](dashboard_attrition.png)

### 2. Analyse globale du parc clients
Cartes : Total Clients, Revenu Total, Ancienneté Moyenne.
Visuels : profil des clients (genre et situation maritale), carte des abonnés par ville, abonnements par service et par offre.

![Analyse globale](dashboard_analyse_globale.png)

### 3. Prédictions ML et anti-attrition
Cartes : clients à risque élevé, taux de risque élevé, CA menacé (MRR).
Visuels : répartition par niveau de risque, risque par type de contrat, liste des clients triable par probabilité de churn (masquée ici).

![Prédictions ML](dashboard_predictions_ml.png)
