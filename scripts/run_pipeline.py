"""Create the reporting views in SQL Server and export the analysis results."""
import re

import currency_evidence
import db

RESULTS = db.ROOT / "validation" / "sql_results"


def main() -> None:
    con = db.connect()
    for name in ("01_schema_and_assumptions.sql", "02_dimensions.sql", "03_fact.sql", "04_reporting_views.sql"):
        for batch in db.batches(db.ROOT / "sql" / name):
            db.execute(con, batch)
        print(f"Ran sql/{name}")
    RESULTS.mkdir(parents=True, exist_ok=True)
    count = 0
    for batch in db.batches(db.ROOT / "sql" / "05_analysis.sql"):
        name = re.search(r"-- name: (\S+)", batch).group(1)
        db.query(con, batch).to_csv(RESULTS / f"{name}.csv", index=False, lineterminator="\n", float_format="%.4f")
        count += 1
    print(f"Wrote {count} result files to validation/sql_results")
    currency_evidence.main(con)


if __name__ == "__main__":
    main()
