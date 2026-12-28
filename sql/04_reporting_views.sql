/* Monthly profit and loss by organisation. Adjustment batches have their own rows through PostingType. */
CREATE OR ALTER VIEW fin.vw_ProfitAndLoss AS
WITH lines AS
(
    SELECT f.BasisName, f.Scenario, f.PeriodKey, p.FinancialYear, p.FinancialMonth, f.PostingType, f.OrganizationKey,
           SUM(CASE WHEN a.SectionOrder = 1 THEN f.Amount ELSE 0 END) AS GrossSales,
           SUM(CASE WHEN a.SectionOrder = 2 THEN f.Amount ELSE 0 END) AS ReturnsAndDiscounts,
           SUM(CASE WHEN a.SectionOrder = 3 THEN f.Amount ELSE 0 END) AS CostOfSales,
           SUM(CASE WHEN a.SectionOrder = 4 THEN f.Amount ELSE 0 END) AS OperatingExpenses,
           SUM(CASE WHEN a.SectionOrder = 5 THEN f.Amount * f.ProfitSign ELSE 0 END) AS OtherIncomeAndExpense,
           SUM(CASE WHEN a.SectionOrder = 6 THEN f.Amount ELSE 0 END) AS Taxes
    FROM fin.vw_FactByBasis AS f
    JOIN fin.DimAccount AS a ON a.AccountKey = f.AccountKey
    JOIN fin.DimPeriod AS p ON p.PeriodKey = f.PeriodKey
    GROUP BY f.BasisName, f.Scenario, f.PeriodKey, p.FinancialYear, p.FinancialMonth, f.PostingType, f.OrganizationKey
)
SELECT l.*,
       l.GrossSales - l.ReturnsAndDiscounts AS NetRevenue,
       l.GrossSales - l.ReturnsAndDiscounts - l.CostOfSales AS GrossProfit,
       l.GrossSales - l.ReturnsAndDiscounts - l.CostOfSales - l.OperatingExpenses AS OperatingProfit,
       l.GrossSales - l.ReturnsAndDiscounts - l.CostOfSales - l.OperatingExpenses + l.OtherIncomeAndExpense - l.Taxes AS NetIncome
FROM lines AS l;
GO
/* Budget variance at the lowest common grain, only for months with a budget.
   ProfitImpact is positive when the variance is favourable, whatever the account type.
   An account without any budget keeps NULL in Budget, Variance and ProfitImpact and is reported as 'No budget'. */
CREATE OR ALTER VIEW fin.vw_BudgetVariance AS
WITH cells AS
(
    SELECT f.BasisName, f.PeriodKey, f.OrganizationKey, f.DepartmentKey, f.AccountKey, f.ProfitSign,
           SUM(CASE WHEN f.Scenario = N'Actual' THEN f.Amount END) AS Actual,
           SUM(CASE WHEN f.Scenario = N'Budget' THEN f.Amount END) AS Budget
    FROM fin.vw_FactByBasis AS f
    JOIN fin.DimPeriod AS p ON p.PeriodKey = f.PeriodKey
    WHERE p.HasBudget = 1 AND f.PostingType = N'Monthly posting'
    GROUP BY f.BasisName, f.PeriodKey, f.OrganizationKey, f.DepartmentKey, f.AccountKey, f.ProfitSign
)
SELECT c.*,
       c.Actual - c.Budget AS Variance,
       (c.Actual - c.Budget) * c.ProfitSign AS ProfitImpact,
       CASE WHEN c.Budget IS NULL THEN N'No budget'
            WHEN c.Actual IS NULL THEN N'No actual'
            WHEN (c.Actual - c.Budget) * c.ProfitSign > 0 THEN N'Favourable'
            WHEN (c.Actual - c.Budget) * c.ProfitSign < 0 THEN N'Unfavourable'
            ELSE N'On budget' END AS VarianceStatus
FROM cells AS c;
GO
/* Year on year for the same financial month. An organisation is like-for-like when it has monthly postings in both. */
CREATE OR ALTER VIEW fin.vw_YearOnYear AS
SELECT c.BasisName, c.PeriodKey, c.FinancialYear, c.FinancialMonth, c.OrganizationKey,
       c.NetRevenue, c.GrossProfit, c.OperatingExpenses, c.OperatingProfit,
       p.NetRevenue AS PriorNetRevenue, p.GrossProfit AS PriorGrossProfit,
       p.OperatingExpenses AS PriorOperatingExpenses, p.OperatingProfit AS PriorOperatingProfit,
       CASE WHEN p.OrganizationKey IS NULL THEN 0 ELSE 1 END AS IsLikeForLike
FROM fin.vw_ProfitAndLoss AS c
LEFT JOIN fin.vw_ProfitAndLoss AS p
       ON p.BasisName = c.BasisName AND p.OrganizationKey = c.OrganizationKey AND p.Scenario = c.Scenario
      AND p.PostingType = c.PostingType AND p.FinancialMonth = c.FinancialMonth AND p.FinancialYear = c.FinancialYear - 1
WHERE c.Scenario = N'Actual' AND c.PostingType = N'Monthly posting';
GO
/* Running totals within each financial year. Budget stays NULL in years without a budget. */
CREATE OR ALTER VIEW fin.vw_YearToDate AS
WITH months AS
(
    SELECT l.BasisName, l.FinancialYear, l.FinancialMonth, l.PeriodKey,
           SUM(CASE WHEN l.Scenario = N'Actual' THEN l.NetRevenue END) AS ActualRevenue,
           SUM(CASE WHEN l.Scenario = N'Budget' THEN l.NetRevenue END) AS BudgetRevenue,
           SUM(CASE WHEN l.Scenario = N'Actual' THEN l.OperatingProfit END) AS ActualProfit,
           SUM(CASE WHEN l.Scenario = N'Budget' THEN l.OperatingProfit END) AS BudgetProfit
    FROM fin.vw_ProfitAndLoss AS l
    WHERE l.PostingType = N'Monthly posting'
    GROUP BY l.BasisName, l.FinancialYear, l.FinancialMonth, l.PeriodKey
)
SELECT m.BasisName, m.FinancialYear, m.FinancialMonth, m.PeriodKey,
       SUM(m.ActualRevenue) OVER (PARTITION BY m.BasisName, m.FinancialYear ORDER BY m.FinancialMonth ROWS UNBOUNDED PRECEDING) AS YtdActualRevenue,
       SUM(m.BudgetRevenue) OVER (PARTITION BY m.BasisName, m.FinancialYear ORDER BY m.FinancialMonth ROWS UNBOUNDED PRECEDING) AS YtdBudgetRevenue,
       SUM(m.ActualProfit)  OVER (PARTITION BY m.BasisName, m.FinancialYear ORDER BY m.FinancialMonth ROWS UNBOUNDED PRECEDING) AS YtdActualProfit,
       SUM(m.BudgetProfit)  OVER (PARTITION BY m.BasisName, m.FinancialYear ORDER BY m.FinancialMonth ROWS UNBOUNDED PRECEDING) AS YtdBudgetProfit
FROM months AS m;
GO
/* Budget year under three currency treatments: stored values, the reported estimate, and full conversion of Canada's budget. */
CREATE OR ALTER VIEW fin.vw_CurrencySensitivity AS
WITH totals AS
(
SELECT t.Treatment, f.Scenario,
       SUM(CASE WHEN a.SectionOrder <= 2 THEN f.AmountStored * f.ProfitSign * t.r ELSE 0 END) AS NetRevenue,
       SUM(CASE WHEN a.SectionOrder <= 3 THEN f.AmountStored * f.ProfitSign * t.r ELSE 0 END) AS GrossProfit,
       SUM(CASE WHEN a.SectionOrder = 4 THEN f.AmountStored * t.r ELSE 0 END) AS OperatingExpenses,
       SUM(f.AmountStored * f.ProfitSign * t.r) AS OperatingProfit
FROM fin.FactFinance AS f
JOIN fin.DimAccount AS a ON a.AccountKey = f.AccountKey
JOIN fin.DimPeriod AS p ON p.PeriodKey = f.PeriodKey
JOIN (SELECT o.OrganizationKey, s.Scenario, k.SectionOrder, v.Treatment,
             CASE v.Treatment WHEN N'1 Stored values (mixed)' THEN 1.0
                  WHEN N'3 All Canadian budgets converted' THEN o.UsdPerUnit
                  ELSE CASE WHEN s.Scenario = N'Budget' AND k.SectionOrder = 4 AND o.OrganizationKey = 8 THEN 1.0 ELSE o.UsdPerUnit END END AS r
      FROM fin.DimOrganization AS o
      CROSS JOIN (VALUES (N'Actual'), (N'Budget')) AS s (Scenario)
      CROSS JOIN (VALUES (1), (2), (3), (4)) AS k (SectionOrder)
      CROSS JOIN (VALUES (N'1 Stored values (mixed)'), (N'2 Estimated USD (reported)'), (N'3 All Canadian budgets converted')) AS v (Treatment)) AS t
  ON t.OrganizationKey = f.OrganizationKey AND t.Scenario = f.Scenario AND t.SectionOrder = a.SectionOrder
WHERE p.HasBudget = 1 GROUP BY t.Treatment, f.Scenario
)
SELECT a.Treatment, a.NetRevenue AS ActualRevenue, b.NetRevenue AS BudgetRevenue, a.NetRevenue - b.NetRevenue AS RevenueVariance,
       a.GrossProfit AS ActualGrossProfit, b.GrossProfit AS BudgetGrossProfit,
       a.OperatingExpenses AS ActualExpenses, b.OperatingExpenses AS BudgetExpenses, a.OperatingExpenses - b.OperatingExpenses AS ExpenseVariance,
       a.OperatingProfit AS ActualProfit, b.OperatingProfit AS BudgetProfit, a.OperatingProfit - b.OperatingProfit AS ProfitVariance,
       (a.OperatingProfit - b.OperatingProfit) / b.OperatingProfit AS ProfitVariancePct
FROM totals AS a
JOIN totals AS b ON b.Treatment = a.Treatment AND b.Scenario = N'Budget'
WHERE a.Scenario = N'Actual';
GO
/* FY2014 projection by month: FY2013 actuals moved forward with the assumptions in fin.ProjectionAssumption. */
CREATE OR ALTER VIEW fin.vw_Projection AS
WITH base AS
(
    SELECT l.BasisName, l.FinancialMonth, SUM(l.NetRevenue) AS NetRevenue, SUM(l.GrossProfit) AS GrossProfit, SUM(l.OperatingExpenses) AS OperatingExpenses
    FROM fin.vw_ProfitAndLoss AS l
    WHERE l.Scenario = N'Actual' AND l.PostingType = N'Monthly posting' AND l.FinancialYear = 2013
    GROUP BY l.BasisName, l.FinancialMonth
), projected AS
(
    SELECT b.BasisName, a.ScenarioKey, a.ScenarioName, b.FinancialMonth,
           b.NetRevenue * (1 + a.RevenueGrowth) AS NetRevenue,
           b.NetRevenue * (1 + a.RevenueGrowth) * (b.GrossProfit / b.NetRevenue + a.GrossMarginChange) AS GrossProfit,
           b.OperatingExpenses * (1 + a.ExpenseGrowth) AS OperatingExpenses
    FROM base AS b
    CROSS JOIN fin.ProjectionAssumption AS a
)
SELECT p.*, p.GrossProfit - p.OperatingExpenses AS OperatingProfit
FROM projected AS p;
GO
/* Flat source for the Excel workbook: one row per P&L posting with names instead of keys. */
CREATE OR ALTER VIEW fin.vw_ExcelData AS
SELECT f.PeriodKey, p.PeriodStart AS PeriodMonth, p.FinancialYear, p.FinancialMonth, f.PostingType, f.Scenario,
       o.OrganizationName AS Organisation, d.DepartmentName AS Department,
       a.SectionOrder, a.StatementSection AS Section, a.AccountGroup, a.AccountName AS Account,
       f.AmountUsd, f.AmountStored, f.AmountUsd * f.ProfitSign AS ProfitUsd, f.AmountStored * f.ProfitSign AS ProfitStored
FROM fin.FactFinance AS f
JOIN fin.DimPeriod AS p ON p.PeriodKey = f.PeriodKey
JOIN fin.DimOrganization AS o ON o.OrganizationKey = f.OrganizationKey
JOIN fin.DimDepartment AS d ON d.DepartmentKey = f.DepartmentKey
JOIN fin.DimAccount AS a ON a.AccountKey = f.AccountKey;
GO
/* Totals calculated in SQL, used by the Checks sheet of the workbook. */
CREATE OR ALTER VIEW fin.vw_ControlTotals AS
SELECT l.BasisName, l.Scenario, l.FinancialYear, l.PostingType, SUM(l.NetRevenue) AS NetRevenue, SUM(l.GrossProfit) AS GrossProfit,
       SUM(l.OperatingExpenses) AS OperatingExpenses, SUM(l.OperatingProfit) AS OperatingProfit, SUM(l.NetIncome) AS NetIncome
FROM fin.vw_ProfitAndLoss AS l
GROUP BY l.BasisName, l.Scenario, l.FinancialYear, l.PostingType;
GO
