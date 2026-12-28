/* Creates the reporting schema and the tables that hold every assumption.
   The Microsoft sample tables in dbo are never changed. */
IF SCHEMA_ID(N'fin') IS NULL EXEC (N'CREATE SCHEMA fin');
GO
DROP TABLE IF EXISTS fin.CurrencyAssumption;
GO
CREATE TABLE fin.CurrencyAssumption
(
    CurrencyKey  int           NOT NULL PRIMARY KEY,
    CurrencyCode nvarchar(3)   NOT NULL,
    UsdPerUnit   decimal(9, 4) NOT NULL,
    Basis        nvarchar(200) NOT NULL
);
GO
INSERT INTO fin.CurrencyAssumption (CurrencyKey, CurrencyCode, UsdPerUnit, Basis) VALUES
    (100, N'USD', 1.0000, N'Reporting currency'),
    (19,  N'CAD', 0.6600, N'Inferred from the stored amounts, not documented in the source'),
    (36,  N'EUR', 0.9400, N'Inferred from the stored amounts, not documented in the source'),
    (6,   N'AUD', 0.5700, N'Inferred from the stored amounts, not documented in the source');
GO
DROP TABLE IF EXISTS fin.BudgetCurrencyException;
GO
/* Budget lines that already appear to be in USD, although the organisation's actuals are not. */
CREATE TABLE fin.BudgetCurrencyException
(
    OrganizationKey  int           NOT NULL,
    StatementSection nvarchar(50)  NOT NULL,
    UsdPerUnit       decimal(9, 4) NOT NULL,
    Basis            nvarchar(200) NOT NULL,
    PRIMARY KEY (OrganizationKey, StatementSection)
);
GO
INSERT INTO fin.BudgetCurrencyException (OrganizationKey, StatementSection, UsdPerUnit, Basis) VALUES
    (8, N'Operating expenses', 1.0000, N'Canadian expense budget is in line with actuals only if it is already in USD');
GO
DROP TABLE IF EXISTS fin.ReportingBasis;
GO
CREATE TABLE fin.ReportingBasis
(
    BasisKey  int          NOT NULL PRIMARY KEY,
    BasisName nvarchar(30) NOT NULL
);
GO
INSERT INTO fin.ReportingBasis (BasisKey, BasisName) VALUES (1, N'Estimated USD'), (2, N'Stored values');
GO
DROP TABLE IF EXISTS fin.ProjectionAssumption;
GO
/* Assumptions for the FY2014 projection. They are choices for this simulation, not source data and not a budget.
   Base: revenue and expense growth of the six North American divisions in FY2013, rounded, with an unchanged gross margin.
   Optimistic: 5 points more revenue growth, 1 point more gross margin, and expenses growing only as fast as base revenue.
   Pessimistic: no revenue growth, 2 points less gross margin, and expenses growing as in the base case. */
CREATE TABLE fin.ProjectionAssumption
(
    ScenarioKey       int           NOT NULL PRIMARY KEY,
    ScenarioName      nvarchar(20)  NOT NULL,
    RevenueGrowth     decimal(6, 4) NOT NULL,
    GrossMarginChange decimal(6, 4) NOT NULL,
    ExpenseGrowth     decimal(6, 4) NOT NULL
);
GO
INSERT INTO fin.ProjectionAssumption (ScenarioKey, ScenarioName, RevenueGrowth, GrossMarginChange, ExpenseGrowth) VALUES
    (1, N'Base',        0.0750,  0.0000, 0.1400),
    (2, N'Optimistic',  0.1250,  0.0100, 0.0750),
    (3, N'Pessimistic', 0.0000, -0.0200, 0.1400);
GO
