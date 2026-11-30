# Single-workbook tests (Lanetrace 4.18)

Automated checks for `docs/single-workbook-spec.md`. Python with Playwright (headless Chromium) and openpyxl.

```
python tests/single-workbook/test_phase1.py            # 4.18.0: one workbook
python tests/single-workbook/test_phase2.py            # 4.18.1: live sync and merge
```

Add `--no-excel` to skip the Excel desktop checks (they need Excel for Windows and drive it through COM).

- `fixtures/template.xlsx`: a copy of `examples/Lanetrace-Template.xlsx`
- `fixtures/excel-resaved.xlsx`: the template saved by Excel desktop with formatting, a formula and a `Budget` sheet (`make_excel_fixture.ps1`)
- `fixtures/rowids.xlsx`, `fixtures/no-rowid.xlsx`: blank and repeated Row IDs, and no Row ID column (`make_fixtures.py`)

Output workbooks go to `out/` (git ignored). Only sample data lives here.
