"""Builds the openpyxl fixtures from fixtures/template.xlsx (the app's own template). excel-resaved.xlsx is made
with Excel itself (make_excel_fixture.ps1)."""
import openpyxl, os
from harness import FIX
src = os.path.join(FIX, 'template.xlsx')
wb = openpyxl.load_workbook(src); ws = wb['TimelineExcel']
ws['A3'] = None          # blank Row ID on the second row
ws['A5'] = 1             # the fourth row repeats Row ID 1
ws['J6'] = '1'           # Depends on a repeated ID
wb.save(os.path.join(FIX, 'rowids.xlsx'))
wb = openpyxl.load_workbook(src); ws = wb['TimelineExcel']
ws.delete_cols(1)        # no Row ID column at all
wb.save(os.path.join(FIX, 'no-rowid.xlsx'))
print('ok')
