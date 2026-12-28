# Validation

## Reconciliation

| Comparison | Figures | Matching |
|---|---:|---:|
| Power BI against SQL | 45,336 | 45,336 |
| Saved Excel workbook against SQL | 91 | 91 |

**Power BI.** The DAX query "Reconciliation export" calculates 54 measures and five statement lines for both currency views, by month, year, organisation, department and account, and for combinations of these. Of the 45,336 results, 10,764 have a value. The others are blank in both places, for example budgets after FY2011. `scripts/reconcile.py` starts from amounts queried from SQL Server and applies the measure logic again in Python, so an error in a DAX measure shows up as a difference. Amounts must agree within 0.005, and ratios within 0.0000001. A summary is in `validation/reconciliation.csv`.

**Excel.** Totals, currency treatments and scenarios in the saved workbook are compared with the SQL views. The **Checks** sheet repeats the comparison of totals each time the workbook calculates.

## Reporting scenarios

Tested in the live report and workbook:

| # | Scenario | Result |
|---|---|---|
| 1 | Power BI: stored values, FY2011 | Notice changes, currency symbols disappear, operating profit variance -2.21M |
| 2 | Power BI: Canada, estimated USD, FY2011 | Operating profit variance -0.19M, 9 of 12 months below budget |
| 3 | Power BI: Canada, FY2013, Corporate department | Expenses 1.04M, budget cards show "No budget", organisation table keeps the full profit and loss |
| 4 | Power BI: Canada, 5 points less expense growth | Base projection changes from 2.34M to 2.46M |
| 5 | Power BI: open the operating expenses line | Accounts appear, and the subtotal does not change |
| 6 | Excel: stored values, FY2012, May, Canada | Net revenue 915,561 in the month and 5,923,302 year to date. Budget columns empty |
| 7 | Excel: base expense growth changed to 10% | Base operating profit changes from 9.75M to 10.45M |

## Automated tests

46 tests run against SQL Server. They compare the views with a separate pandas calculation from the Microsoft tables, which uses a hand-written account list instead of the operators.

| Area | Covers |
|---|---|
| Source and model | Row counts, grain, unique keys, parent postings, account signs, period mapping, adjustment batches |
| Financials | Profit and loss by year and month, blank budgets, favourable and unfavourable, contributors adding up, year to date, like-for-like, projection |
| Currency | US amounts unchanged, inferred rates still the best fit, Canadian budget evidence |

## Problems found and fixed

| Problem | Fix |
|---|---|
| Contributors did not add up to the profit variance | An account without a budget was missing. It is now shown separately |
| Queries on nested views did not finish | Prepared tables are stored |
| Cards showed full amounts with "M" | Number format corrected |
| Growth percentages against a prior loss were misleading | The change in amount is shown instead |
| A PivotTable added actual and budget together | The total was removed |
