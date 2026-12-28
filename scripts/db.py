"""Connection to the local SQL Server. Uses Windows sign-in, so no password is stored."""
import os
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SERVER = os.environ.get("BI003_SERVER", "localhost")
DATABASE = "AdventureWorksDW2022"


def connect(database: str = DATABASE):
    import mssql_python
    return mssql_python.connect(
        f"Server={SERVER};Database={database};Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes",
        autocommit=True)


def query(con, sql: str) -> pd.DataFrame:
    cur = con.cursor()
    cur.execute(sql)
    columns = [c[0] for c in cur.description]
    return pd.DataFrame([tuple(r) for r in cur.fetchall()], columns=columns)


def execute(con, sql: str) -> None:
    cur = con.cursor()
    cur.execute(sql)
    while cur.nextset():
        pass


def batches(path: Path) -> list[str]:
    """Split a script on GO lines, as sqlcmd and SSMS do."""
    parts = re.split(r"(?im)^\s*GO\s*$", path.read_text(encoding="utf-8"))
    return [p.strip() for p in parts if p.strip()]
