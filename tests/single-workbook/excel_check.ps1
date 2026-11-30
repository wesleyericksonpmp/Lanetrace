# Opens a workbook in Excel desktop (read-only), prints facts as JSON, and optionally re-saves an edited copy.
param([string]$Path, [string]$ResaveTo = '')
$x = New-Object -ComObject Excel.Application; $x.Visible = $false; $x.DisplayAlerts = $false
try {
  $wb = $x.Workbooks.Open($Path, 0, $true)
  $ws = $wb.Worksheets.Item("TimelineExcel")
  $names = @(); foreach ($s in $wb.Worksheets) { $names += $s.Name }
  $lt = $null; if ($names -contains 'Lanetrace') { $lt = $wb.Worksheets.Item('Lanetrace') }
  $o = [ordered]@{ name = $wb.Name; sheets = $names; D2 = $ws.Range('D2').Text; D3 = $ws.Range('D3').Text; K2 = $ws.Range('K2').Formula
    D2bold = $ws.Range('D2').Font.Bold; colD = $ws.Columns.Item(4).ColumnWidth
    ltVisible = $(if ($lt) { $lt.Visible } else { $null }); ltA1 = $(if ($lt) { $lt.Range('A1').Text } else { $null })
    budgetB2 = $(if ($names -contains 'Budget') { $wb.Worksheets.Item('Budget').Range('B2').Formula } else { $null }) }
  if ($ResaveTo) {
    if ($names -contains 'Budget') { $wb.Worksheets.Item('Budget').Range('A5').Value2 = 'EXCEL-EDIT' }
    $ws.Range('D4').Value2 = 'Renamed in Excel'
    $wb.SaveAs($ResaveTo, 51)
  }
  $wb.Close($false)
  $o | ConvertTo-Json -Compress
} finally { $x.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($x) }
