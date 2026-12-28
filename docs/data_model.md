# Data model

## Grain

`dbo.FactFinance` has 39,409 rows. One row is one amount per **posting date, organisation, department, scenario and account**. No combination appears twice.

The reporting fact table keeps the 29,846 profit and loss rows. The other 9,563 rows are balance sheet and statistical accounts.

## Power BI model

```mermaid
erDiagram
    DimPeriod ||--o{ FactFinance : PeriodKey
    DimOrganization ||--o{ FactFinance : OrganizationKey
    DimDepartment ||--o{ FactFinance : DepartmentKey
    DimAccount ||--o{ FactFinance : AccountKey
    FactFinance {
        string Scenario
        string PostingType
        double AmountStored
        double AmountUsd
        int ProfitSign
    }
    DimPeriod {
        int PeriodKey
        string FinancialYear
        int FinancialMonth
        int HasBudget
    }
    DimOrganization {
        int OrganizationKey
        string Organisation
        string Region
        string Currency
    }
    DimDepartment {
        int DepartmentKey
        string Department
    }
    DimAccount {
        int AccountKey
        string Account
        string AccountGroup
        string StatementSection
        int ProfitSign
    }
```

All relationships are one-to-many and filter in one direction. These tables are not related to the fact table:

| Table | Purpose |
|---|---|
| ReportingBasis | Switches between estimated USD and stored values |
| StatementLine | Lines and subtotals of the profit and loss statement |
| ProjectionAssumption, RevenueAdjustment, ExpenseAdjustment | Projection cases and adjustments |
| CurrencySensitivity | FY2011 result under three currency treatments |

## Hierarchies

| Hierarchy | Source | Treatment |
|---|---|---|
| Accounts | Parent and child, up to 6 levels | Only leaf accounts are kept. Section and group are columns. Subtotals are calculated as ranges of sections, so a parent is never added to its children |
| Organisations | Parent and child | Only organisations with postings are kept. Country and region are columns |
| Departments | Corporate is the parent of six departments | Corporate also has its own postings, shown as "Corporate (direct)". It is not a total of the others |

No rows in the source are posted on a parent account or a parent organisation.

## SQL objects

Everything is created in schema `fin`. The Microsoft tables in `dbo` are not changed.

| Script | Creates |
|---|---|
| `01_schema_and_assumptions.sql` | Currency rates, the Canadian budget exception, reporting views and projection assumptions |
| `02_dimensions.sql` | DimAccount, DimOrganization, DimDepartment, PostingDate, DimPeriod |
| `03_fact.sql` | FactFinance, vw_FactByBasis |
| `04_reporting_views.sql` | vw_ProfitAndLoss, vw_BudgetVariance, vw_YearOnYear, vw_YearToDate, vw_CurrencySensitivity, vw_Projection, vw_ExcelData, vw_ControlTotals |
| `05_analysis.sql` | The 15 analysis queries exported to `validation/sql_results` |

The prepared tables are stored rather than calculated in views. With views, SQL Server recalculated the account hierarchy inside each query and some queries did not finish within minutes.
