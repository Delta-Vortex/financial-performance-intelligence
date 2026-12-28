"""Financial calculations compared with an independent pandas calculation."""
import pytest

BASES = {"Stored values": "Amount", "Estimated USD": "Usd"}
TOLERANCE = 0.01


def signed(frame, column, sections):
    part = frame[frame.Section.isin(sections)]
    return (part[column] * part.Sign).sum()


@pytest.mark.parametrize("basis", BASES)
@pytest.mark.parametrize("scenario", [1, 2])
@pytest.mark.parametrize("year", [2011, 2012, 2013])
def test_profit_and_loss_by_year(q, raw, basis, scenario, year):
    r = raw[(raw.Scenario == scenario) & (raw.Year == year) & ~raw.Adjustment]
    s = q(f"""SELECT SUM(NetRevenue) AS NetRevenue, SUM(GrossProfit) AS GrossProfit, SUM(OperatingProfit) AS OperatingProfit, SUM(NetIncome) AS NetIncome
              FROM fin.vw_ProfitAndLoss WHERE BasisName = N'{basis}' AND FinancialYear = {year} AND PostingType = N'Monthly posting'
              AND Scenario = N'{"Actual" if scenario == 1 else "Budget"}'""").iloc[0]
    if scenario == 2 and year > 2011:
        assert r.empty and s.isna().all()  # a missing budget stays blank, not zero
        return
    c = BASES[basis]
    assert s.NetRevenue == pytest.approx(signed(r, c, ["Sales", "Deductions"]), abs=TOLERANCE)
    assert s.GrossProfit == pytest.approx(signed(r, c, ["Sales", "Deductions", "Cost"]), abs=TOLERANCE)
    assert s.OperatingProfit == pytest.approx(signed(r, c, ["Sales", "Deductions", "Cost", "Expenses"]), abs=TOLERANCE)
    assert s.NetIncome == pytest.approx((r[c] * r.Sign).sum(), abs=TOLERANCE)


@pytest.mark.parametrize("basis", BASES)
def test_monthly_operating_profit(q, raw, basis):
    r = raw[~raw.Adjustment & raw.Section.isin(["Sales", "Deductions", "Cost", "Expenses"])]
    expected = (r[BASES[basis]] * r.Sign).groupby([r.Scenario, r.Period]).sum()
    s = q(f"""SELECT Scenario, PeriodKey, SUM(OperatingProfit) AS v FROM fin.vw_ProfitAndLoss
              WHERE BasisName = N'{basis}' AND PostingType = N'Monthly posting' GROUP BY Scenario, PeriodKey""")
    assert len(s) == len(expected) == 48
    for row in s.itertuples():
        assert row.v == pytest.approx(expected[(1 if row.Scenario == "Actual" else 2, row.PeriodKey)], abs=TOLERANCE)


def test_variances_exist_only_where_a_budget_exists(q):
    v = q("SELECT DISTINCT PeriodKey FROM fin.vw_BudgetVariance").PeriodKey
    assert v.min() == 201012 and v.max() == 201111 and len(v) == 12


def test_favourable_and_unfavourable(q):
    v = q("""SELECT a.AccountCode, v.Actual, v.Budget, v.VarianceStatus FROM fin.vw_BudgetVariance v
             JOIN fin.DimAccount a ON a.AccountKey = v.AccountKey WHERE v.Budget IS NOT NULL AND v.Actual IS NOT NULL""")
    revenue = v.AccountCode.isin([4200, 4500])
    higher = v.Actual > v.Budget
    changed = (v.Actual - v.Budget) != 0
    good = v.VarianceStatus == "Favourable"
    assert (good[revenue & changed] == higher[revenue & changed]).all()
    assert (good[~revenue & changed] == ~higher[~revenue & changed]).all()
    assert (v.VarianceStatus[~changed] == "On budget").all()


@pytest.mark.parametrize("basis", BASES)
def test_contributors_add_up_to_the_profit_variance(q, basis):
    v = q(f"SELECT SUM(ProfitImpact) AS v FROM fin.vw_BudgetVariance WHERE BasisName = N'{basis}' AND Budget IS NOT NULL").iloc[0, 0]
    p = q(f"""SELECT SUM(CASE WHEN Scenario = N'Actual' THEN OperatingProfit ELSE -OperatingProfit END) AS v FROM fin.vw_ProfitAndLoss
              WHERE BasisName = N'{basis}' AND FinancialYear = 2011 AND PostingType = N'Monthly posting'""").iloc[0, 0]
    unbudgeted = q(f"""SELECT a.AccountName, SUM(v.Actual) AS Actual FROM fin.vw_BudgetVariance v JOIN fin.DimAccount a ON a.AccountKey = v.AccountKey
                       WHERE v.BasisName = N'{basis}' AND v.VarianceStatus = N'No budget' AND a.SectionOrder <= 4 GROUP BY a.AccountName""")
    assert list(unbudgeted.AccountName) == ["Other Travel Related"]
    assert v - unbudgeted.Actual.sum() == pytest.approx(p, abs=TOLERANCE)


def test_every_operating_cell_has_both_actual_and_budget(q):
    assert q("""SELECT v.PeriodKey FROM fin.vw_BudgetVariance v JOIN fin.DimAccount a ON a.AccountKey = v.AccountKey
                WHERE v.BasisName = N'Stored values' AND v.Budget IS NOT NULL AND v.Actual IS NULL""").empty


def test_year_to_date(q, raw):
    r = raw[(raw.Scenario == 1) & ~raw.Adjustment & (raw.Year == 2013) & (raw.Period <= 201305) & raw.Section.isin(["Sales", "Deductions"])]
    s = q("SELECT YtdActualRevenue, YtdBudgetRevenue FROM fin.vw_YearToDate WHERE BasisName = N'Estimated USD' AND PeriodKey = 201305").iloc[0]
    assert s.YtdActualRevenue == pytest.approx((r.Usd * r.Sign).sum(), abs=TOLERANCE)
    assert s.isna().YtdBudgetRevenue


@pytest.mark.parametrize("year, orgs", [(2012, {3, 4, 5, 6, 7, 8}), (2013, {3, 4, 5, 6, 7, 8, 11, 12})])
def test_like_for_like_scope(q, year, orgs):
    y = q(f"SELECT PeriodKey, OrganizationKey, IsLikeForLike FROM fin.vw_YearOnYear WHERE BasisName = N'Estimated USD' AND FinancialYear = {year}")
    assert set(y[y.IsLikeForLike == 1].OrganizationKey) == orgs
    assert (y[y.IsLikeForLike == 1].groupby("OrganizationKey").PeriodKey.nunique() == 12).all()


def test_year_on_year_prior_equals_last_year(q):
    s = q("""SELECT (SELECT SUM(PriorNetRevenue) FROM fin.vw_YearOnYear WHERE BasisName = N'Estimated USD' AND FinancialYear = 2013) AS prior,
                    (SELECT SUM(NetRevenue) FROM fin.vw_ProfitAndLoss WHERE BasisName = N'Estimated USD' AND FinancialYear = 2012
                     AND Scenario = N'Actual' AND PostingType = N'Monthly posting') AS last""").iloc[0]
    assert s.prior == pytest.approx(s["last"], abs=TOLERANCE)


def test_projection_uses_fy2013_and_the_stated_assumptions(q, raw):
    r = raw[(raw.Scenario == 1) & ~raw.Adjustment & (raw.Year == 2013)]
    revenue = signed(r, "Usd", ["Sales", "Deductions"])
    margin = signed(r, "Usd", ["Sales", "Deductions", "Cost"]) / revenue
    expenses = -signed(r, "Usd", ["Expenses"])
    p = q("SELECT ScenarioName, SUM(OperatingProfit) AS v FROM fin.vw_Projection WHERE BasisName = N'Estimated USD' GROUP BY ScenarioName").set_index("ScenarioName").v
    for name, growth, change, cost in (("Base", 0.075, 0.0, 0.14), ("Optimistic", 0.125, 0.01, 0.075), ("Pessimistic", 0.0, -0.02, 0.14)):
        assert p[name] == pytest.approx(revenue * (1 + growth) * (margin + change) - expenses * (1 + cost), abs=TOLERANCE)


def test_currency_sensitivity_agrees_with_the_main_views(q):
    s = q("SELECT * FROM fin.vw_CurrencySensitivity ORDER BY Treatment").ProfitVariance
    p = q("""SELECT BasisName, SUM(CASE WHEN Scenario = N'Actual' THEN OperatingProfit ELSE -OperatingProfit END) AS v FROM fin.vw_ProfitAndLoss
             WHERE FinancialYear = 2011 AND PostingType = N'Monthly posting' GROUP BY BasisName""").set_index("BasisName").v
    assert s[0] == pytest.approx(p["Stored values"], abs=TOLERANCE)
    assert s[1] == pytest.approx(p["Estimated USD"], abs=TOLERANCE)
