"""Grain, hierarchies, reporting periods and completeness."""
import pandas as pd
import pytest


def one(frame):
    return frame.iloc[0, 0]


def test_source_row_count(q):
    assert one(q("SELECT COUNT(*) FROM dbo.FactFinance")) == 39409


def test_grain_is_unique(q):
    keys = "DateKey, OrganizationKey, DepartmentGroupKey, ScenarioKey, AccountKey"
    assert q(f"SELECT {keys} FROM dbo.FactFinance GROUP BY {keys} HAVING COUNT(*) > 1").empty


def test_no_postings_on_parent_accounts_or_organisations(q):
    assert one(q("SELECT COUNT(*) FROM dbo.FactFinance f WHERE EXISTS (SELECT 1 FROM dbo.DimAccount a WHERE a.ParentAccountKey = f.AccountKey)")) == 0
    assert one(q("SELECT COUNT(*) FROM dbo.FactFinance f WHERE EXISTS (SELECT 1 FROM dbo.DimOrganization o WHERE o.ParentOrganizationKey = f.OrganizationKey)")) == 0


def test_every_profit_and_loss_row_is_used_once(q, raw):
    fact = q("SELECT FinanceKey FROM fin.FactFinance")
    assert len(fact) == len(raw)
    assert fact.FinanceKey.is_unique


@pytest.mark.parametrize("table, key", [("DimAccount", "AccountKey"), ("DimOrganization", "OrganizationKey"),
                                       ("DimDepartment", "DepartmentKey"), ("DimPeriod", "PeriodKey"), ("PostingDate", "DateKey")])
def test_dimension_keys_are_unique(q, table, key):
    assert q(f"SELECT {key} FROM fin.{table}")[key].is_unique


def test_account_signs(q, raw):
    a = q("SELECT AccountCode, ProfitSign FROM fin.DimAccount").set_index("AccountCode").ProfitSign
    positive = {4200, 4500, 8000, 8020, 8030, 8040}
    assert set(a[a == 1].index) == positive
    assert set(a[a == -1].index) == set(a.index) - positive
    assert set(a.index) == set(raw.Code)


def test_only_first_of_month_postings_are_reassigned(q):
    p = q("SELECT DateKey, PeriodKey, IsReassigned FROM fin.PostingDate")
    moved = p[p.DateKey // 100 != p.PeriodKey]
    assert moved.set_index("DateKey").PeriodKey.to_dict() == {20110301: 201102, 20110501: 201104, 20110701: 201106, 20110801: 201107}
    assert (moved.IsReassigned == 1).all() and p.IsReassigned.sum() == 4


def test_every_month_has_exactly_one_monthly_posting(q):
    p = q("SELECT PeriodKey FROM fin.PostingDate WHERE PostingType = N'Monthly posting'").PeriodKey
    expected = pd.period_range("2010-12", "2013-11", freq="M")
    assert sorted(p) == [m.year * 100 + m.month for m in expected]


def test_adjustment_batches_are_identified(q):
    p = q("SELECT DateKey FROM fin.PostingDate WHERE PostingType = N'Year-end adjustment' ORDER BY DateKey")
    assert list(p.DateKey) == [20111228, 20121227, 20131228]


def test_adjustments_plus_monthly_postings_equal_source(q, raw):
    net = q("SELECT PostingType, SUM(NetIncome) AS n FROM fin.vw_ProfitAndLoss WHERE BasisName = N'Stored values' AND Scenario = N'Actual' GROUP BY PostingType")
    actual = raw[raw.Scenario == 1]
    assert len(net) == 2
    assert net.n.sum() == pytest.approx((actual.Amount * actual.Sign).sum(), abs=0.01)


def test_there_is_no_forecast(q):
    assert one(q("SELECT COUNT(*) FROM dbo.FactFinance WHERE ScenarioKey = 3")) == 0


def test_revenue_sits_in_one_department(q):
    d = q("SELECT DISTINCT f.DepartmentKey FROM fin.FactFinance f JOIN fin.DimAccount a ON a.AccountKey = f.AccountKey WHERE a.SectionOrder <= 3")
    assert list(d.DepartmentKey) == [6]
