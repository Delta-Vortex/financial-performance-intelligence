DROP TABLE IF EXISTS fin.FactFinance;
GO
/* One row per source P&L posting. Balance sheet and statistical accounts are left out by the account join.
   AmountUsd is an estimate based on inferred rates. AmountStored is the source value, unchanged. */
SELECT f.FinanceKey,
       f.DateKey,
       p.PeriodKey,
       p.PostingType,
       f.OrganizationKey,
       f.DepartmentGroupKey AS DepartmentKey,
       f.AccountKey,
       s.ScenarioName AS Scenario,
       f.Amount AS AmountStored,
       f.Amount * CASE WHEN f.ScenarioKey = 2 AND e.UsdPerUnit IS NOT NULL THEN e.UsdPerUnit ELSE o.UsdPerUnit END AS AmountUsd,
       a.ProfitSign
INTO fin.FactFinance
FROM dbo.FactFinance AS f
JOIN dbo.DimScenario AS s ON s.ScenarioKey = f.ScenarioKey
JOIN fin.DimAccount AS a ON a.AccountKey = f.AccountKey
JOIN fin.DimOrganization AS o ON o.OrganizationKey = f.OrganizationKey
JOIN fin.PostingDate AS p ON p.DateKey = f.DateKey
LEFT JOIN fin.BudgetCurrencyException AS e ON e.OrganizationKey = f.OrganizationKey AND e.StatementSection = a.StatementSection;
GO
CREATE UNIQUE CLUSTERED INDEX IX_FactFinance ON fin.FactFinance (FinanceKey);
GO
/* The same facts once per reporting basis, for analysis in T-SQL. Always filter or group by BasisName. */
CREATE OR ALTER VIEW fin.vw_FactByBasis AS
SELECT b.BasisName, f.PeriodKey, f.PostingType, f.OrganizationKey, f.DepartmentKey, f.AccountKey, f.Scenario, f.ProfitSign,
       CASE WHEN b.BasisKey = 1 THEN f.AmountUsd ELSE f.AmountStored END AS Amount
FROM fin.FactFinance AS f
CROSS JOIN fin.ReportingBasis AS b;
GO
