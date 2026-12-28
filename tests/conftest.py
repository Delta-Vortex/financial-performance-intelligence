import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import db  # noqa: E402

# Written out by hand from the account list, so the tests do not reuse the operator logic in the views
SALES, DEDUCTIONS, COST = (4110, 4200, 4500), (4130, 4140), (5020, 5050)
RATES = {8: 0.66, 11: 0.94, 12: 0.94, 13: 0.57}
ADJUSTMENTS = (20111228, 20121227, 20131228)


@pytest.fixture(scope="session")
def con():
    return db.connect()


@pytest.fixture(scope="session")
def q(con):
    return lambda sql: db.query(con, sql)


@pytest.fixture(scope="session")
def raw(q) -> pd.DataFrame:
    """Independent calculation in pandas, straight from the Microsoft tables."""
    f = q("""SELECT f.DateKey, f.OrganizationKey AS Org, f.DepartmentGroupKey AS Dept, f.ScenarioKey AS Scenario,
                    a.AccountCodeAlternateKey AS Code, a.AccountDescription AS Account, f.Amount
             FROM dbo.FactFinance AS f JOIN dbo.DimAccount AS a ON a.AccountKey = f.AccountKey""")

    def section(code):
        if code in SALES: return "Sales"
        if code in DEDUCTIONS: return "Deductions"
        if code in COST: return "Cost"
        if 6000 <= code < 7000: return "Expenses"
        if 8000 <= code <= 8040: return "Other"
        if code == 8500: return "Tax"
        return None

    f["Section"] = f.Code.map(section)
    f = f[f.Section.notna()].copy()
    f["Sign"] = [1 if s == "Sales" or (s == "Other" and c != 8010) else -1 for s, c in zip(f.Section, f.Code)]
    day, month, year = f.DateKey % 100, f.DateKey // 100 % 100, f.DateKey // 10000
    month = month.where(day != 1, month - 1)  # no posting falls on 1 January
    f["Period"] = year * 100 + month
    f["Year"] = year + (month == 12)
    f["Adjustment"] = f.DateKey.isin(ADJUSTMENTS)
    f["Rate"] = f.Org.map(RATES).fillna(1.0)
    f.loc[(f.Org == 8) & (f.Scenario == 2) & (f.Section == "Expenses"), "Rate"] = 1.0
    f["Usd"] = f.Amount * f.Rate
    return f
