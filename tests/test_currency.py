"""The inferred rates stay supported by the data, and US amounts are never converted."""
import currency_evidence
import pytest


def test_us_amounts_are_not_converted(q):
    d = q("""SELECT MAX(ABS(f.AmountUsd - f.AmountStored)) AS d FROM fin.FactFinance f
             JOIN fin.DimOrganization o ON o.OrganizationKey = f.OrganizationKey WHERE o.CurrencyCode = N'USD'""").iloc[0, 0]
    assert d == 0


def test_assumed_rate_is_the_best_rate(con):
    e = currency_evidence.rate_evidence(con)
    assert len(e) == 4
    assert (e.AssumedRate - e.BestRate).abs().max() < 1e-6
    assert (e.BestScore > 0.9).all()
    assert (e.NextBestScore < 0.6).all()


def test_canadian_expense_budget_matches_us_pattern_only_in_usd(con):
    e = currency_evidence.canada_budget_evidence(con).set_index("SectionOrder").loc[4]
    assert abs(e.CanadaBudgetInUsd - e.UsDivisions) < 0.05
    assert abs(e.CanadaBudgetInCad - e.UsDivisions) > 0.4


@pytest.mark.parametrize("order", [1, 3])
def test_canadian_sales_and_cost_budgets_match_us_pattern_only_in_cad(con, order):
    e = currency_evidence.canada_budget_evidence(con).set_index("SectionOrder").loc[order]
    assert abs(e.CanadaBudgetInCad - e.UsDivisions) < 0.08
    assert abs(e.CanadaBudgetInUsd - e.UsDivisions) > 0.2
