/* The prepared dimensions are stored as tables, so reports do not recalculate the hierarchies on every query.
   Run scripts/run_pipeline.py again after changing an assumption. */
DROP TABLE IF EXISTS fin.DimAccount;
GO
/* Accounts: only leaf accounts under Net Income. The sign of each account is the product of the
   source operators on the path up to Net Income, so parents are never added to their children. */
WITH tree AS
(
    SELECT a.AccountKey, a.ParentAccountKey, a.AccountKey AS SectionKey, a.AccountKey AS GroupKey,
           1 AS ProfitSign, 0 AS Depth
    FROM dbo.DimAccount AS a
    WHERE a.AccountCodeAlternateKey = 4                      -- Net Income
    UNION ALL
    SELECT c.AccountKey, c.ParentAccountKey,
           CASE WHEN t.SectionKey IN (47, 48, 49, 50) THEN c.AccountKey ELSE t.SectionKey END,
           CASE WHEN t.SectionKey IN (47, 48, 49, 50) OR t.GroupKey = t.SectionKey THEN c.AccountKey ELSE t.GroupKey END,
           t.ProfitSign * CASE WHEN c.Operator = N'-' THEN -1 ELSE 1 END,
           t.Depth + 1
    FROM dbo.DimAccount AS c
    JOIN tree AS t ON t.AccountKey = c.ParentAccountKey
)
SELECT t.AccountKey,
       a.AccountCodeAlternateKey AS AccountCode,
       CONCAT(a.AccountDescription, CASE WHEN t.AccountKey = 84 THEN N' depreciation' ELSE N'' END) AS AccountName,
       g.AccountDescription AS AccountGroup,
       s.SectionName AS StatementSection,
       s.SectionOrder,
       t.ProfitSign,
       CASE WHEN t.ProfitSign = 1 THEN N'Higher is favourable' ELSE N'Lower is favourable' END AS FavourableDirection
INTO fin.DimAccount
FROM tree AS t
JOIN dbo.DimAccount AS a ON a.AccountKey = t.AccountKey
JOIN dbo.DimAccount AS g ON g.AccountKey = t.GroupKey
JOIN (VALUES (51, 1, N'Gross sales'), (53, 2, N'Returns and discounts'), (54, 2, N'Returns and discounts'),
             (55, 3, N'Cost of sales'), (58, 4, N'Operating expenses'),
             (88, 5, N'Other income and expense'),
             (94, 6, N'Taxes')) AS s (SectionKey, SectionOrder, SectionName) ON s.SectionKey = t.SectionKey
WHERE NOT EXISTS (SELECT 1 FROM dbo.DimAccount AS child WHERE child.ParentAccountKey = t.AccountKey);
GO
CREATE UNIQUE CLUSTERED INDEX IX_DimAccount ON fin.DimAccount (AccountKey);
GO
DROP TABLE IF EXISTS fin.DimOrganization;
GO
/* Organisations: posting level only, with the reporting hierarchy flattened into columns. */
SELECT o.OrganizationKey,
       CASE WHEN o.OrganizationKey IN (3, 4, 5, 6, 7) THEN N'USA' WHEN o.OrganizationKey = 8 THEN N'Canada' ELSE o.OrganizationName END AS Country,
       CASE WHEN o.ParentOrganizationKey IN (2, 14) THEN N'North America' WHEN o.ParentOrganizationKey = 9 THEN N'Europe' ELSE N'Pacific' END AS Region,
       CASE WHEN o.OrganizationKey = 8 THEN N'Canada' ELSE REPLACE(o.OrganizationName, N' Division', N'') END AS OrganizationName,
       c.CurrencyCode,
       CAST(o.PercentageOfOwnership AS decimal(5, 2)) AS OwnershipShare,
       c.UsdPerUnit
INTO fin.DimOrganization
FROM dbo.DimOrganization AS o
JOIN fin.CurrencyAssumption AS c ON c.CurrencyKey = o.CurrencyKey
WHERE NOT EXISTS (SELECT 1 FROM dbo.DimOrganization AS child WHERE child.ParentOrganizationKey = o.OrganizationKey);
GO
CREATE UNIQUE CLUSTERED INDEX IX_DimOrganization ON fin.DimOrganization (OrganizationKey);
GO
DROP TABLE IF EXISTS fin.DimDepartment;
GO
/* Departments: Corporate is the parent of the other six and also carries its own postings. */
SELECT d.DepartmentGroupKey AS DepartmentKey,
       CASE WHEN d.ParentDepartmentGroupKey IS NULL THEN N'Corporate (direct)' ELSE d.DepartmentGroupName END AS DepartmentName
INTO fin.DimDepartment
FROM dbo.DimDepartmentGroup AS d;
GO
CREATE UNIQUE CLUSTERED INDEX IX_DimDepartment ON fin.DimDepartment (DepartmentKey);
GO
DROP TABLE IF EXISTS fin.PostingDate;
GO
/* Posting dates mapped to reporting periods.
   A posting on day 1 belongs to the preceding month. A date without any sales posting is an adjustment batch. */
WITH dates AS
(
    SELECT f.DateKey,
           MAX(CASE WHEN f.AccountKey = 101 THEN 1 ELSE 0 END) AS HasSales,
           COUNT(*) AS SourceRows
    FROM dbo.FactFinance AS f
    GROUP BY f.DateKey
), mapped AS
(
    SELECT d.DateKey, d.SourceRows, x.FullDateAlternateKey AS PostingDate, d.HasSales,
           CASE WHEN DAY(x.FullDateAlternateKey) = 1 THEN DATEADD(day, -1, x.FullDateAlternateKey) ELSE x.FullDateAlternateKey END AS PeriodDate
    FROM dates AS d
    JOIN dbo.DimDate AS x ON x.DateKey = d.DateKey
)
SELECT m.DateKey, m.PostingDate, m.SourceRows,
       YEAR(m.PeriodDate) * 100 + MONTH(m.PeriodDate) AS PeriodKey,
       CASE WHEN DAY(m.PostingDate) = 1 THEN 1 ELSE 0 END AS IsReassigned,
       CASE WHEN m.HasSales = 1 THEN N'Monthly posting' ELSE N'Year-end adjustment' END AS PostingType
INTO fin.PostingDate
FROM mapped AS m;
GO
CREATE UNIQUE CLUSTERED INDEX IX_PostingDate ON fin.PostingDate (DateKey);
GO
DROP TABLE IF EXISTS fin.DimPeriod;
GO
/* Reporting months. The December to November year is inferred from the posting pattern. */
SELECT p.PeriodKey,
       DATEFROMPARTS(p.PeriodKey / 100, p.PeriodKey % 100, 1) AS PeriodStart,
       p.PeriodKey / 100 + CASE WHEN p.PeriodKey % 100 = 12 THEN 1 ELSE 0 END AS FinancialYear,
       p.PeriodKey % 100 % 12 + 1 AS FinancialMonth,
       MAX(CASE WHEN p.PostingType = N'Monthly posting' THEN 1 ELSE 0 END) AS HasMonthlyPosting,
       MAX(CASE WHEN b.DateKey IS NOT NULL THEN 1 ELSE 0 END) AS HasBudget
INTO fin.DimPeriod
FROM fin.PostingDate AS p
LEFT JOIN (SELECT DISTINCT DateKey FROM dbo.FactFinance WHERE ScenarioKey = 2) AS b ON b.DateKey = p.DateKey
GROUP BY p.PeriodKey;
GO
CREATE UNIQUE CLUSTERED INDEX IX_DimPeriod ON fin.DimPeriod (PeriodKey);
GO
