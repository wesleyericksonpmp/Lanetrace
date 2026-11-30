# Makes fixtures/excel-resaved.xlsx: the template opened and saved by Excel desktop, with a bold filled title cell,
# a 48-wide column, a formula in Notes and an extra Budget sheet with its own formula. Needs Excel for Windows.
$fx = Join-Path $PSScriptRoot 'fixtures'
$x = New-Object -ComObject Excel.Application; $x.Visible = $false; $x.DisplayAlerts = $false
try {
  $wb = $x.Workbooks.Open("$fx\template.xlsx")
  $ws = $wb.Worksheets.Item("TimelineExcel")
  $c = $ws.Range("D2"); $c.Font.Bold = $true; $c.Font.Color = 192; $c.Interior.Color = 13431551
  $ws.Columns.Item(4).ColumnWidth = 48
  $ws.Range("K2").Formula = '=LEN(D2)&" chars"'
  $b = $wb.Worksheets.Add([Type]::Missing, $wb.Worksheets.Item($wb.Worksheets.Count)); $b.Name = "Budget"
  $b.Range("A1").Value2 = "Owner notes"; $b.Range("A2").Value2 = 1234.5; $b.Range("B2").Formula = "=A2*2"
  $wb.SaveAs("$fx\excel-resaved.xlsx", 51); $wb.Close($false)
} finally { $x.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($x) }
