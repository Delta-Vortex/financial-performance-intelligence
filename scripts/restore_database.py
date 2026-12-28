"""Download Microsoft's AdventureWorksDW2022 backup, check it and restore it to the local SQL Server."""
import hashlib
import os
import urllib.request
from pathlib import Path

import db

URL = "https://github.com/Microsoft/sql-server-samples/releases/download/adventureworks/AdventureWorksDW2022.bak"
SHA256 = "ac4a39502645c31f114331be28ce671ac5f70b0645f2aa59d8dccfbaae081c05"
# The SQL Server service account can read the Public folder, but not a personal Documents folder
BACKUP = Path(os.environ.get("BI003_BACKUP", Path(os.environ.get("PUBLIC", ".")) / "bi003" / "AdventureWorksDW2022.bak"))


def quoted(text) -> str:
    return "N'" + str(text).replace("'", "''") + "'"


def main() -> None:
    if not BACKUP.exists():
        BACKUP.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {URL}")
        urllib.request.urlretrieve(URL, BACKUP)
    if hashlib.sha256(BACKUP.read_bytes()).hexdigest() != SHA256:
        raise SystemExit(f"Checksum mismatch, delete the file and try again: {BACKUP}")
    print("Backup checksum OK")

    con = db.connect("master")
    if not db.query(con, f"SELECT name FROM sys.databases WHERE name = {quoted(db.DATABASE)}").empty:
        print(f"{db.DATABASE} already exists, nothing restored")
        return
    folders = db.query(con, """SELECT CAST(SERVERPROPERTY('InstanceDefaultDataPath') AS nvarchar(400)) AS DataPath,
                                      CAST(SERVERPROPERTY('InstanceDefaultLogPath') AS nvarchar(400)) AS LogPath""").iloc[0]
    files = db.query(con, f"RESTORE FILELISTONLY FROM DISK = {quoted(BACKUP)}")
    moves = [f"MOVE {quoted(f.LogicalName)} TO " + quoted(
                 f"{folders.LogPath}{db.DATABASE}_log.ldf" if f.Type == "L" else f"{folders.DataPath}{db.DATABASE}_{i}.mdf")
             for i, f in enumerate(files.itertuples())]
    db.execute(con, f"RESTORE DATABASE [{db.DATABASE}] FROM DISK = {quoted(BACKUP)} WITH {', '.join(moves)}")
    state = db.query(con, f"SELECT state_desc FROM sys.databases WHERE name = {quoted(db.DATABASE)}").iloc[0, 0]
    print(f"Restored {db.DATABASE}: {state}")


if __name__ == "__main__":
    main()
