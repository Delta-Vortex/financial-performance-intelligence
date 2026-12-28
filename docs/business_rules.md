# Business rules

## Profit and loss definitions

Accounts are classified from the source account hierarchy under Net Income.

| Measure | Definition |
|---|---|
| Gross sales | Trade sales and intercompany sales |
| Net revenue | Gross sales less returns and discounts |
| Cost of sales | Standard cost of sales and variances |
| Gross profit | Net revenue less cost of sales |
| Operating expenses | All accounts under Operating Expenses |
| Operating profit | Gross profit less operating expenses |
| Net income | Operating profit plus other income and expense, less taxes |
| Gross and operating margin | Gross or operating profit divided by net revenue |

"Revenue" always means net revenue. Intercompany sales are included, because the source does not hold the matching purchases needed to remove them.

## Signs

The source stores most amounts as positive, costs included. The effect on profit comes from the operators (`+` or `-`) in `DimAccount`, multiplied along the path up to Net Income. No sign is set by hand, and a test compares the result with a separate list.

## Variances

| Rule | Treatment |
|---|---|
| Variance | Actual less budget |
| Effect on profit | Variance times the account's profit sign |
| Favourable | The variance raises operating profit: more revenue, or lower cost |
| Months without a budget | Budget and variance stay blank, never zero |
| Account without a budget | "Other Travel Related" is shown as spending with no budget. It counts in actual operating profit |
| Other income, other expense and taxes | No budget in the source, so no variance |

On expense views a positive variance is over budget and unfavourable. On statement views a positive variance is always favourable. Each view states which applies.

## Reporting periods

| Rule | Evidence |
|---|---|
| The financial year runs from December to November | Postings form three complete 12-month cycles, the first starting in December 2010. The budget covers exactly the first cycle. Two organisations start on a cycle boundary in December 2011 and one in December 2012 |
| Postings on the 1st belong to the month before | Four dates are affected: 1 March, 1 May, 1 July and 1 August 2011. Without the rule, February, April and June 2011 have no postings while March, May and August have two. With it, each of the 36 months has exactly one |
| Year-end adjustments are kept apart | Three dates have no sales postings: 28 December 2011, 27 December 2012 and 28 December 2013 |

The year is inferred. It differs from the July to June fiscal year in the source's own date table, which does not fit the budget period. Original posting dates are kept in `fin.PostingDate`.

## Comparisons

| Measure | Rule |
|---|---|
| Year to date | December to the selected month, for actual and budget alike |
| Year on year | The same financial months one year earlier |
| Total growth | All organisations active in each period |
| Like-for-like growth | Only organisations with postings in both equivalent months |
| Growth against zero or a loss | No percentage, because it would mislead. The change in amount is shown |

## Scope by level

| Level | Scope |
|---|---|
| Department | Operating expenses only |
| Organisation | Full profit and loss |
| All organisations | Management view at 100% of each organisation, whatever the ownership share. Not a statutory consolidation |

## Projection

FY2014 = FY2013 month by month, times the assumed growth. Gross margin is the FY2013 margin of the month plus the assumed change. The assumptions are in `fin.ProjectionAssumption`:

| Case | Reasoning |
|---|---|
| Base | FY2013 growth of the North American divisions, rounded: revenue +7.5%, expenses +14% |
| Optimistic | 5 points more revenue growth, 1 point more margin, expenses growing only as fast as base revenue |
| Pessimistic | No revenue growth, 2 points less margin, expenses as in the base case |

No probability is attached to any case.
