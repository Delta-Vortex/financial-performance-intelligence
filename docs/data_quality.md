# Data quality

Counts come from `validation/sql_results/11_data_quality.csv`.

| Check | Result | Treatment |
|---|---:|---|
| Source rows | 39,409 | |
| Profit and loss rows | 29,846 | Used |
| Balance sheet and statistical rows | 9,563 | Left out |
| Rows on parent accounts or organisations | 0 | No risk of double counting |
| Duplicate posting keys | 0 | |
| Zero amounts | 18 | Kept as real zeros |
| Months with a budget | 12 of 36 | Comparisons limited to those months |
| Forecast rows | 0 | Replaced by a labelled projection |
| Budget amounts without an actual | 0 | |
| Operating actuals without a budget | 216 | All in "Other Travel Related", 7,811 estimated USD |
| Revenue and cost of sales outside Research and Development | 0 | Departments are measured on expenses only |

## Issues that affect the figures

| Issue | Treatment |
|---|---|
| Amounts have no currency | Two reporting views. See [currency treatment](currency_treatment.md) |
| Four posting dates fall on the 1st of the next month | Mapped to the month before. The original date is kept |
| Three posting dates hold only adjustments | Reported separately |
| France and Germany start in December 2011, Australia in December 2012 | Total and like-for-like growth are shown side by side |

## Year-end adjustments

Each batch moves an amount between operating expenses and other income. The net effect on net income is zero in all three.

| Batch | Operating expenses | Other income and expense | Net income |
|---|---:|---:|---:|
| December 2011 | +9,311 | +9,311 | 0 |
| December 2012 | +549 | +549 | 0 |
| December 2013 | -585 | -585 | 0 |

Monthly postings plus the three batches equal the source total. A test checks this.
