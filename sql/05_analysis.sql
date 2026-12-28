/* Each query is exported to validation/sql_results by scripts/run_pipeline.py. */
-- name: 01_headline_by_year
-- P&L by financial year, basis and posting type
SELECT BasisName, Scenario, FinancialYear, PostingType, SUM(GrossSales) AS GrossSales, SUM(NetRevenue) AS NetRevenue, SUM(CostOfSales) AS CostOfSales,
       SUM(GrossProfit) AS GrossProfit, SUM(OperatingExpenses) AS OperatingExpenses, SUM(OperatingProfit) AS OperatingProfit,
       SUM(OtherIncomeAndExpense) AS OtherIncomeAndExpense, SUM(Taxes) AS Taxes, SUM(NetIncome) AS NetIncome
FROM fin.vw_ProfitAndLoss GROUP BY BasisName, Scenario, FinancialYear, PostingType
ORDER BY BasisName, Scenario, FinancialYear, PostingType;
GO
-- name: 02_monthly_pl
-- Monthly P&L
SELECT BasisName, Scenario, PeriodKey, PostingType, SUM(NetRevenue) AS NetRevenue, SUM(GrossProfit) AS GrossProfit,
       SUM(OperatingExpenses) AS OperatingExpenses, SUM(OperatingProfit) AS OperatingProfit
FROM fin.vw_ProfitAndLoss GROUP BY BasisName, Scenario, PeriodKey, PostingType ORDER BY BasisName, Scenario, PeriodKey, PostingType;
GO
-- name: 03_variance_by_section
-- Budget variance by statement section
SELECT v.BasisName, a.SectionOrder, a.StatementSection, SUM(v.Actual) AS Actual, SUM(v.Budget) AS Budget, SUM(v.Variance) AS Variance, SUM(v.ProfitImpact) AS ProfitImpact
FROM fin.vw_BudgetVariance AS v JOIN fin.DimAccount AS a ON a.AccountKey = v.AccountKey
WHERE v.Budget IS NOT NULL GROUP BY v.BasisName, a.SectionOrder, a.StatementSection ORDER BY v.BasisName, a.SectionOrder;
GO
-- name: 04_variance_by_organisation
-- Budget variance by organisation
SELECT v.BasisName, o.OrganizationName, SUM(CASE WHEN a.SectionOrder <= 2 THEN v.ProfitImpact ELSE 0 END) AS RevenueImpact,
       SUM(CASE WHEN a.SectionOrder = 3 THEN v.ProfitImpact ELSE 0 END) AS CostOfSalesImpact, SUM(CASE WHEN a.SectionOrder = 4 THEN v.ProfitImpact ELSE 0 END) AS ExpenseImpact,
       SUM(v.ProfitImpact) AS OperatingProfitImpact, SUM(v.Budget * v.ProfitSign) AS BudgetOperatingProfit
FROM fin.vw_BudgetVariance AS v JOIN fin.DimAccount AS a ON a.AccountKey = v.AccountKey JOIN fin.DimOrganization AS o ON o.OrganizationKey = v.OrganizationKey
WHERE v.Budget IS NOT NULL GROUP BY v.BasisName, o.OrganizationName ORDER BY v.BasisName, OperatingProfitImpact;
GO
-- name: 05_expense_variance_by_department
-- Operating expense variance by department
SELECT v.BasisName, d.DepartmentName, SUM(v.Actual) AS Actual, SUM(v.Budget) AS Budget, SUM(v.Variance) AS Variance, SUM(v.Variance) / SUM(v.Budget) AS VariancePct
FROM fin.vw_BudgetVariance AS v JOIN fin.DimAccount AS a ON a.AccountKey = v.AccountKey JOIN fin.DimDepartment AS d ON d.DepartmentKey = v.DepartmentKey
WHERE a.SectionOrder = 4 AND v.Budget IS NOT NULL GROUP BY v.BasisName, d.DepartmentName ORDER BY v.BasisName, Variance DESC;
GO
-- name: 06_expense_variance_by_account
-- Operating expense variance by account
SELECT v.BasisName, a.AccountGroup, a.AccountName, SUM(v.Actual) AS Actual, SUM(v.Budget) AS Budget, SUM(v.Variance) AS Variance, SUM(v.Variance) / SUM(v.Budget) AS VariancePct,
       SUM(CASE WHEN v.VarianceStatus = N'Unfavourable' THEN 1 ELSE 0 END) AS UnfavourableCells, COUNT(*) AS Cells
FROM fin.vw_BudgetVariance AS v JOIN fin.DimAccount AS a ON a.AccountKey = v.AccountKey
WHERE a.SectionOrder = 4 AND v.Budget IS NOT NULL GROUP BY v.BasisName, a.AccountGroup, a.AccountName ORDER BY v.BasisName, Variance DESC;
GO
-- name: 07_growth
-- Total and like-for-like growth
SELECT y.BasisName, y.FinancialYear, x.Scope, SUM(y.NetRevenue) AS NetRevenue, SUM(y.PriorNetRevenue) AS PriorNetRevenue,
       SUM(y.OperatingExpenses) AS OperatingExpenses, SUM(y.PriorOperatingExpenses) AS PriorOperatingExpenses,
       SUM(y.OperatingProfit) AS OperatingProfit, SUM(y.PriorOperatingProfit) AS PriorOperatingProfit
FROM fin.vw_YearOnYear AS y CROSS JOIN (VALUES (0, N'Total'), (1, N'Like-for-like')) AS x (MinFlag, Scope)
WHERE y.IsLikeForLike >= x.MinFlag GROUP BY y.BasisName, y.FinancialYear, x.Scope ORDER BY y.BasisName, y.FinancialYear, x.Scope;
GO
-- name: 08_year_to_date
-- Year to date
SELECT * FROM fin.vw_YearToDate ORDER BY BasisName, PeriodKey;
GO
-- name: 09_currency_sensitivity
-- Effect of each currency treatment on the budget year
SELECT * FROM fin.vw_CurrencySensitivity ORDER BY Treatment;
GO
-- name: 10_adjustment_batches
-- Year-end adjustment batches
SELECT f.DateKey, f.PeriodKey, a.AccountName, COUNT(*) AS SourceRows, SUM(f.AmountStored) AS AmountStored, SUM(f.AmountUsd) AS AmountUsd, SUM(f.AmountUsd * f.ProfitSign) AS ProfitImpactUsd
FROM fin.FactFinance AS f JOIN fin.DimAccount AS a ON a.AccountKey = f.AccountKey
WHERE f.PostingType = N'Year-end adjustment' GROUP BY f.DateKey, f.PeriodKey, a.AccountName ORDER BY f.DateKey, a.AccountName;
GO
-- name: 11_data_quality
-- Data quality checks
SELECT N'01 FactFinance rows' AS CheckName, COUNT(*) AS Result FROM dbo.FactFinance
UNION ALL SELECT N'02 P&L rows used in reporting', COUNT(*) FROM fin.FactFinance
UNION ALL SELECT N'03 Balance sheet and statistical rows left out', COUNT(*) FROM dbo.FactFinance AS f WHERE NOT EXISTS (SELECT 1 FROM fin.DimAccount AS a WHERE a.AccountKey = f.AccountKey)
UNION ALL SELECT N'04 Rows on parent accounts', COUNT(*) FROM dbo.FactFinance AS f WHERE EXISTS (SELECT 1 FROM dbo.DimAccount AS a WHERE a.ParentAccountKey = f.AccountKey)
UNION ALL SELECT N'05 Rows on parent organisations', COUNT(*) FROM dbo.FactFinance AS f WHERE EXISTS (SELECT 1 FROM dbo.DimOrganization AS o WHERE o.ParentOrganizationKey = f.OrganizationKey)
UNION ALL SELECT N'06 Rows on Corporate, the parent department', COUNT(*) FROM fin.FactFinance WHERE DepartmentKey = 1
UNION ALL SELECT N'07 Duplicate posting keys', COUNT(*) FROM (SELECT DateKey, OrganizationKey, DepartmentGroupKey, ScenarioKey, AccountKey FROM dbo.FactFinance GROUP BY DateKey, OrganizationKey, DepartmentGroupKey, ScenarioKey, AccountKey HAVING COUNT(*) > 1) AS d
UNION ALL SELECT N'08 Zero amounts', COUNT(*) FROM dbo.FactFinance WHERE Amount = 0
UNION ALL SELECT N'09 Forecast rows', COUNT(*) FROM dbo.FactFinance WHERE ScenarioKey = 3
UNION ALL SELECT N'10 Budget cells without an actual', COUNT(*) FROM fin.vw_BudgetVariance WHERE BasisName = N'Stored values' AND Budget IS NOT NULL AND Actual IS NULL
UNION ALL SELECT N'11 Operating actual cells without a budget', COUNT(*) FROM fin.vw_BudgetVariance AS v JOIN fin.DimAccount AS a ON a.AccountKey = v.AccountKey WHERE v.BasisName = N'Stored values' AND v.Budget IS NULL AND a.SectionOrder <= 4
UNION ALL SELECT N'12 Revenue rows outside Research and Development', COUNT(*) FROM fin.FactFinance AS f JOIN fin.DimAccount AS a ON a.AccountKey = f.AccountKey WHERE a.SectionOrder <= 3 AND f.DepartmentKey <> 6
UNION ALL SELECT N'13 Months with a budget', COUNT(*) FROM fin.DimPeriod WHERE HasBudget = 1
ORDER BY CheckName;
GO
-- name: 12_posting_dates
-- Posting dates and reporting periods
SELECT * FROM fin.PostingDate ORDER BY DateKey;
GO
-- name: 13_unbudgeted_accounts
-- Operating accounts with actuals but no budget in the budget year
SELECT v.BasisName, a.AccountName, SUM(v.Actual) AS Actual FROM fin.vw_BudgetVariance AS v JOIN fin.DimAccount AS a ON a.AccountKey = v.AccountKey
WHERE v.Budget IS NULL GROUP BY v.BasisName, a.AccountName ORDER BY v.BasisName, a.AccountName;
GO
-- name: 14_monthly_drivers
-- Monthly drivers of the operating profit variance
SELECT v.BasisName, v.PeriodKey, SUM(CASE WHEN a.SectionOrder <= 2 THEN v.ProfitImpact ELSE 0 END) AS RevenueImpact, SUM(CASE WHEN a.SectionOrder = 3 THEN v.ProfitImpact ELSE 0 END) AS CostOfSalesImpact,
       SUM(CASE WHEN a.SectionOrder = 4 THEN v.ProfitImpact ELSE 0 END) AS ExpenseImpact, SUM(v.ProfitImpact) AS OperatingProfitImpact
FROM fin.vw_BudgetVariance AS v JOIN fin.DimAccount AS a ON a.AccountKey = v.AccountKey WHERE v.Budget IS NOT NULL GROUP BY v.BasisName, v.PeriodKey ORDER BY v.BasisName, v.PeriodKey;
GO
-- name: 15_projection
-- FY2014 projection, an assumption-based calculation and not a source forecast
SELECT BasisName, ScenarioKey, ScenarioName, SUM(NetRevenue) AS NetRevenue, SUM(GrossProfit) AS GrossProfit, SUM(OperatingExpenses) AS OperatingExpenses, SUM(OperatingProfit) AS OperatingProfit
FROM fin.vw_Projection GROUP BY BasisName, ScenarioKey, ScenarioName ORDER BY BasisName, ScenarioKey;
GO
