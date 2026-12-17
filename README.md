# Prédiction du churn client : solution BI et Machine Learning pour un opérateur télécom

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![SQL Server](https://img.shields.io/badge/SQL%20Server-Data%20Warehouse-red) ![XGBoost](https://img.shields.io/badge/ML-XGBoost%20%7C%20scikit--learn-orange) ![Power BI](https://img.shields.io/badge/Power%20BI-Dashboard-yellow) ![License: MIT](https://img.shields.io/badge/License-MIT-green)

Solution de bout en bout qui repère les clients susceptibles de résilier leur abonnement et chiffre le revenu menacé. Elle couvre l'alimentation d'un data warehouse SQL Server, des modèles de Machine Learning et un tableau de bord Power BI destiné aux équipes marketing et rétention.

## Contexte

J'ai réalisé ce projet pendant mon **stage ingénieur au département Data & Analytics de Tunisie Telecom** (août–septembre 2026). Le sujet demandait de concevoir individuellement une solution BI complète : data warehouse, ETL, tableaux de bord et composante prédictive, le tout piloté en Scrum.

> **Données.** Ce dépôt ne contient aucune donnée de Tunisie Telecom. La démarche a été développée sur le jeu public **IBM Telco Customer Churn** (7 043 clients d'un opérateur fictif, 52 variables), et tous les résultats chiffrés ci-dessous viennent de ce jeu. Pour respecter ses conditions de diffusion, il n'est pas redistribué ici. Le dépôt fournit à la place un **jeu 100 % fictif** de 1 000 lignes (`data/sample_churn.csv`), avec les mêmes colonnes et les mêmes types, pour que tout le code tourne immédiatement.

## Architecture

```mermaid
flowchart LR
    A[CSV source<br/>52 variables] -->|ETL Python<br/>pandas + SQLAlchemy| B[(SQL Server<br/>Telco_DW<br/>schéma en étoile)]
    A -->|Préparation<br/>19 variables| C[Modèles ML<br/>LogReg · RF · XGBoost]
    C -->|Scoring + seuil<br/>+ segmentation| D[churn_predictions.csv]
    B --> E[Power BI<br/>3 pages · 8 mesures DAX]
    D --> E
```

| Étape | Script | Rôle |
|---|---|---|
| Modélisation | `sql/create_dw.sql` | Data warehouse en étoile : `Fact_Abonnement` et 5 dimensions (Client, Localisation, Contrat, Services, Statut churn) |
| ETL | `src/etl_load_dw.py` | Nettoyage, construction des dimensions et de la table de faits, chargement dans SQL Server |
| Modélisation ML | `src/train_evaluate.py` | Comparaison de 3 modèles, validation croisée, choix du seuil, évaluation sur un jeu de test |
| Scoring | `src/score.py` | Probabilité de churn, prédiction et niveau de risque pour chaque client |
| Restitution | Power BI | Analyse d'attrition, vue globale du parc, prédictions ML (voir [`docs/dashboard.md`](docs/dashboard.md)) |

![Schéma du data warehouse](docs/schema_data_warehouse.png)

## Démarche CRISP-DM

1. **Compréhension métier.** Acquérir un client coûte plus cher que d'en retenir un. L'objectif est donc de détecter tôt les clients à risque pour cibler les actions de rétention, et de chiffrer le revenu mensuel menacé.
2. **Compréhension des données.** 7 043 clients, taux de churn de 26,5 %. Les données couvrent la démographie, les services souscrits, le contrat, la facturation et les motifs de départ.
3. **Préparation.**
   - `TotalCharges` est converti en nombre, et les valeurs manquantes sont remplacées par la médiane.
   - Les variables catégorielles sont encodées en one-hot.
   - **Une liste blanche de 19 variables évite toute fuite de la cible.** Les colonnes connues seulement après le départ ou dérivées de la cible (`Churn Score`, `Churn Reason`, `Customer Status`, `Satisfaction Score`, `CLTV`) sont exclues.
4. **Modélisation.** Trois modèles sont comparés : régression logistique (avec standardisation), Random Forest et XGBoost. Le découpage 80/20 est stratifié, avec validation croisée en 5 plis sur la partie entraînement.
5. **Évaluation.** Le ROC-AUC mesure la capacité de classement. Le Recall, la précision et le F1 sont calculés au seuil retenu, sur un jeu de test utilisé une seule fois.
6. **Déploiement.** Le scoring de tous les clients est exporté vers Power BI.

## Résultats (jeu IBM, jeu de test de 1 409 clients)

> **Résultat obtenu pendant le stage.** Sur les données réelles de Tunisie Telecom (non publiées pour des raisons de confidentialité), le modèle retenu atteignait un **Recall de 84 %**. Les chiffres ci-dessous proviennent du jeu public IBM, sur lequel la même démarche a été reproduite pour pouvoir être partagée.

| Modèle | ROC-AUC (CV 5 plis) | ROC-AUC (test) | Recall @ 0,5 | Recall @ seuil choisi | Précision @ seuil choisi |
|---|---|---|---|---|---|
| Régression logistique | 0,846 | 0,842 | 56,7 % | **79,4 %** | 50,8 % |
| Random Forest | 0,844 | 0,842 | 52,9 % | **81,8 %** | 51,3 % |
| XGBoost | 0,844 | 0,842 | 53,2 % | **78,6 %** | 50,7 % |

![Courbes ROC](docs/roc_curves_ibm.png)

### Choix du seuil de décision

Au seuil par défaut de 0,5, les modèles ne détectent qu'environ **un client partant sur deux**. Or, en rétention, **rater un client qui part coûte plus cher qu'une offre envoyée à un client qui serait resté**.

Le seuil est donc choisi sur les probabilités **hors-pli de la validation croisée**, et non sur le jeu de test : c'est le seuil le plus élevé qui atteint un Recall d'au moins 80 %. Il est d'environ **0,26** pour les trois modèles.

Résultat : le Recall passe d'environ 55 % à environ 80 %, en échange d'une précision d'environ 51 %. Concrètement, une alerte sur deux concerne un vrai départ. La cible de Recall se règle avec `TARGET_RECALL` dans le fichier `.env`.

Les trois modèles obtiennent des performances très proches. La régression logistique est retenue par défaut, car elle a le meilleur ROC-AUC en validation croisée et reste la plus simple à expliquer au métier.

## Indicateurs clés (KPI)

| KPI | Définition | Valeur (jeu IBM) |
|---|---|---|
| Taux de churn | Clients partis / total des clients | 26,5 % (1 869 sur 7 043) |
| Revenu perdu (MRR) | Somme des `MonthlyCharges` des clients partis | 139,1 k$ / mois |
| MRR à risque | Somme des `MonthlyCharges` des clients à risque élevé | environ 63 k$ / mois |
| Segmentation du risque | Probabilité ≥ 65 % : **élevé** · 35 à 65 % : **moyen** · < 35 % : **faible** | 755 / 1 594 / 4 694 clients |

Les mesures DAX et les captures du tableau de bord sont décrites dans [`docs/dashboard.md`](docs/dashboard.md).

![Page Prédictions ML](docs/dashboard_predictions_ml.png)

## Structure du dépôt

```
churn-prediction-telecom/
├── data/
│   ├── generate_sample.py   # génère le jeu fictif
│   └── sample_churn.csv     # 1 000 clients fictifs (52 colonnes)
├── docs/
│   ├── dashboard.md         # pages Power BI, mesures DAX, modèle de données
│   └── *.png                # captures (détail client masqué), schéma, courbes ROC
├── sql/
│   └── create_dw.sql        # création du data warehouse Telco_DW
├── src/
│   ├── config.py            # configuration (variables d'environnement) et préparation
│   ├── etl_load_dw.py       # ETL CSV -> SQL Server
│   ├── train_evaluate.py    # comparaison des modèles et choix du seuil
│   └── score.py             # scoring et segmentation du risque
├── .env.example
├── requirements.txt
└── LICENSE
```

## Installation

```bash
git clone https://github.com/bahaarbi/churn-prediction-telecom.git
cd churn-prediction-telecom
python -m venv .venv
# Windows : .venv\Scripts\activate    |    Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # Windows : copy .env.example .env
```

## Exécution

```bash
# 1. (Optionnel) Régénérer le jeu fictif
python data/generate_sample.py --rows 1000

# 2. ETL : sans SQL Server, les tables du schéma en étoile sont exportées dans output/dw/
python src/etl_load_dw.py --dry-run
#    Avec SQL Server : exécuter sql/create_dw.sql, renseigner .env, puis
python src/etl_load_dw.py

# 3. Entraînement, comparaison et choix du seuil  -> reports/metrics.json, reports/roc_curves.png
python src/train_evaluate.py

# 4. Scoring et segmentation  -> output/churn_predictions.csv (source de Power BI)
python src/score.py
```

**Reproduire les résultats ci-dessus.** Téléchargez le jeu IBM Telco Customer Churn (version 11.1.3+, avec les colonnes `Churn Score`, `CLTV`, `Satisfaction Score`…) depuis le [blog IBM Samples](https://community.ibm.com/community/user/businessanalytics/blogs/steven-macko/2019/07/11/telco-customer-churn-1113). Placez-le dans `data/`, puis lancez les scripts avec `--data data/<fichier>.csv` ou réglez `DATA_PATH` dans `.env`. Sur le jeu fictif, les scores sont différents : il sert seulement à vérifier que la chaîne fonctionne.

## Technologies

- **Base de données** : SQL Server, SSMS, schéma en étoile
- **ETL et data** : Python, pandas, SQLAlchemy, pyodbc
- **Machine Learning** : scikit-learn (régression logistique, Random Forest), XGBoost
- **BI** : Power BI Desktop, Power Query, DAX
- **Méthode** : CRISP-DM, Scrum

## Pistes d'amélioration

- Ajouter des variables d'usage récentes (consommation, appels au service client, incidents réseau), absentes du jeu public.
- Expliquer les prédictions client par client avec SHAP, pour personnaliser les actions de rétention.
- Choisir le seuil selon le coût réel d'une action de rétention et le revenu d'un client retenu.
- Planifier l'ETL et le scoring (SQL Server Agent ou Airflow) et publier le rapport sur Power BI Service.

## Auteur

**Bahaeddine Arbi**, élève ingénieur ERP & BI à ESPRIT (Tunisie) · [GitHub](https://github.com/bahaarbi)

Licence MIT pour le code. Le jeu IBM Telco Customer Churn reste soumis à ses propres conditions d'utilisation.
