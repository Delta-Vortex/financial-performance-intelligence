"""Build the Excel reporting workbook from SQL Server.

This step writes the sheets, formulas and formatting. scripts/connect_workbook.ps1 then uses Excel to replace the
two data tables with Power Query connections to SQL Server and to add the PivotTables.
"""
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, PatternFill, Side
from openpyxl.styles import Font as BaseFont
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

import db

OUT = db.ROOT / "excel" / "Financial_Management_Report.xlsx"
MONTHS = ["Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
INK, BLUE, MUTE = "1B2733", "1F5FA8", "5B6770"
HEAD = PatternFill("solid", fgColor=BLUE)
INPUT = PatternFill("solid", fgColor="FFF2CC")
WARN = PatternFill("solid", fgColor="FFF4E5")
SUB = PatternFill("solid", fgColor="E8EEF5")
GOOD, BAD = PatternFill("solid", bgColor="D9F0E8"), PatternFill("solid", bgColor="F9DEDC")
THIN = Side(style="thin", color="DDE3E8")
MONEY, SIGNED, PCT, SPCT = '#,##0;(#,##0);0', '+#,##0;-#,##0;0', '0.0%', '+0.0%;-0.0%;0.0%'
NOTICE = ('=IF(BasisNo=1,"ESTIMATED USD: non-US amounts converted at inferred rates. Not verified USD results. See the Currency sheet.",'
          '"STORED VALUES: source amounts without conversion. For sensitivity only. Totals across organisations mix currencies and are not valid consolidated results.")')


def Font(**options):
    return BaseFont(name="Calibri", **options)


def new_sheet(wb, title, heading, widths, notice=True):
    ws = wb.create_sheet(title)
    ws.sheet_view.showGridLines = False
    for i, width in enumerate(widths, 1):
        ws.column_dimensions[L(i)].width = width
    ws["A1"] = heading
    ws["A1"].font = Font(size=16, bold=True, color=INK)
    if notice:
        ws["A2"] = NOTICE
        ws["A2"].font = Font(size=10, bold=True, color="7A3E00")
        for c in range(1, len(widths) + 1):
            ws.cell(2, c).fill = WARN
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return ws


def header(ws, row, labels, col=1):
    for i, label in enumerate(labels):
        c = ws.cell(row, col + i, label)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HEAD
        c.alignment = Alignment(horizontal="left" if i == 0 else "right", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 32


def put(ws, row, col, value, fmt=None, bold=False, fill=None):
    c = ws.cell(row, col, value)
    c.font, c.border = Font(bold=bold, color=INK), Border(bottom=THIN)
    if fmt:
        c.number_format, c.alignment = fmt, Alignment(horizontal="right")
    if fill:
        c.fill = fill
    return c


def variance_colours(ws, area, first_cell, reverse=False):
    """Green is favourable, red is unfavourable. A status text or a sign always says the same."""
    up, down = (BAD, GOOD) if reverse else (GOOD, BAD)
    ws.conditional_formatting.add(area, FormulaRule(formula=[f"AND(ISNUMBER({first_cell}),ROUND({first_cell},4)>0)"], fill=up))
    ws.conditional_formatting.add(area, FormulaRule(formula=[f"AND(ISNUMBER({first_cell}),ROUND({first_cell},4)<0)"], fill=down))


def total(kind, scenario, year, *criteria, posting="Monthly posting", org=True):
    """SUMIFS over the data table in the selected basis. kind is Profit (signed) or Amount (unsigned)."""
    parts = [f"CHOOSE(BasisNo,FinanceData[{kind}Usd],FinanceData[{kind}Stored])", "FinanceData[Scenario]", f'"{scenario}"',
             "FinanceData[FinancialYear]", year, "FinanceData[PostingType]", f'"{posting}"']
    if org:
        parts += ["FinanceData[Organisation]", "OrgFilter"]
    return "SUMIFS(" + ",".join(parts + [str(c) for c in criteria]) + ")"


def tidy(chart):
    """Keep the title above the plot area and the corners square."""
    chart.title.overlay = False
    chart.legend.overlay = False
    chart.roundedCorners = False


def sections(lo, hi):
    return ("FinanceData[SectionOrder]", f'">="&{lo}', "FinanceData[SectionOrder]", f'"<="&{hi}')


def data_sheet(wb, title, table, frame):
    ws = wb.create_sheet(title)
    ws.append(list(frame.columns))
    for row in frame.itertuples(index=False):
        ws.append(list(row))
    t = Table(displayName=table, ref=f"A1:{L(len(frame.columns))}{len(frame) + 1}")
    t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False)
    ws.add_table(t)
    ws.freeze_panes = "A2"
    for i in range(1, len(frame.columns) + 1):
        ws.column_dimensions[L(i)].width = 17
    return ws


def main() -> None:
    con = db.connect()
    data = db.query(con, "SELECT * FROM fin.vw_ExcelData ORDER BY PeriodKey, Scenario, Organisation, Department, SectionOrder, Account")
    control = db.query(con, "SELECT * FROM fin.vw_ControlTotals ORDER BY BasisName, Scenario, FinancialYear, PostingType")
    assumptions = db.query(con, "SELECT * FROM fin.ProjectionAssumption ORDER BY ScenarioKey")
    rates = db.query(con, "SELECT CurrencyCode, UsdPerUnit, Basis FROM fin.CurrencyAssumption ORDER BY CurrencyCode")
    orgs = sorted(data.Organisation.unique())
    departments = list(data[data.SectionOrder == 4].groupby("Department").AmountUsd.sum().sort_values(ascending=False).index)
    groups = list(data[data.SectionOrder == 4].groupby("AccountGroup").AmountUsd.sum().sort_values(ascending=False).index)

    wb = Workbook()
    wb.remove(wb.active)

    # ---------------------------------------------------------------- Start here
    ws = new_sheet(wb, "Start here", "Financial management report", [34, 26, 80])
    for r, label, value, note in ((4, "Reporting basis", "Estimated USD", "Estimated USD is the main view. Stored values shows the source amounts without conversion."),
                                  (5, "Financial year", 2011, "FY2011 runs from December 2010 to November 2011. Budgets exist only for FY2011."),
                                  (6, "Report month", "Nov", "Year to date runs from December to this month."),
                                  (7, "Organisation", "All", "Applies to every report sheet except Organisations, Currency and Checks.")):
        put(ws, r, 1, label, bold=True)
        c = put(ws, r, 2, value, bold=True, fill=INPUT)
        c.alignment = Alignment(horizontal="left")
        put(ws, r, 3, note)
    ws["A3"] = "Choose the report here (yellow cells)"
    ws["A3"].font = Font(bold=True, color=BLUE, size=12)
    for cell, source in (("B4", '"Estimated USD,Stored values"'), ("B5", '"2011,2012,2013"'), ("B6", f'"{",".join(MONTHS)}"'), ("B7", f'"All,{",".join(orgs)}"')):
        dv = DataValidation(type="list", formula1=source, allow_blank=False, showErrorMessage=True, errorTitle="Not in the list", error="Choose a value from the list.")
        ws.add_data_validation(dv)
        dv.add(cell)
    names = {"BasisNo": 'IF(\'Start here\'!$B$4="Stored values",2,1)', "ReportYear": "'Start here'!$B$5",
             "ReportMonth": f"MATCH('Start here'!$B$6,{{{','.join(chr(34) + m + chr(34) for m in MONTHS)}}},0)",
             "OrgFilter": 'IF(\'Start here\'!$B$7="All","*",\'Start here\'!$B$7)'}
    # Helper cells keep the names simple and visible
    ws["A9"] = "Values used by the formulas"
    ws["A9"].font = Font(bold=True, color=MUTE)
    for r, (name, formula) in enumerate(names.items(), 10):
        put(ws, r, 1, name)
        put(ws, r, 2, "=" + formula)
        wb.defined_names[name] = DefinedName(name, attr_text=f"'Start here'!$B${r}")
    put(ws, 14, 1, "HasBudget")
    put(ws, 14, 2, '=COUNTIFS(FinanceData[Scenario],"Budget",FinanceData[FinancialYear],ReportYear,FinanceData[Organisation],OrgFilter)>0')
    wb.defined_names["HasBudget"] = DefinedName("HasBudget", attr_text="'Start here'!$B$14")
    put(ws, 15, 1, "Workbook checks", bold=True)
    put(ws, 15, 2, '=IF(Checks!$B$4=0,"All checks pass",Checks!$B$4&" checks failed")', bold=True)
    lines = [("How to update the workbook", None),
             ("1", "Make sure the SQL Server service is running and scripts/run_pipeline.py has been run."),
             ("2", "If a yellow bar says that data connections are disabled, choose Enable Content. Then choose Data > Refresh All. The first time, sign in with Windows and your current credentials. If Excel asks about encryption support, choose OK."),
             ("3", "Look at Workbook checks above. It must say All checks pass."),
             ("4", "Choose the year, month, organisation and basis in the yellow cells."),
             ("5", "To use another server or database, choose Data > Queries & Connections, open FinanceData and SqlControl, and change the first step."),
             ("Sheets", None),
             ("Profit and loss", "Statement for the month and year to date, with budget and the same period last year."),
             ("Budget vs actual", "Monthly actual, budget and variance for the chosen year."),
             ("Departments", "Operating expenses by department and category. Revenue is not split by department, because the source books all of it in one department."),
             ("Organisations", "Full profit and loss by organisation."),
             ("Pivots", "PivotTables for your own analysis."),
             ("Scenarios", "FY2014 projection with editable base, optimistic and pessimistic assumptions."),
             ("Currency", "Assumed exchange rates and their effect on the result."),
             ("Checks", "Workbook totals compared with totals calculated in SQL."),
             ("Reading the numbers", None),
             ("Variance", "Actual less budget. On expense sheets a positive variance is over budget and unfavourable. The status column states which it is."),
             ("Colours", "Green is favourable for profit, red is unfavourable. Yellow cells are inputs."),
             ("Empty budget", "The source has no budget for that period. It is left empty, not shown as zero."),
             ("Year-end adjustments", "Three small batches are kept apart and listed on the Checks sheet. Their net effect on net income is zero."),
             ("Scope", "Portfolio simulation on Microsoft AdventureWorksDW2022 sample data. Organisations are shown at 100%. This is not a statutory consolidation.")]
    r = 17
    for a, b in lines:
        if b is None:
            r += 1
            ws.cell(r, 1, a).font = Font(bold=True, color=BLUE, size=12)
        else:
            ws.cell(r, 1, int(a) if a.isdigit() else a).font = Font(bold=True, color=INK)
            ws.cell(r, 1).alignment = Alignment(horizontal="left", vertical="top")
            ws.cell(r, 2, b).alignment = Alignment(wrap_text=True, vertical="top")
            ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
            ws.row_dimensions[r].height = 48 if len(b) > 210 else 32 if len(b) > 105 else 17
        r += 1

    # ---------------------------------------------------------------- Profit and loss
    ws = new_sheet(wb, "Profit and loss", "Profit and loss statement", [28] + [14] * 12)
    ws["A3"] = '="FY"&ReportYear&", month: "&\'Start here\'!B6&", organisation: "&\'Start here\'!B7'
    header(ws, 5, ["Line", "Month actual", "Month budget", "Variance", "Variance %", "YTD actual", "YTD budget", "YTD variance", "YTD variance %",
                   "Status", "YTD last year", "Change on last year", "% of YTD revenue"])
    statement = [("Gross sales", 1, 1), ("Returns and discounts", 2, 2), ("Net revenue", 1, 2), ("Cost of sales", 3, 3), ("Gross profit", 1, 3),
                 ("Operating expenses", 4, 4), ("Operating profit", 1, 4), ("Other income and expense", 5, 5), ("Taxes", 6, 6), ("Net income", 1, 6)]
    month, ytd = ("FinanceData[FinancialMonth]", "ReportMonth"), ("FinanceData[FinancialMonth]", '"<="&ReportMonth')
    for r, (name, lo, hi) in enumerate(statement, 6):
        strong, fill = lo != hi, SUB if lo != hi else None
        put(ws, r, 1, name, bold=strong, fill=fill)
        has = "HasBudget" if hi <= 4 else "FALSE"
        cells = {2: ("=" + total("Profit", "Actual", "ReportYear", *sections(lo, hi), *month), MONEY),
                 3: (f'=IF({has},{total("Profit", "Budget", "ReportYear", *sections(lo, hi), *month)},"")', MONEY),
                 4: (f'=IF(C{r}="","",B{r}-C{r})', SIGNED), 5: (f'=IF(C{r}="","",IFERROR(D{r}/ABS(C{r}),""))', SPCT),
                 6: ("=" + total("Profit", "Actual", "ReportYear", *sections(lo, hi), *ytd), MONEY),
                 7: (f'=IF({has},{total("Profit", "Budget", "ReportYear", *sections(lo, hi), *ytd)},"")', MONEY),
                 8: (f'=IF(G{r}="","",F{r}-G{r})', SIGNED), 9: (f'=IF(G{r}="","",IFERROR(H{r}/ABS(G{r}),""))', SPCT),
                 10: (f'=IF(H{r}="","No budget",IF(ROUND(H{r},0)>0,"Favourable",IF(ROUND(H{r},0)<0,"Unfavourable","On budget")))', "@"),
                 11: (f'=IF(COUNTIFS(FinanceData[FinancialYear],ReportYear-1,FinanceData[Organisation],OrgFilter)=0,"",{total("Profit", "Actual", "ReportYear-1", *sections(lo, hi), *ytd)})', MONEY),
                 12: (f'=IF(K{r}="","",F{r}-K{r})', SIGNED), 13: (f'=IFERROR(F{r}/$F$8,"")', PCT)}
        for c, (formula, fmt) in cells.items():
            put(ws, r, c, formula, fmt, strong, fill)
    for col in "DEHI":
        variance_colours(ws, f"{col}6:{col}15", f"{col}6")
    put(ws, 17, 1, "Margins", bold=True)
    for c, label in ((2, "Month actual"), (3, "Month budget"), (6, "YTD actual"), (7, "YTD budget"), (11, "YTD last year")):
        put(ws, 17, c, label, "@", True)
    for r, name, line in ((18, "Gross profit margin", 10), (19, "Operating profit margin", 12)):
        put(ws, r, 1, name)
        for c in (2, 3, 6, 7, 11):
            put(ws, r, c, f'=IFERROR({L(c)}{line}/{L(c)}8,"")', PCT)
    ws["A21"] = "Costs are shown in brackets. A positive variance is favourable on every line. Other income, other expense and taxes have no budget."
    ws["A21"].font = Font(italic=True, color=MUTE)
    ws.freeze_panes = "B6"

    # ---------------------------------------------------------------- Budget vs actual
    ws = new_sheet(wb, "Budget vs actual", "Monthly budget vs actual", [24] + [12.5] * 13)
    ws["A3"] = '="FY"&ReportYear&", organisation: "&\'Start here\'!B7&IF(HasBudget,"","  -  the source has no budget for this selection")'
    r = 5
    blocks = {}
    for name, lo, hi, kind in (("Net revenue", 1, 2, "Profit"), ("Gross profit", 1, 3, "Profit"), ("Operating expenses", 4, 4, "Amount"), ("Operating profit", 1, 4, "Profit")):
        header(ws, r, [name] + MONTHS + ["Year"])
        blocks[name] = r
        for k, label in enumerate(("Actual", "Budget", "Variance", "Variance %", "Status"), 1):
            put(ws, r + k, 1, label, bold=label == "Variance")
        for m in range(1, 14):
            c, col = m + 1, L(m + 1)
            crit = sections(lo, hi) + (("FinanceData[FinancialMonth]", m) if m <= 12 else ())
            put(ws, r + 1, c, "=" + total(kind, "Actual", "ReportYear", *crit), MONEY)
            put(ws, r + 2, c, f'=IF(HasBudget,{total(kind, "Budget", "ReportYear", *crit)},"")', MONEY)
            put(ws, r + 3, c, f'=IF({col}{r + 2}="","",{col}{r + 1}-{col}{r + 2})', SIGNED, True)
            put(ws, r + 4, c, f'=IF({col}{r + 2}="","",IFERROR({col}{r + 3}/ABS({col}{r + 2}),""))', SPCT)
            good, bad = ("Unfavourable", "Favourable") if kind == "Amount" else ("Favourable", "Unfavourable")
            cell = put(ws, r + 5, c, f'=IF({col}{r + 3}="","No budget",IF(ROUND({col}{r + 3},0)>0,"{good}",IF(ROUND({col}{r + 3},0)<0,"{bad}","On budget")))', "@")
            cell.font = Font(size=9, color=INK)
        variance_colours(ws, f"B{r + 3}:N{r + 4}", f"B{r + 3}", reverse=kind == "Amount")
        r += 7
    ws.freeze_panes = "B4"
    chart = BarChart()
    chart.type, chart.title, chart.height, chart.width = "col", "Operating profit by month", 8, 28
    p = blocks["Operating profit"]
    chart.add_data(Reference(ws, min_col=1, max_col=13, min_row=p + 1, max_row=p + 2), from_rows=True, titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=2, max_col=13, min_row=p))
    chart.series[0].graphicalProperties.solidFill, chart.series[1].graphicalProperties.solidFill = BLUE, "9AA5AE"
    chart.x_axis.delete = chart.y_axis.delete = False
    chart.x_axis.tickLblPos, chart.y_axis.number_format, chart.legend.position = "low", "#,##0", "b"
    tidy(chart)
    ws.add_chart(chart, f"A{r + 1}")

    # ---------------------------------------------------------------- Departments
    ws = new_sheet(wb, "Departments", "Operating expenses by department and category", [36] + [13.5] * 13)
    ws["A3"] = '="FY"&ReportYear&", December to "&\'Start here\'!B6&", organisation: "&\'Start here\'!B7'

    def expense_block(top, label, column, items):
        header(ws, top, [label, "Actual", "Budget", "Variance", "Variance %", "Status", "Last year", "Change on last year %"])
        for i, item in enumerate(items + ["Total"]):
            r, last = top + 1 + i, item == "Total"
            put(ws, r, 1, item, bold=last, fill=SUB if last else None)
            crit = sections(4, 4) + ytd + (() if last else (f"FinanceData[{column}]", f"$A{r}"))
            for c, (formula, fmt) in {2: ("=" + total("Amount", "Actual", "ReportYear", *crit), MONEY),
                                      3: (f'=IF(HasBudget,{total("Amount", "Budget", "ReportYear", *crit)},"")', MONEY),
                                      4: (f'=IF(C{r}="","",B{r}-C{r})', SIGNED), 5: (f'=IF(C{r}="","",IFERROR(D{r}/C{r},""))', SPCT),
                                      6: (f'=IF(D{r}="","No budget",IF(ROUND(D{r},0)>0,"Unfavourable",IF(ROUND(D{r},0)<0,"Favourable","On budget")))', "@"),
                                      7: (f'=IF(COUNTIFS(FinanceData[FinancialYear],ReportYear-1,FinanceData[Organisation],OrgFilter)=0,"",{total("Amount", "Actual", "ReportYear-1", *crit)})', MONEY),
                                      8: (f'=IF(G{r}="","",IFERROR(B{r}/G{r}-1,""))', SPCT)}.items():
                put(ws, r, c, formula, fmt, last, SUB if last else None)
        end = top + 1 + len(items)
        variance_colours(ws, f"D{top + 1}:E{end}", f"D{top + 1}", reverse=True)
        return end

    end = expense_block(5, "Department", "Department", departments)
    end = expense_block(end + 3, "Expense category", "AccountGroup", groups)
    top = end + 3
    header(ws, top, ["Variance by department and month"] + MONTHS + ["Year"])
    for i, item in enumerate(departments):
        r = top + 1 + i
        put(ws, r, 1, item)
        for m in range(1, 13):
            crit = sections(4, 4) + ("FinanceData[FinancialMonth]", m, "FinanceData[Department]", f"$A{r}")
            put(ws, r, m + 1, f'=IF(HasBudget,{total("Amount", "Actual", "ReportYear", *crit)}-{total("Amount", "Budget", "ReportYear", *crit)},"")', SIGNED)
        put(ws, r, 14, f'=IF(HasBudget,SUM(B{r}:M{r}),"")', SIGNED, True)
    variance_colours(ws, f"B{top + 1}:N{top + len(departments)}", f"B{top + 1}", reverse=True)
    ws.cell(top + len(departments) + 2, 1, "A positive expense variance is over budget and unfavourable.").font = Font(italic=True, color=MUTE)
    ws.freeze_panes = "B4"

    # ---------------------------------------------------------------- Organisations
    ws = new_sheet(wb, "Organisations", "Profit and loss by organisation", [20] + [14.5] * 11)
    ws["A3"] = '="FY"&ReportYear&", December to "&\'Start here\'!B6'
    header(ws, 5, ["Organisation", "Net revenue", "Gross profit", "Operating expenses", "Operating profit", "Operating margin", "Budget operating profit",
                   "Variance", "Variance %", "Status", "Last year", "Change on last year"])
    for i, item in enumerate(orgs + ["Total"]):
        r, last = 6 + i, item == "Total"
        fill = SUB if last else None
        put(ws, r, 1, item, bold=last, fill=fill)
        pick = ytd + (() if last else ("FinanceData[Organisation]", f"$A{r}"))
        budgeted = f'COUNTIFS(FinanceData[Scenario],"Budget",FinanceData[FinancialYear],ReportYear' + ("" if last else f",FinanceData[Organisation],$A{r}") + ")>0"
        for c, (formula, fmt) in {2: ("=" + total("Profit", "Actual", "ReportYear", *sections(1, 2), *pick, org=False), MONEY),
                                  3: ("=" + total("Profit", "Actual", "ReportYear", *sections(1, 3), *pick, org=False), MONEY),
                                  4: ("=" + total("Amount", "Actual", "ReportYear", *sections(4, 4), *pick, org=False), MONEY),
                                  5: (f"=C{r}-D{r}", MONEY), 6: (f'=IF(B{r}=0,"",E{r}/B{r})', PCT),
                                  7: (f'=IF({budgeted},{total("Profit", "Budget", "ReportYear", *sections(1, 4), *pick, org=False)},"")', MONEY),
                                  8: (f'=IF(G{r}="","",E{r}-G{r})', SIGNED), 9: (f'=IF(G{r}="","",IFERROR(H{r}/ABS(G{r}),""))', SPCT),
                                  10: (f'=IF(H{r}="","No budget",IF(ROUND(H{r},0)>0,"Favourable",IF(ROUND(H{r},0)<0,"Unfavourable","On budget")))', "@"),
                                  11: (f'=IF(COUNTIFS(FinanceData[FinancialYear],ReportYear-1' + ("" if last else f",FinanceData[Organisation],$A{r}")
                                       + f')=0,"",{total("Profit", "Actual", "ReportYear-1", *sections(1, 4), *pick, org=False)})', MONEY),
                                  12: (f'=IF(K{r}="","",E{r}-K{r})', SIGNED)}.items():
            put(ws, r, c, formula, fmt, last, fill)
    variance_colours(ws, f"H6:I{6 + len(orgs)}", "H6")
    ws.cell(8 + len(orgs), 1, "France and Germany start in December 2011 and Australia in December 2012, so earlier periods are empty.").font = Font(italic=True, color=MUTE)
    ws.freeze_panes = "B6"

    # ---------------------------------------------------------------- Scenarios
    ws = new_sheet(wb, "Scenarios", "FY2014 projection: base, optimistic and pessimistic", [36] + [14] * 13)
    ws["A3"] = "Assumption-based projection. Not a budget, not an actual result and not a forecast from the source, which has no forecast records."
    ws["A3"].font = Font(bold=True, color="7A3E00")
    cases = list(assumptions.ScenarioName)
    header(ws, 5, ["Assumptions (change the yellow cells)"] + cases)
    for r, label, field, fmt in ((6, "Revenue growth", "RevenueGrowth", SPCT), (7, "Gross margin change (percentage points)", "GrossMarginChange", SPCT), (8, "Operating expense growth", "ExpenseGrowth", SPCT)):
        put(ws, r, 1, label)
        for c, value in enumerate(assumptions[field], 2):
            put(ws, r, c, float(value), fmt, True, INPUT)
    dv = DataValidation(type="decimal", operator="between", formula1="-1", formula2="2", showErrorMessage=True, errorTitle="Check the value", error="Enter a percentage between -100% and 200%.")
    ws.add_data_validation(dv)
    dv.add("B6:D8")
    header(ws, 10, ["Result, full year"] + cases + ["FY2013 actual"])
    base = lambda kind, lo, hi, *more: total(kind, "Actual", "2013", *sections(lo, hi), *more)
    for r, label, fmt in ((11, "Net revenue", MONEY), (12, "Gross profit", MONEY), (13, "Operating expenses", MONEY), (14, "Operating profit", MONEY), (15, "Gross profit margin", PCT),
                          (16, "Operating profit margin", PCT), (17, "Change in operating profit", SIGNED), (18, "Change in operating profit %", SPCT), (19, "Expense growth that keeps profit at the FY2013 level", SPCT)):
        put(ws, r, 1, label, bold=r == 14)
    ws.row_dimensions[19].height = 32
    ws["A19"].alignment = Alignment(wrap_text=True)
    for c, formula in ((11, base("Profit", 1, 2)), (12, base("Profit", 1, 3)), (13, base("Amount", 4, 4)), (14, "E12-E13")):
        put(ws, c, 5, "=" + formula, MONEY, c == 14)
    put(ws, 15, 5, '=IFERROR(E12/E11,"")', PCT)
    put(ws, 16, 5, '=IFERROR(E14/E11,"")', PCT)
    for c in "BCD":
        i = "ABCD".index(c) + 1
        for r, formula, fmt in ((11, f"=$E$11*(1+{c}6)", MONEY), (12, f"={c}11*($E$15+{c}7)", MONEY), (13, f"=$E$13*(1+{c}8)", MONEY), (14, f"={c}12-{c}13", MONEY),
                                (15, f'=IFERROR({c}12/{c}11,"")', PCT), (16, f'=IFERROR({c}14/{c}11,"")', PCT), (17, f"={c}14-$E$14", SIGNED),
                                (18, f'=IFERROR({c}17/ABS($E$14),"")', SPCT), (19, f'=IFERROR(({c}12-$E$14)/$E$13-1,"")', SPCT)):
            put(ws, r, i, formula, fmt, r == 14)
    variance_colours(ws, "B17:D18", "B17")
    header(ws, 21, ["Monthly operating profit"] + MONTHS + ["Year"])
    support = 28
    ws.cell(support - 1, 1, "FY2013 actuals used in the calculation").font = Font(bold=True, color=MUTE)
    for r, label, kind, lo, hi in ((support, "Net revenue", "Profit", 1, 2), (support + 1, "Gross profit", "Profit", 1, 3), (support + 2, "Operating expenses", "Amount", 4, 4)):
        put(ws, r, 1, label)
        for m in range(1, 13):
            put(ws, r, m + 1, "=" + base(kind, lo, hi, "FinanceData[FinancialMonth]", m), MONEY)
        put(ws, r, 14, f"=SUM(B{r}:M{r})", MONEY)
    put(ws, 22, 1, "FY2013 actual")
    for i, case in enumerate(cases):
        put(ws, 23 + i, 1, f"{case} projection")
    for m in range(2, 14):
        c = L(m)
        put(ws, 22, m, f"={c}{support + 1}-{c}{support + 2}", MONEY)
        for i, s in enumerate("BCD"):
            put(ws, 23 + i, m, f"=(1+${s}$6)*({c}{support + 1}+{c}{support}*${s}$7)-{c}{support + 2}*(1+${s}$8)", MONEY)
    for r in range(22, 26):
        put(ws, r, 14, f"=SUM(B{r}:M{r})", MONEY, True)
    chart = LineChart()
    chart.title, chart.height, chart.width = "Monthly operating profit: FY2013 actual and FY2014 projections", 9, 28
    chart.add_data(Reference(ws, min_col=1, max_col=13, min_row=22, max_row=25), from_rows=True, titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=2, max_col=13, min_row=21))
    for s, colour, dash in zip(chart.series, (INK, BLUE, "00735C", "B3261E"), (None, "dash", "dash", "dash")):
        s.graphicalProperties.line.solidFill, s.graphicalProperties.line.width, s.smooth = colour, 22000, False
        if dash:
            s.graphicalProperties.line.dashStyle = dash
    chart.x_axis.delete = chart.y_axis.delete = False
    chart.x_axis.tickLblPos, chart.y_axis.number_format, chart.legend.position = "low", "#,##0", "b"
    tidy(chart)
    ws.add_chart(chart, "A33")

    # ---------------------------------------------------------------- Currency
    ws = new_sheet(wb, "Currency", "Currency assumptions and their effect", [40, 16, 18, 18, 18, 16, 16], notice=False)
    ws["A2"] = "The source does not state the currency of any amount. The rates below are inferred from the data and are not official rates."
    ws["A2"].font = Font(bold=True, color="7A3E00")
    header(ws, 4, ["Currency", "USD per unit", "Basis"])
    for r, x in enumerate(rates.itertuples(), 5):
        put(ws, r, 1, x.CurrencyCode)
        put(ws, r, 2, float(x.UsdPerUnit), "0.00")
        put(ws, r, 3, x.Basis)
    put(ws, 10, 1, "Canada's FY2011 expense budget is treated as already in USD, because only then does it match actual spending as it does in the US divisions.")
    header(ws, 12, ["FY2011, all organisations", "Actual operating profit", "Budget operating profit", "Variance", "Variance %", "From gross profit", "From expenses"])

    def fixed(column, scenario, lo, hi, *more):
        return (f'SUMIFS(FinanceData[{column}],FinanceData[Scenario],"{scenario}",FinanceData[FinancialYear],2011,FinanceData[PostingType],"Monthly posting",'
                + ",".join(str(x) for x in sections(lo, hi) + more) + ")")

    canada = fixed("AmountUsd", "Budget", 4, 4, "FinanceData[Organisation]", '"Canada"')
    for r, label, column, extra in ((13, "Stored values (mixed currencies, not a valid total)", "ProfitStored", ""), (14, "Estimated USD (reported view)", "ProfitUsd", ""),
                                    (15, "Estimated USD if Canada's expense budget were in CAD", "ProfitUsd", f"+{canada}*(1-$B$6)")):
        put(ws, r, 1, label, bold=r == 14)
        put(ws, r, 2, "=" + fixed(column, "Actual", 1, 4), MONEY)
        put(ws, r, 3, "=" + fixed(column, "Budget", 1, 4) + extra, MONEY)
        put(ws, r, 4, f"=B{r}-C{r}", SIGNED)
        put(ws, r, 5, f"=D{r}/C{r}", SPCT)
        put(ws, r, 6, f"={fixed(column, 'Actual', 1, 3)}-{fixed(column, 'Budget', 1, 3)}", SIGNED)
        put(ws, r, 7, f"=D{r}-F{r}", SIGNED)
        ws.cell(r, 1).alignment = Alignment(wrap_text=True)
        ws.row_dimensions[r].height = 32
    variance_colours(ws, "D13:G15", "D13")
    ws["A17"] = "Under every treatment, lower gross profit is the largest cause of the shortfall. The size of the expense problem depends on the currency assumption."

    # ---------------------------------------------------------------- Checks
    ws = new_sheet(wb, "Checks", "Workbook totals compared with SQL Server", [18, 12, 12, 22] + [16] * 10, notice=False)
    put(ws, 4, 1, "Failed checks", bold=True)
    header(ws, 6, ["Basis", "Scenario", "Year", "Posting type", "Net revenue", "Gross profit", "Operating expenses", "Operating profit", "Net income",
                   "Largest difference from SQL", "Result"])
    for i in range(1, len(control) + 1):
        r = 6 + i
        for c, field in enumerate(("BasisName", "Scenario", "FinancialYear", "PostingType"), 1):
            put(ws, r, c, f"=INDEX(SqlControl[{field}],{i})")
        differences = []
        for c, (field, kind, lo, hi) in enumerate((("NetRevenue", "Profit", 1, 2), ("GrossProfit", "Profit", 1, 3), ("OperatingExpenses", "Amount", 4, 4),
                                                    ("OperatingProfit", "Profit", 1, 4), ("NetIncome", "Profit", 1, 6)), 5):
            put(ws, r, c, f'=SUMIFS(CHOOSE(IF($A{r}="Stored values",2,1),FinanceData[{kind}Usd],FinanceData[{kind}Stored]),FinanceData[Scenario],$B{r},'
                          f'FinanceData[FinancialYear],$C{r},FinanceData[PostingType],$D{r},{",".join(sections(lo, hi))})', "#,##0.00")
            differences.append(f"ABS({L(c)}{r}-INDEX(SqlControl[{field}],{i}))")
        put(ws, r, 10, f"=MAX({','.join(differences)})", "0.00")
        put(ws, r, 11, f'=IF(J{r}<0.01,"OK","Different")', "@")
    end = 6 + len(control)
    put(ws, end + 2, 1, "Rows in the data table", bold=True)
    put(ws, end + 2, 5, "=ROWS(FinanceData[PeriodKey])", "#,##0")
    put(ws, end + 2, 11, f'=IF(E{end + 2}={len(data)},"OK","Changed")', "@")
    put(ws, end + 3, 1, "Months with a budget", bold=True)
    put(ws, end + 3, 5, '=SUMPRODUCT(--(COUNTIFS(FinanceData[Scenario],"Budget",FinanceData[FinancialMonth],{1,2,3,4,5,6,7,8,9,10,11,12},FinanceData[FinancialYear],2011)>0))', "0")
    put(ws, end + 3, 11, f'=IF(E{end + 3}=12,"OK","Changed")', "@")
    put(ws, end + 4, 1, "Rows with an unknown section", bold=True)
    put(ws, end + 4, 5, '=ROWS(FinanceData[SectionOrder])-COUNTIFS(FinanceData[SectionOrder],">=1",FinanceData[SectionOrder],"<=6")', "0")
    put(ws, end + 4, 11, f'=IF(E{end + 4}=0,"OK","Different")', "@")
    ws["B4"] = f'=COUNTA(K7:K{end + 4})-COUNTIF(K7:K{end + 4},"OK")'
    ws["B4"].font = Font(bold=True)
    ws.conditional_formatting.add(f"K7:K{end + 4}", FormulaRule(formula=['K7="OK"'], fill=GOOD))
    ws.conditional_formatting.add(f"K7:K{end + 4}", FormulaRule(formula=['AND(K7<>"",K7<>"OK")'], fill=BAD))
    ws.cell(end + 6, 1, "The rows marked Year-end adjustment are the three adjustment batches. They are not part of the report sheets.").font = Font(italic=True, color=MUTE)

    data_sheet(wb, "Data", "FinanceData", data)
    data_sheet(wb, "SQL totals", "SqlControl", control)
    for name in ("Data", "SQL totals"):
        wb[name].sheet_properties.tabColor = "9AA5AE"
    wb["Start here"].sheet_properties.tabColor = BLUE
    wb.properties.creator = wb.properties.lastModifiedBy = "Delta-Vortex"
    wb.properties.title = "Financial management report"
    wb.calculation.fullCalcOnLoad = True
    OUT.parent.mkdir(exist_ok=True)
    wb.save(OUT)
    print(f"Wrote {OUT.relative_to(db.ROOT).as_posix()} with {len(data):,} data rows")


if __name__ == "__main__":
    main()
