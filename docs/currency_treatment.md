# Currency treatment

This is the largest limitation of the project. The source tables hold amounts without a currency. The rates below are **inferred from patterns in the data**. They are not documented by Microsoft and are not official exchange rates.

## Two reporting views

| View | What it does | Use |
|---|---|---|
| Estimated USD | Converts the non-US organisations at the inferred rates | Main view |
| Stored values | Shows source amounts without any conversion | Sensitivity only |

Totals of stored values across organisations add different currencies together. They are not valid consolidated results. The report and the workbook show a notice about this, and show no currency symbol for stored values.

## Evidence for the rates

**1. Only non-US actuals have decimals.** All US actuals and all budgets are whole numbers. Of the non-US actuals, 9,544 of 9,672 (99%) have decimals. This fits whole USD amounts that were divided by a rate.

**2. One rate per currency restores the pattern.** If amounts were divided by a rate, multiplying by the same rate gives values that all share the same decimals. A score of 1.00 means identical decimals, and values near 0 mean random ones. Every rate from 0.40 to 1.20 was tried in steps of 0.01.

| Organisation | Currency | Amounts tested | Best rate | Score | Next best rate | Score |
|---|---|---:|---:|---:|---:|---:|
| Canada | CAD | 2,161 | 0.66 | 0.995 | 0.88 | 0.153 |
| France | EUR | 2,835 | 0.94 | 0.996 | 0.93 | 0.132 |
| Germany | EUR | 1,383 | 0.94 | 0.994 | 0.95 | 0.297 |
| Australia | AUD | 739 | 0.57 | 0.998 | 0.76 | 0.118 |

Exact doubles and halves of the best rate score high by construction and are left out of the runner-up.

**3. The rates do not come from the source's own rate table.** `FactCurrencyRate` holds daily rates that move over time. The pattern fits one fixed rate for all three years. A fixed rate also means that growth figures are not affected by exchange rate movements.

## Evidence for Canada's budget

Canadian budgets are whole numbers, so the method above cannot be used. Actual divided by budget was compared with the US divisions instead.

| FY2011 actual / budget | US divisions | Canada, if its budget is in CAD | Canada, if its budget is in USD |
|---|---:|---:|---:|
| Gross sales | 0.90 | **0.89** | 0.59 |
| Cost of sales | 0.91 | **0.83** | 0.55 |
| Operating expenses | 1.02 | 1.54 | **1.02** |

Canadian sales and cost of sales budgets fit the US pattern only as CAD. The expense budget fits only as USD. The expense budget is therefore **not converted**, and all other Canadian amounts are.

This is a judgement based on similarity, and is weaker evidence than the rates. A real 54% overspend in Canada cannot be ruled out.

## Effect on the FY2011 result

| Treatment | Revenue variance | Gross profit variance | Expense variance | Operating profit variance | % of budget |
|---|---:|---:|---:|---:|---:|
| Stored values (mixed currencies) | -2,339,824 | -1,382,030 | +830,993 | -2,213,023 | -26.7% |
| **Estimated USD (reported)** | **-2,117,536** | **-1,297,858** | **+179,018** | **-1,476,876** | **-21.2%** |
| All Canadian budgets converted | -2,117,536 | -1,297,858 | +601,451 | -1,899,309 | -25.8% |

- **Safe conclusion:** the budget was missed, and lower gross profit is the largest cause under every treatment.
- **Depends on the assumption:** the size of the expense problem, and whether Canada or Southwest has the largest shortfall.

## Changing an assumption

The rates are stored in `fin.CurrencyAssumption` and the Canadian exception in `fin.BudgetCurrencyException`. Both are filled by `sql/01_schema_and_assumptions.sql`. Change them there, run the pipeline again and refresh the report and the workbook. Text and notices that mention the rates must be updated by hand. The evidence can be recalculated with `scripts/currency_evidence.py`.
