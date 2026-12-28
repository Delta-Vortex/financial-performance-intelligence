# Financial Performance Intelligence

Budget and profitability reporting built on SQL Server, with a six-page Power BI report and an Excel workbook for monthly management reporting. Financial measures were independently reconciled against SQL Server, covering 45,336 Power BI comparisons and 91 Excel control figures.

> **Portfolio simulation.** The business request and the manager are simulated. The data is AdventureWorksDW2022, a fictional company published by Microsoft as sample data. This is not commercial work.

> **Currency warning.** The source does not state the currency of its amounts. The main view is **estimated USD at exchange rates inferred from the data**. It is not a verified USD result. See [currency treatment](docs/currency_treatment.md).

![Executive financial summary](docs/images/01_executive_summary.png)

## The request

Management cannot explain why results differ from budget. They need to know which organisations and departments underperform, what causes it, whether profitability is improving, and what to do first.

## Key results

Estimated USD. FY2011 runs from December 2010 to November 2011 and is the only year with a budget.

| FY2011 | Actual | Budget | Variance |
|---|---:|---:|---:|
| Net revenue | 19.88M | 21.99M | -9.6% |
| Operating expenses | 7.69M | 7.51M | +2.4% |
| Operating profit | 5.48M | 6.95M | -21.2% |

- **Revenue is the main cause.** It missed budget in all 12 months. Lower gross profit explains 88% of the profit shortfall and higher expenses 12%.
- **Growth became less profitable in North America.** In its six divisions, FY2013 revenue grew 7.6% while expenses grew 13.8%, so operating profit fell 4.0%.
- **Southeast lost money two years in a row**, in FY2012 and FY2013.
- **The currency assumption changes the diagnosis.** In the stored values, Canada looks like the worst performer because of expenses. The evidence suggests that most of this comes from comparing two currencies.

More in [findings and recommendations](docs/findings.md).

## The Power BI report

| Page | Question it answers |
|---|---|
| Executive financial summary | Are results meeting budget, and is profitability improving? |
| [Budget vs actual](docs/images/02_budget_vs_actual.png) | Where do results differ, and what drives it? |
| [Profit and loss statement](docs/images/03_profit_and_loss.png) | What does the full statement look like? |
| [Department and organisation performance](docs/images/04_departments_and_organisations.png) | Which units need attention? |
| [Financial planning](docs/images/05_financial_planning.png) | What could FY2014 look like under different assumptions? |
| [Currency and data notes](docs/images/06_currency_and_data_notes.png) | How reliable are these figures? |

One filter switches the whole report between estimated USD and the stored source values.

## The Excel workbook

[Financial_Management_Report.xlsx](excel/Financial_Management_Report.xlsx) is a working model, not an export: live formulas over a table that Power Query loads from SQL Server, with PivotTables, variance formatting, editable scenarios and a sheet that checks its own totals against SQL.

![Profit and loss sheet](docs/images/excel_profit_and_loss.png)

More sheets: [monthly budget vs actual](docs/images/excel_budget_vs_actual.png), [departments](docs/images/excel_departments.png), [PivotTables](docs/images/excel_pivots.png), [scenarios](docs/images/excel_scenarios.png). See the [workbook guide](docs/excel_workbook.md).

## How it works

```mermaid
flowchart LR
    A[AdventureWorksDW2022 backup] --> B[(SQL Server)]
    B --> C[T-SQL tables and views in schema fin]
    C --> D[Power Query, data model and DAX] --> E[Power BI report]
    C --> F[Power Query] --> G[Excel workbook]
    C --> H{Reconciliation}
    D --> H
    G --> H
    B --> I[Automated tests with an independent calculation]
```

## Validation

| Check | Result |
|---|---|
| Power BI figures matching SQL | 45,336 of 45,336 (10,764 with a value, the rest blank on both sides) |
| Excel figures matching SQL | 91 of 91 |
| Automated tests against SQL Server | 46 of 46 |

Details in [validation](docs/validation.md).

## Run it

Needs Windows, a local SQL Server 2022 (the free Developer edition works), Python, Excel and Power BI Desktop.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python scripts\restore_database.py
.venv\Scripts\python scripts\run_pipeline.py
.venv\Scripts\python -m pytest
```

Then follow the [refresh guide](docs/refresh_guide.md) for Power BI and Excel.

## Documentation

| Document | Content |
|---|---|
| [Findings](docs/findings.md) | Answers, evidence and recommended actions |
| [Currency treatment](docs/currency_treatment.md) | Evidence for the inferred rates and their effect |
| [Business rules](docs/business_rules.md) | KPI definitions, signs, periods and growth |
| [Data model](docs/data_model.md) | Grain, hierarchies, relationships and SQL objects |
| [Data quality](docs/data_quality.md) | Issues found and how they are treated |
| [Excel workbook](docs/excel_workbook.md) | Sheets, inputs and updating |
| [DAX measures](docs/dax_measures.md) | Every measure with its definition |
| [Validation](docs/validation.md) | Reconciliation, filter scenarios and tests |
| [Refresh guide](docs/refresh_guide.md) | Restore, refresh and common problems |
| [Assumptions and limitations](docs/assumptions_and_limitations.md) | What the figures can and cannot show |

## Tools

SQL Server 2022, T-SQL, Power BI Desktop (PBIP, PBIR and TMDL), DAX, Power Query, Excel and Python.

## Data source

Microsoft, [AdventureWorksDW2022](https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure), from the [SQL Server samples repository](https://github.com/microsoft/sql-server-samples), which is published under the MIT License. The backup is downloaded by a script and is not stored here.
