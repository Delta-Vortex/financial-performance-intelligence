# Refresh guide

## 1. Database

1. Install SQL Server 2022 Developer or Express as the default instance, with your Windows account as administrator.
2. Run `scripts\restore_database.py`. It downloads the backup from Microsoft if needed, checks its SHA-256 checksum and restores it. An existing database is left as it is.
3. Run `scripts\run_pipeline.py` to create the reporting tables and views.
4. Run `python -m pytest`.

Set the environment variable `BI003_SERVER` to use another server name, and `BI003_BACKUP` to use a backup you already have.

To restore by hand, run this in a query window and change the paths if needed:

```sql
RESTORE FILELISTONLY FROM DISK = N'C:\Users\Public\bi003\AdventureWorksDW2022.bak';
RESTORE DATABASE AdventureWorksDW2022 FROM DISK = N'C:\Users\Public\bi003\AdventureWorksDW2022.bak'
WITH MOVE N'AdventureWorksDW2022' TO N'<data folder>\AdventureWorksDW2022.mdf',
     MOVE N'AdventureWorksDW2022_log' TO N'<log folder>\AdventureWorksDW2022_log.ldf';
```

The first command lists the logical file names to use after `MOVE`.

## 2. Power BI

1. Open `powerbi\FinancialPerformance.pbip`. The report opens without data.
2. Choose **Refresh now**. Sign in with **Windows** and your current credentials.
3. If Power BI says that changes have not been applied, choose **Apply changes**.
4. To use another server, choose **Transform data > Edit parameters** and change `SqlServer`.

## 3. Excel

See the [workbook guide](excel_workbook.md).

## 4. Reconciliation

1. In Power BI, open **DAX query view**, run **Reconciliation export** and choose **Copy > Entire table**.
2. Save the clipboard as text: `Get-Clipboard -Raw | Set-Content -Encoding utf8 -NoNewline validation\powerbi_export.tsv`
3. Run `scripts\reconcile.py`. It ends with **ALL FIGURES MATCH**.

## Common problems

| Problem | Solution |
|---|---|
| A message about an encrypted connection | Choose **OK**. A local server has no trusted certificate |
| The restore cannot read the backup | Keep it in the Public folder. The SQL Server service cannot read personal folders |
| "An Application Control policy has blocked this file" | Install the package versions in `requirements.txt`. Very new versions can be blocked by Windows |
