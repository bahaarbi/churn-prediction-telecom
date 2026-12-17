-- =========================================================
-- Data Warehouse Telco_DW : schéma en étoile (SQL Server)
-- 1 table de faits (Fact_Abonnement) + 5 dimensions
-- =========================================================

CREATE DATABASE Telco_DW;
GO

USE Telco_DW;
GO

-- =========================================================
-- DIMENSIONS
-- =========================================================

-- Dimension 1 : Client
CREATE TABLE Dim_Client (
    customerID          VARCHAR(50) PRIMARY KEY,
    gender              VARCHAR(20),
    Age                 INT,
    Under30             VARCHAR(10),
    SeniorCitizen       VARCHAR(10),
    Married             VARCHAR(10),
    Dependents          VARCHAR(10),
    Number_of_Referrals INT
);

-- Dimension 2 : Localisation
CREATE TABLE Dim_Localisation (
    id_localisation INT IDENTITY(1,1) PRIMARY KEY,
    Zip_Code        VARCHAR(20),
    City            VARCHAR(100),
    State           VARCHAR(100),
    Country         VARCHAR(100),
    Latitude        FLOAT,
    Longitude       FLOAT
);

-- Dimension 3 : Contrat
CREATE TABLE Dim_Contrat (
    id_contrat       INT IDENTITY(1,1) PRIMARY KEY,
    Contract_Type    VARCHAR(50),
    PaperlessBilling VARCHAR(10),
    PaymentMethod    VARCHAR(100),
    Offer            VARCHAR(50)
);

-- Dimension 4 : Services souscrits
CREATE TABLE Dim_Services (
    id_services      INT IDENTITY(1,1) PRIMARY KEY,
    PhoneService     VARCHAR(10),
    MultipleLines    VARCHAR(50),
    InternetService  VARCHAR(50),
    OnlineSecurity   VARCHAR(50),
    OnlineBackup     VARCHAR(50),
    DeviceProtection VARCHAR(50),
    TechSupport      VARCHAR(50),
    StreamingTV      VARCHAR(50),
    StreamingMovies  VARCHAR(50),
    StreamingMusic   VARCHAR(50),
    UnlimitedData    VARCHAR(10)
);

-- Dimension 5 : Statut et motif de churn
CREATE TABLE Dim_Statut_Churn (
    id_statut_churn INT IDENTITY(1,1) PRIMARY KEY,
    Customer_Status VARCHAR(50),   -- Churned, Stayed, Joined
    Churn_Category  VARCHAR(100),
    Churn_Reason    VARCHAR(255)
);

-- =========================================================
-- TABLE DE FAITS
-- =========================================================

CREATE TABLE Fact_Abonnement (
    fact_id         INT IDENTITY(1,1) PRIMARY KEY,

    -- Clés étrangères
    customerID      VARCHAR(50) NOT NULL,
    id_localisation INT NOT NULL,
    id_contrat      INT NOT NULL,
    id_services     INT NOT NULL,
    id_statut_churn INT NOT NULL,

    -- Mesures
    tenure             INT,
    MonthlyCharges     DECIMAL(10,2),
    TotalCharges       DECIMAL(10,2),
    Total_Revenue      DECIMAL(10,2),
    Satisfaction_Score INT,
    Churn_Score        INT,
    CLTV               INT,
    Churn_Flag         INT,          -- 1 si le client est parti, 0 sinon

    CONSTRAINT FK_Fact_Client       FOREIGN KEY (customerID)      REFERENCES Dim_Client(customerID),
    CONSTRAINT FK_Fact_Localisation FOREIGN KEY (id_localisation) REFERENCES Dim_Localisation(id_localisation),
    CONSTRAINT FK_Fact_Contrat      FOREIGN KEY (id_contrat)      REFERENCES Dim_Contrat(id_contrat),
    CONSTRAINT FK_Fact_Services     FOREIGN KEY (id_services)     REFERENCES Dim_Services(id_services),
    CONSTRAINT FK_Fact_StatutChurn  FOREIGN KEY (id_statut_churn) REFERENCES Dim_Statut_Churn(id_statut_churn)
);
GO
