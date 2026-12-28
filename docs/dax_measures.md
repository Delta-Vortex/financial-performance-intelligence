# DAX measures

Generated from the semantic model. The full expressions are in `powerbi/FinancialPerformance.SemanticModel/definition/tables/_Measures.tmdl`.

## Base

| Measure | Definition |
|---|---|
| Basis Key (hidden) | 1 = estimated USD, 2 = stored values. Estimated USD is used unless exactly one other basis is selected. |
| Amount (hidden) | Unsigned source amount in the selected basis. |
| Signed Amount (hidden) | Amount with the sign of its effect on profit. |
| Actual Signed (hidden) | Actual effect on profit. Year-end adjustment batches are reported separately. |
| Budget Signed (hidden) | Budget effect on profit. Year-end adjustment batches are reported separately. |

## Revenue

| Measure | Definition |
|---|---|
| Actual Revenue | Actual net revenue: gross sales less returns and discounts. Blank by department, because all revenue is booked in one department. |
| Budget Revenue | Budget net revenue: gross sales less returns and discounts. Blank by department, because all revenue is booked in one department. |
| Revenue Variance | Actual less budget, only for months with a budget. |
| Revenue Variance % | Variance divided by budget. |

## Expenses

| Measure | Definition |
|---|---|
| Actual Expenses | Actual operating expenses as a positive amount. |
| Budget Expenses | Budget operating expenses as a positive amount. |
| Expense Variance | Actual less budget, only for months with a budget. A positive value is unfavourable. |
| Expense Variance % | Variance divided by budget. |

## Profitability

| Measure | Definition |
|---|---|
| Actual Gross Profit | Actual net revenue less cost of sales. |
| Actual Operating Profit | Actual gross profit less operating expenses. |
| Budget Gross Profit | Budget net revenue less cost of sales. |
| Budget Operating Profit | Budget gross profit less operating expenses. |
| Net Income | Operating profit plus other income and expense, less taxes. Actuals only, because these lines have no budget. |
| Gross Margin | Actual gross profit divided by actual net revenue. |
| Operating Margin | Actual operating profit divided by actual net revenue. |
| Budget Gross Margin | Budgeted gross profit divided by budgeted net revenue. |
| Budget Operating Margin | Budgeted operating profit divided by budgeted net revenue. |

## Budget variance

| Measure | Definition |
|---|---|
| Gross Profit Variance | Actual less budget, only for months with a budget. |
| Gross Profit Variance % | Variance divided by budget. |
| Operating Profit Variance | Actual less budget, only for months with a budget. |
| Operating Profit Variance % | Variance divided by budget. |
| Revenue Impact | Effect of the revenue variance on operating profit. |
| Cost of Sales Impact | Effect of the cost of sales variance on operating profit. Lower cost than budget is positive. |
| Expense Impact | Effect of the operating expense variance on operating profit. Higher expenses than budget are negative. |
| Profit Impact | Effect of the variance on operating profit. Positive is favourable for every account type. Includes the one expense account without a budget. |
| Variance Status | Favourable when the variance raises operating profit, whatever the account type. |
| Months Below Budget | Months in which operating profit was below budget. |

## Time comparison

| Measure | Definition |
|---|---|
| YTD Actual Revenue | Actual from December to the latest selected month of one financial year. |
| YTD Budget Revenue | Budget from December to the latest selected month of one financial year. |
| YTD Revenue Variance | Year-to-date actual less year-to-date budget. |
| Prior Year Revenue | Actuals for the same months one year earlier. |
| Revenue YoY Change | Total change against the same months one year earlier. Months without a prior year are left out. |
| Revenue YoY % | Total growth: all organisations active in each period. Blank when the prior value is zero or a loss, because a percentage would mislead. |
| Revenue LFL % | Like-for-like growth: only organisations with postings in both equivalent months. |
| YTD Actual Expenses | Actual from December to the latest selected month of one financial year. |
| YTD Budget Expenses | Budget from December to the latest selected month of one financial year. |
| YTD Expenses Variance | Year-to-date actual less year-to-date budget. |
| Prior Year Expenses | Actuals for the same months one year earlier. |
| Expenses YoY Change | Total change against the same months one year earlier. Months without a prior year are left out. |
| Expenses YoY % | Total growth: all organisations active in each period. Blank when the prior value is zero or a loss, because a percentage would mislead. |
| Expenses LFL % | Like-for-like growth: only organisations with postings in both equivalent months. |
| YTD Actual Operating Profit | Actual from December to the latest selected month of one financial year. |
| YTD Budget Operating Profit | Budget from December to the latest selected month of one financial year. |
| YTD Operating Profit Variance | Year-to-date actual less year-to-date budget. |
| Prior Year Operating Profit | Actuals for the same months one year earlier. |
| Operating Profit YoY Change | Total change against the same months one year earlier. Months without a prior year are left out. |
| Operating Profit YoY % | Total growth: all organisations active in each period. Blank when the prior value is zero or a loss, because a percentage would mislead. |
| Operating Profit LFL % | Like-for-like growth: only organisations with postings in both equivalent months. |

## Statement

| Measure | Definition |
|---|---|
| Line Actual | Statement line, actual. Costs are shown in brackets. |
| Line Budget | Statement line, budget. Blank below operating profit, because those lines have no budget. |
| Line Variance | Effect on profit of the difference from budget. Positive is favourable on every line. |
| Line Variance % | Statement variance divided by the size of the budget. |
| Line % of Revenue | Actual line as a share of actual net revenue. |
| Actual Revenue All Accounts (hidden) | Net revenue used as the base for margins. |

## Adjustments

| Measure | Definition |
|---|---|
| Adjustment Expenses | Year-end adjustment batches: effect on operating expenses. Not included in the other measures. |
| Adjustment Other Income | Year-end adjustment batches: effect on other income and expense. |
| Adjustment Net Income | Net effect of the year-end adjustment batches on net income. |

## Projection (assumption-based)

| Measure | Definition |
|---|---|
| FY2013 Revenue | FY2013 actual, the starting point of the projection. |
| FY2013 Gross Profit | FY2013 actual, the starting point of the projection. |
| FY2013 Expenses | FY2013 actual, the starting point of the projection. |
| FY2013 Operating Profit | FY2013 actual, the starting point of the projection. |
| Projected Revenue Growth | Assumed revenue growth including the adjustment chosen on the page. |
| Projected Expense Growth | Assumed expense growth including the adjustment chosen on the page. |
| Projected Margin Change | Assumed change in gross margin, in percentage points. |
| Projected Revenue | FY2014 projection, not a source forecast. |
| Projected Gross Profit | FY2014 projection, not a source forecast. |
| Projected Expenses | FY2014 projection, not a source forecast. |
| Projected Operating Profit | FY2014 projection, not a source forecast. |
| Projected Operating Margin | Projected operating profit divided by projected revenue. |
| Projected Profit Change | Projected operating profit less FY2013 actual. |
| Base Projection | Base case, FY2014 operating profit. |
| Optimistic Projection | Optimistic case, FY2014 operating profit. |
| Pessimistic Projection | Pessimistic case, FY2014 operating profit. |

## Display

| Measure | Definition |
|---|---|
| Status Colour (hidden) | Text colour for variance status. |
| Line Colour (hidden) | Text colour for statement variances. |
| Actual Revenue (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Actual Gross Profit (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Actual Expenses (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Actual Operating Profit (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Budget Expenses (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| FY2013 Operating Profit (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Base Projection (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Optimistic Projection (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Pessimistic Projection (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Revenue Variance (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Gross Profit Variance (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Expense Variance (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Operating Profit Variance (card) | Text version for cards. No currency symbol for stored values, because they mix currencies. |
| Revenue Variance % (card) | Text version for cards. |
| Expense Variance % (card) | Text version for cards. |
| Operating Profit Variance % (card) | Text version for cards. |
| Months Below Budget (card) | Text version for cards. |
| Basis Notice | Currency warning shown on every page. |
