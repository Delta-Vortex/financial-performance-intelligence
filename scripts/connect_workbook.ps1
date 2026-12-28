# Uses Excel to replace the two data tables with Power Query connections to SQL Server, and to add PivotTables.
# Run after scripts/build_workbook.py, with the workbook closed.
param([string]$Server = "localhost", [string]$Database = "AdventureWorksDW2022")
$ErrorActionPreference = "Stop"
$path = Join-Path (Split-Path $PSScriptRoot -Parent) "excel\Financial_Management_Report.xlsx"

function M($view) {
@"
let
    // Change the server or database name here
    Source = Sql.Database("$Server", "$Database"),
    Data = Source{[Schema = "fin", Item = "$view"]}[Data]
in
    Data
"@
}

$excel = New-Object -ComObject Excel.Application
$excel.Visible = $true
$excel.DisplayAlerts = $false
try {
    $book = $excel.Workbooks.Open($path)
    $excel.Calculation = -4135   # manual while the tables are replaced

    foreach ($item in @(@("FinanceData", "vw_ExcelData", "Data"), @("SqlControl", "vw_ControlTotals", "SQL totals"))) {
        $name, $view, $sheetName = $item
        Write-Host "Connecting $name"
        $book.Queries.Add($name, (M $view)) | Out-Null
        $old = $book.Worksheets.Item($sheetName)
        $new = $book.Worksheets.Add([Type]::Missing, $old)
        $source = "OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=`$Workbook`$;Location=$name;Extended Properties=`"`""
        $list = $new.ListObjects.Add(0, $source, [Type]::Missing, 1, $new.Range("A1"))
        $list.QueryTable.CommandType = 2
        $list.QueryTable.CommandText = "SELECT * FROM [$name]"
        $list.QueryTable.BackgroundQuery = $false
        $list.QueryTable.Refresh($false) | Out-Null
        $list.Name = "${name}Live"
        # Point every formula to the connected table, then remove the first copy and take over its name
        foreach ($sheet in $book.Worksheets) {
            if ($sheet.Name -ne $sheetName -and $sheet.Name -ne $new.Name) {
                $sheet.Cells.Replace("$name[", "${name}Live[", 2, 1, $true) | Out-Null
            }
        }
        $old.Delete()
        $new.Name = $sheetName
        $new.Tab.Color = 11445658
        $list.Name = $name
        $list.TableStyle = "TableStyleLight1"
        $list.Range.Columns.ColumnWidth = 17
        Write-Host "  rows: $($list.ListRows.Count)"
    }

    Write-Host "Adding PivotTables"
    $sheet = $book.Worksheets.Add($book.Worksheets.Item("Scenarios"))
    $sheet.Name = "Pivots"
    $sheet.Range("A1").Value2 = "PivotTables (estimated USD, choose filters above each table)"
    $sheet.Range("A1").Font.Size = 16
    $sheet.Range("A1").Font.Bold = $true
    $sheet.Range("A2").Value2 = "Estimated USD at inferred rates, not verified. Profit effect: revenue is positive, costs are negative. Refresh with Data > Refresh All."
    $cache = $book.PivotCaches().Create(1, "FinanceData")

    function Add-Pivot($cell, $name, $rows, $column, $value, $caption, $format, $filters) {
        $pivot = $cache.CreatePivotTable($sheet.Range($cell), $name)
        foreach ($f in $filters.Keys) {
            $field = $pivot.PivotFields($f)
            $field.Orientation = 3
            if ($filters[$f]) { $field.CurrentPage = $filters[$f] }
        }
        foreach ($r in $rows) { $pivot.PivotFields($r).Orientation = 1 }
        $pivot.PivotFields($column).Orientation = 2
        $data = $pivot.AddDataField($pivot.PivotFields($value), $caption, -4157)
        $data.NumberFormat = $format
        $pivot.TableStyle2 = "PivotStyleLight16"
        $pivot
    }
    $one = Add-Pivot "A9" "ProfitPivot" @("Section", "AccountGroup") "FinancialYear" "ProfitUsd" "Effect on profit, USD est." "#,##0;(#,##0)" ([ordered]@{ PostingType = "Monthly posting"; Scenario = "Actual"; Organisation = $null })
    $one.PivotFields("Section").AutoSort(1, "Section")
    $order = 1
    foreach ($section in "Gross sales", "Returns and discounts", "Cost of sales", "Operating expenses", "Other income and expense", "Taxes") {
        $one.PivotFields("Section").PivotItems($section).Position = $order
        $order++
    }
    $two = Add-Pivot "J9" "DepartmentPivot" @("Department", "AccountGroup") "Scenario" "AmountUsd" "Expenses, USD est." "#,##0" ([ordered]@{ PostingType = "Monthly posting"; Section = "Operating expenses"; FinancialYear = "2011" })
    $two.RowGrand = $false   # actual plus budget has no meaning
    $two.PivotFields("Department").ShowDetail = $false
    $sheet.Activate()
    $excel.ActiveWindow.DisplayGridlines = $false

    $excel.Calculation = -4105
    $excel.CalculateFull()
    $book.Worksheets.Item("Start here").Activate()
    $book.Author = "Delta-Vortex"
    $result = $book.Worksheets.Item("Start here").Range("B15").Text
    $book.Save()
    Write-Host "Workbook checks: $result"
    Write-Host "SAVED excel\Financial_Management_Report.xlsx"
}
finally {
    if ($book) { $book.Close($false) }
    $excel.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
}
