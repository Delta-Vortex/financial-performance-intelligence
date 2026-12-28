"""Evidence for the inferred exchange rates.

If whole-dollar amounts were divided by a fixed rate, multiplying the stored amounts by that same rate gives values
that all share the same decimals. The score measures this: 1.00 means identical decimals, values near 0 mean random ones.
Every rate from 0.40 to 1.20 is tried in steps of 0.01. Double or half the best rate scores high by construction, because a
whole number times two is still whole, so those are left out of the runner-up.
"""
import numpy as np
import pandas as pd

import db

OUT = db.ROOT / "validation"


def score(amounts: np.ndarray, rate: float) -> float:
    return float(abs(np.exp(2j * np.pi * amounts * rate).mean()))


def rate_evidence(con) -> pd.DataFrame:
    rows = db.query(con, """
        SELECT f.OrganizationKey, f.AmountStored AS Amount
        FROM fin.FactFinance AS f JOIN fin.DimAccount AS a ON a.AccountKey = f.AccountKey
        WHERE f.Scenario = N'Actual' AND f.PostingType = N'Monthly posting' AND a.SectionOrder = 4
          AND ABS(f.AmountStored) < 8000""")
    orgs = db.query(con, """SELECT OrganizationKey, OrganizationName, CurrencyCode, CAST(UsdPerUnit AS float) AS UsdPerUnit
                            FROM fin.DimOrganization WHERE CurrencyCode <> N'USD' ORDER BY OrganizationKey""")
    grid = np.round(np.arange(0.40, 1.205, 0.01), 2)
    result = []
    for o in orgs.itertuples():
        amounts = rows.loc[rows.OrganizationKey == o.OrganizationKey, "Amount"].to_numpy(float)
        scores = sorted(((score(amounts, r), r) for r in grid), reverse=True)
        best = scores[0][1]
        others = [s for s in scores[1:] if round(s[1] / best, 6) not in (0.5, 2.0)]
        result.append(dict(Organisation=o.OrganizationName, Currency=o.CurrencyCode, AmountsTested=len(amounts),
                           AssumedRate=o.UsdPerUnit, BestRate=best, BestScore=round(scores[0][0], 3),
                           NextBestRate=others[0][1], NextBestScore=round(others[0][0], 3)))
    return pd.DataFrame(result)


def whole_number_evidence(con) -> pd.DataFrame:
    return db.query(con, """
        SELECT o.OrganizationName AS Organisation, o.CurrencyCode AS Currency, f.Scenario, COUNT(*) AS Amounts,
               SUM(CASE WHEN ABS(f.AmountStored - ROUND(f.AmountStored, 0)) > 0.001 THEN 1 ELSE 0 END) AS AmountsWithDecimals
        FROM fin.FactFinance AS f JOIN fin.DimOrganization AS o ON o.OrganizationKey = f.OrganizationKey
        WHERE f.PostingType = N'Monthly posting'
        GROUP BY o.OrganizationName, o.CurrencyCode, f.Scenario ORDER BY o.CurrencyCode, o.OrganizationName, f.Scenario""")


def canada_budget_evidence(con) -> pd.DataFrame:
    """Actual divided by budget. The plausible treatment is the one that behaves like the US divisions."""
    return db.query(con, """
        SELECT a.SectionOrder, a.StatementSection,
               SUM(CASE WHEN o.CurrencyCode = N'USD' AND f.Scenario = N'Actual' THEN f.AmountStored END)
             / SUM(CASE WHEN o.CurrencyCode = N'USD' AND f.Scenario = N'Budget' THEN f.AmountStored END) AS UsDivisions,
               SUM(CASE WHEN o.CurrencyCode = N'CAD' AND f.Scenario = N'Actual' THEN f.AmountStored END)
             / SUM(CASE WHEN o.CurrencyCode = N'CAD' AND f.Scenario = N'Budget' THEN f.AmountStored END) AS CanadaBudgetInCad,
               SUM(CASE WHEN o.CurrencyCode = N'CAD' AND f.Scenario = N'Actual' THEN f.AmountStored * 0.66 END)
             / SUM(CASE WHEN o.CurrencyCode = N'CAD' AND f.Scenario = N'Budget' THEN f.AmountStored END) AS CanadaBudgetInUsd
        FROM fin.FactFinance AS f
        JOIN fin.DimAccount AS a ON a.AccountKey = f.AccountKey
        JOIN fin.DimOrganization AS o ON o.OrganizationKey = f.OrganizationKey
        JOIN fin.DimPeriod AS p ON p.PeriodKey = f.PeriodKey
        WHERE p.HasBudget = 1 AND a.SectionOrder <= 4
        GROUP BY a.SectionOrder, a.StatementSection ORDER BY a.SectionOrder""")


def main(con=None) -> None:
    con = con or db.connect()
    for name, frame in (("currency_rates", rate_evidence(con)), ("currency_decimals", whole_number_evidence(con)),
                        ("currency_canada_budget", canada_budget_evidence(con))):
        frame.to_csv(OUT / f"{name}.csv", index=False, lineterminator="\n", float_format="%.4f")
        print(f"\n{name}\n{frame.to_string(index=False)}")


if __name__ == "__main__":
    main()
