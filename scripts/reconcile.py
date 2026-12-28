"""Compare every exported Power BI figure, and the saved Excel workbook, with SQL Server.

Power BI: validation/powerbi_export.tsv is the copied result of the DAX query "Reconciliation export".
The expected values start from amounts queried from SQL Server. The measure logic is written again here in Python,
so an error in a DAX measure shows up as a difference.
"""
import sys

import pandas as pd
from openpyxl import load_workbook

import db

EXPORT = db.ROOT / "validation" / "powerbi_export.tsv"
REPORT = db.ROOT / "validation" / "reconciliation.csv"
WORKBOOK = db.ROOT / "excel" / "Financial_Management_Report.xlsx"
BUDGET_MONTHS = [201012, *range(201101, 201112)]
MONTHS = sorted([y * 100 + 12 for y in (2010, 2011, 2012)] + [y * 100 + m for y in (2011, 2012, 2013) for m in range(1, 12)])
CASES = {"base": (0.075, 0.0, 0.14), "optimistic": (0.125, 0.01, 0.075), "pessimistic": (0.0, -0.02, 0.14)}
LINES = {"Gross sales": (1, 1), "Returns and discounts": (2, 2), "Net revenue": (1, 2), "Cost of sales": (3, 3), "Gross profit": (1, 3),
         "Operating expenses": (4, 4), "Operating profit": (1, 4), "Other income and expense": (5, 5), "Taxes": (6, 6), "Net income": (1, 6)}
LIMITS = {"revenue": (1, 2), "gross_profit": (1, 3), "operating_profit": (1, 4)}


def year_of(period: int) -> int:
    return period // 100 + (period % 100 == 12)


def minus(a, b):
    return None if a is None and b is None else (a or 0) - (b or 0)


def ratio(a, b):
    return None if a is None or not b else a / b


class Selection:
    """One filter selection. None means that nothing matches, which Power BI shows as blank."""

    def __init__(self, rows, periods, department=False):
        self.periods, self.department = periods, department
        self.cube = self.add_up(rows)
        self.organisations = [self.add_up(g) for _, g in rows.groupby("Organisation")]

    @staticmethod
    def add_up(rows) -> dict:
        """Amounts per scenario, posting type, period and statement section: plain total and total with profit sign."""
        cube = {}
        for r in zip(rows.Scenario, rows.PostingType, rows.PeriodKey, rows.SectionOrder, rows.Amount, rows.ProfitSign):
            cell = cube.setdefault(r[:4], [0.0, 0.0])
            cell[0] += r[4]
            cell[1] += r[4] * r[5]
        return cube

    def total(self, scenario, lo, hi, periods, posting="Monthly posting", cube=None, unsigned=False):
        cube = self.cube if cube is None else cube
        cells = [cube[k] for p in periods for n in range(lo, hi + 1) if (k := (scenario, posting, p, n)) in cube]
        return sum(c[0 if unsigned else 1] for c in cells) if cells else None

    def value(self, name, scenario="Actual", periods=None, cube=None):
        periods = self.periods if periods is None else periods
        if name == "expenses":
            return self.total(scenario, 4, 4, periods, cube=cube, unsigned=True)
        return None if self.department else self.total(scenario, *LIMITS[name], periods, cube=cube)

    def variance(self, name):
        budget = self.value(name, "Budget")
        return None if budget is None else minus(self.value(name, periods=[p for p in self.periods if p in BUDGET_MONTHS]), budget)

    def impact(self, lo, hi):
        periods = [p for p in self.periods if p in BUDGET_MONTHS]
        return minus(self.total("Actual", lo, hi, periods), self.total("Budget", lo, hi, periods))

    def growth(self, name, by_organisation):
        change = prior_total = None
        for cube in self.organisations if by_organisation else [self.cube]:
            current = {p: self.value(name, periods=[p], cube=cube) for p in self.periods}
            prior = {p: self.value(name, periods=[p - 100], cube=cube) for p in self.periods}
            for p in self.periods:
                if current[p] is not None and prior[p] is not None:
                    change, prior_total = (change or 0) + current[p] - prior[p], (prior_total or 0) + prior[p]
        return change, prior_total

    def measures(self):
        out = {}
        for name in ("revenue", "gross_profit", "expenses", "operating_profit"):
            out[f"actual_{name}"], out[f"budget_{name}"] = self.value(name), self.value(name, "Budget")
            key = "expense" if name == "expenses" else name
            out[f"{key}_variance"] = self.variance(name)
            out[f"{key}_variance_pct"] = ratio(out[f"{key}_variance"], out[f"budget_{name}"])
        out["net_income"] = None if self.department else self.total("Actual", 1, 6, self.periods)
        out["gross_margin"] = ratio(out["actual_gross_profit"], out["actual_revenue"])
        out["operating_margin"] = ratio(out["actual_operating_profit"], out["actual_revenue"])
        out["budget_gross_margin"] = ratio(out["budget_gross_profit"], out["budget_revenue"])
        out["budget_operating_margin"] = ratio(out["budget_operating_profit"], out["budget_revenue"])
        out["profit_impact"], out["revenue_impact"] = self.impact(1, 4), self.impact(1, 2)
        out["cost_impact"], out["expense_impact"] = self.impact(3, 3), self.impact(4, 4)
        out["months_below_budget"] = None
        if out["budget_operating_profit"] is not None:
            out["months_below_budget"] = sum(
                (minus(self.value("operating_profit", periods=[p]), self.value("operating_profit", "Budget", [p])) or 0) < 0
                for p in self.periods if p in BUDGET_MONTHS and self.value("operating_profit", "Budget", [p]) is not None)
        adjustment = "Year-end adjustment"
        out["adjustment_expenses"] = self.total("Actual", 4, 4, self.periods, adjustment, unsigned=True)
        out["adjustment_other"] = self.total("Actual", 5, 5, self.periods, adjustment)
        out["adjustment_net"] = None if out["adjustment_expenses"] is None else round(self.total("Actual", 1, 6, self.periods, adjustment), 2)
        base = self.fy2013
        revenue, gross, expenses = (self.value(n, periods=base) for n in ("revenue", "gross_profit", "expenses"))
        out["fy2013_operating_profit"] = self.value("operating_profit", periods=base)
        for case, (g, m, e) in CASES.items():
            nothing = revenue is None and gross is None and expenses is None
            out[f"{case}_projection"] = None if nothing else ((gross or 0) + (revenue or 0) * m) * (1 + g) - (expenses or 0) * (1 + e)
        years = {year_of(p) for p in self.periods}
        months = [p for p in self.periods if p in MONTHS]
        ytd = [p for p in MONTHS if len(years) == 1 and months and year_of(p) in years and p % 100 % 12 <= max(m % 100 % 12 for m in months)]
        for name in ("revenue", "expenses", "operating_profit"):
            out[f"ytd_actual_{name}"], out[f"ytd_budget_{name}"] = (self.value(name, s, ytd) if ytd else None for s in ("Actual", "Budget"))
            out[f"ytd_variance_{name}"] = None if out[f"ytd_budget_{name}"] is None else minus(out[f"ytd_actual_{name}"], out[f"ytd_budget_{name}"])
            out[f"prior_{name}"] = self.value(name, periods=[p - 100 for p in self.periods])
            change, _ = self.growth(name, False)
            prior = self.value(name, periods=[p - 100 for p in months])
            out[f"yoy_change_{name}"] = change
            out[f"yoy_pct_{name}"] = ratio(change, prior) if prior is not None and prior > 0 else None
            change, prior = self.growth(name, True)
            out[f"lfl_pct_{name}"] = ratio(change, prior) if prior is not None and prior > 0 else None
        return out

    def line(self, name, revenue):
        lo, hi = LINES[name]
        actual = self.total("Actual", lo, hi, self.periods)
        budget = self.total("Budget", lo, hi, self.periods) if hi <= 4 else None
        variance = None if budget is None else minus(self.total("Actual", lo, hi, [p for p in self.periods if p in BUDGET_MONTHS]), budget)
        return {"line_actual": actual, "line_budget": budget, "line_variance": variance,
                "line_variance_pct": ratio(variance, abs(budget) if budget else None), "line_pct_of_revenue": ratio(actual, revenue)}


def expected_values(con) -> dict:
    rows = db.query(con, """
        SELECT CASE WHEN f.BasisName = N'Estimated USD' THEN 1 ELSE 2 END AS Basis, f.PeriodKey, f.PostingType, f.Scenario, o.OrganizationName AS Organisation,
               d.DepartmentName AS Department, a.AccountName AS Account, a.SectionOrder, f.ProfitSign, SUM(f.Amount) AS Amount
        FROM fin.vw_FactByBasis AS f JOIN fin.DimOrganization AS o ON o.OrganizationKey = f.OrganizationKey
        JOIN fin.DimDepartment AS d ON d.DepartmentKey = f.DepartmentKey JOIN fin.DimAccount AS a ON a.AccountKey = f.AccountKey
        GROUP BY f.BasisName, f.PeriodKey, f.PostingType, f.Scenario, o.OrganizationName, d.DepartmentName, a.AccountName, a.SectionOrder, f.ProfitSign""")
    every = sorted(rows.PeriodKey.unique())
    fy2013 = [p for p in MONTHS if year_of(p) == 2013]
    expected = {}

    def add(basis, kind, key, data, periods, department=False, limited=False):
        s = Selection(data, periods, department)
        s.fy2013 = [p for p in fy2013 if p in periods] if limited else fy2013
        for item, value in s.measures().items():
            expected[(basis, kind, key, item)] = value

    for basis, b in rows.groupby("Basis"):
        add(basis, "all", "-", b, every)
        for p in every:
            add(basis, "month", str(p), b, [p], limited=True)
        for o, r in b.groupby("Organisation"):
            add(basis, "organisation", o, r, every)
        for y in (2011, 2012, 2013):
            periods = [p for p in every if year_of(p) == y]
            add(basis, "year", str(y), b, periods)
            for d in b.Department.unique():
                add(basis, "year_department", f"{y}|{d}", b[b.Department == d], periods, True)
            for a in b.Account.unique():
                add(basis, "year_account", f"{y}|{a}", b[b.Account == a], periods)
            for o in [None, *b.Organisation.unique()]:
                r = b if o is None else b[b.Organisation == o]
                if o:
                    add(basis, "year_organisation", f"{y}|{o}", r, periods)
                    for d in b.Department.unique():
                        add(basis, "year_organisation_department", f"{y}|{o}|{d}", r[r.Department == d], periods, True)
                s = Selection(r, periods)
                for name in LINES:
                    kind, key = ("year_organisation_line", f"{y}|{o}|{name}") if o else ("year_line", f"{y}|{name}")
                    for item, value in s.line(name, s.value("revenue")).items():
                        expected[(basis, kind, key, item)] = value
    return expected


def same(shown, value) -> bool:
    if shown is None or value is None:
        return shown is None and value is None
    return abs(shown - value) <= (1e-7 if abs(value) < 100 else 0.005)


def check_power_bi(con) -> int:
    export = pd.read_csv(EXPORT, sep="\t", dtype=str, keep_default_na=False)
    export.columns = [c.strip("[]") for c in export.columns]
    shown = {(int(r.Basis), r.Selection, r.Key, r.Item): (float(r.Value) if r.Value.strip() else None) for r in export.itertuples()}
    expected = expected_values(con)
    if len(shown) != len(export):
        raise SystemExit("The export has duplicate rows")
    missing, extra = expected.keys() - shown.keys(), shown.keys() - expected.keys()
    result = pd.DataFrame([(*k, shown[k], expected[k], "OK" if same(shown[k], expected[k]) else "DIFFERENT") for k in sorted(expected.keys() & shown.keys())],
                          columns=["Basis", "Selection", "Key", "Item", "PowerBI", "SQL", "Result"])
    summary = result.groupby(["Basis", "Selection"]).Result.agg(Figures="size", Matching=lambda r: (r == "OK").sum(), ).reset_index()
    filled = result.dropna(subset=["SQL"]).groupby(["Basis", "Selection"]).size().rename("NotBlank").reset_index()
    summary.merge(filled, how="left").to_csv(REPORT, index=False, lineterminator="\n")
    wrong = result[result.Result != "OK"]
    print(summary.to_string(index=False))
    print(f"\nPower BI: {len(result) - len(wrong):,} of {len(expected):,} figures match ({result.SQL.notna().sum():,} have a value, the rest are blank on both sides)")
    if len(wrong):
        print(wrong.groupby("Item").size().to_string())
        print(wrong.head(25).to_string(index=False))
    if missing or extra:
        print(f"Missing in export: {len(missing)} {sorted(missing)[:5]}\nNot expected: {len(extra)} {sorted(extra)[:5]}")
    return len(wrong) + len(missing) + len(extra)


def check_excel(con) -> int:
    book = load_workbook(WORKBOOK, read_only=True, data_only=True)
    totals = db.query(con, "SELECT * FROM fin.vw_ControlTotals")
    fields = ["NetRevenue", "GrossProfit", "OperatingExpenses", "OperatingProfit", "NetIncome"]
    checked = wrong = 0
    for row in book["Checks"].iter_rows(min_row=7, max_row=6 + len(totals), max_col=9, values_only=True):
        sql = totals[(totals.BasisName == row[0]) & (totals.Scenario == row[1]) & (totals.FinancialYear == row[2]) & (totals.PostingType == row[3])].iloc[0]
        for field, value in zip(fields, row[4:9]):
            checked, wrong = checked + 1, wrong + (abs(value - sql[field]) > 0.005)
    sensitivity = db.query(con, "SELECT ActualProfit, BudgetProfit, ProfitVariance FROM fin.vw_CurrencySensitivity ORDER BY Treatment")
    for row, sql in zip(book["Currency"].iter_rows(min_row=13, max_row=15, min_col=2, max_col=4, values_only=True), sensitivity.itertuples(index=False)):
        for value, target in zip(row, sql):
            checked, wrong = checked + 1, wrong + (abs(value - target) > 0.005)
    projection = db.query(con, """SELECT SUM(NetRevenue) AS r, SUM(GrossProfit) AS g, SUM(OperatingExpenses) AS e, SUM(OperatingProfit) AS p FROM fin.vw_Projection
                                  WHERE BasisName = N'Estimated USD' GROUP BY ScenarioKey ORDER BY ScenarioKey""")
    cells = list(book["Scenarios"].iter_rows(min_row=11, max_row=14, min_col=2, max_col=4, values_only=True))
    for column in range(3):
        for line in range(4):
            checked, wrong = checked + 1, wrong + (abs(cells[line][column] - projection.iloc[column, line]) > 0.005)
    print(f"Excel: {checked - wrong} of {checked} saved workbook figures match SQL")
    return wrong


if __name__ == "__main__":
    connection = db.connect()
    problems = check_excel(connection) + check_power_bi(connection)
    print("ALL FIGURES MATCH" if problems == 0 else f"{problems} DIFFERENCES")
    sys.exit(1 if problems else 0)
