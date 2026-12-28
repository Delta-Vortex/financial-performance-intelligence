# Excel workbook

`excel/Financial_Management_Report.xlsx`

| Sheet | Content |
|---|---|
| Start here | Filters, instructions and the result of the checks |
| Profit and loss | Month and year to date, with budget and the same period last year |
| Budget vs actual | Twelve months of revenue, gross profit, expenses and operating profit |
| Departments | Expenses by department and category, and variance by month |
| Organisations | Full profit and loss for each organisation |
| Pivots | Two PivotTables for further analysis |
| Scenarios | FY2014 projection with editable assumptions |
| Currency | Assumed rates and three currency treatments |
| Checks | Workbook totals compared with SQL totals |
| Data, SQL totals | Tables loaded from SQL Server by Power Query |

## Use

1. On **Start here**, choose basis, year, month and organisation in the yellow cells. The report sheets recalculate.
2. On **Scenarios**, change any yellow assumption. Results, monthly figures and the chart follow.
3. The PivotTables have their own filters and always show estimated USD.

Green is favourable for profit and red is unfavourable. The status text says the same, so the colours are never the only signal.

## Update

1. Make sure SQL Server is running and `scripts/run_pipeline.py` has been run.
2. If a yellow bar says that data connections are disabled, choose **Enable Content**.
3. Choose **Data > Refresh All**. The first time, sign in with **Windows** and your current credentials.
4. **Start here** must say **All checks pass**.

A check for the number of rows shows "Changed" if the source gets new data. That is a reminder to review the new rows, not an error.

## Build it again

```
.venv\Scripts\python scripts\build_workbook.py
powershell -ExecutionPolicy RemoteSigned -File scripts\connect_workbook.ps1
```

The first command writes sheets and formulas. The second uses Excel to add the Power Query connections and PivotTables. This replaces the file, so changes made by hand are lost.
