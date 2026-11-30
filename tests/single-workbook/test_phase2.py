"""Lanetrace 4.18.1 checks: live sync with Excel (docs/single-workbook-spec.md, 6 and 16.3).
Run: python tests/single-workbook/test_phase2.py"""
import io, sys, tempfile, time
import openpyxl
from harness import *

def fx(name): return open(os.path.join(FIX, name), 'rb').read()

def open_live(page, name, data):
    put_opfs(page, name, data)
    return page.evaluate("""async n => {
      const root = await navigator.storage.getDirectory();
      window.__h = await root.getFileHandle(n);
      return await liveOpenHandle(window.__h);
    }""", name)

def hook_toasts(page):
    page.evaluate("""() => { window.__toasts = []; const t = toast; window.toast = toast = (m, k, ms, a) => { window.__toasts.push(m); return t(m, k, ms, a); }; }""")

def toasts(page): return page.evaluate("window.__toasts || []")

def wait_saved(page, timeout=8000):
    try: page.wait_for_function("LIVE && !LIVE.saving && LIVE.status === 'live' && !liveDirty()", timeout=timeout)
    except Exception:
        print('   wait_saved timed out:', page.evaluate("LIVE && [LIVE.status, LIVE.message, liveDirty(), JSON.stringify(SETTINGS.dataOverlay).slice(0, 300), JSON.stringify(SETTINGS.addedItems).slice(0, 300), SETTINGS.deletedKeys, SETTINGS.rowOrder]"))
        raise

def excel_edit(page, name, edits, swap=False):
    """Edits the workbook the way another program would: openpyxl on the bytes on disk, then an atomic write.
    swap=True writes a new file, deletes the old one and moves the new one into its place, as Excel does."""
    wb = openpyxl.load_workbook(io.BytesIO(get_opfs(page, name)))
    ws = wb['TimelineExcel']
    for ref, v in edits.items():
        if ref == 'delete_row': ws.delete_rows(v)
        else: ws[ref] = v
    b = io.BytesIO(); wb.save(b)
    if not swap:
        put_opfs(page, name, b.getvalue()); return
    put_opfs(page, '~$tmp.xlsx', b.getvalue())
    page.evaluate("""async n => {
      const root = await navigator.storage.getDirectory();
      await root.removeEntry(n);
      const tmp = await root.getFileHandle('~$tmp.xlsx');
      await tmp.move(root, n);
    }""", name)

def hold_file(page, on=True):
    """Excel desktop holds the file: writes fail with InvalidStateError until released (spec 14)."""
    page.evaluate("""on => { const h = LIVE.handle;
      if (!h.__real) h.__real = h.createWritable.bind(h);
      h.createWritable = on ? async () => { throw new DOMException('locked', 'InvalidStateError'); } : h.__real; }""", on)

def row(page, i, f): return page.evaluate(f"mergedRows()[{i}][{f!r}]")

def cell(page, name, ref): return openpyxl.load_workbook(io.BytesIO(get_opfs(page, name)))['TimelineExcel'][ref].value

srv = serve()
with sync_playwright() as pw:
    # ── 1. The watcher sees saves from outside, including Excel's swap, and ignores Lanetrace's own ─────
    with app(pw, srv) as (page, errors):
        hook_toasts(page)
        open_live(page, 'w.xlsx', fx('template.xlsx'))
        page.evaluate("() => applyCellEdit(DATA_ROWS[0]._rowKey, 'TaskOwner', 'First save')"); wait_saved(page)   # adds the Lanetrace sheet
        page.evaluate("window.__toasts = []")
        t0 = time.time()
        excel_edit(page, 'w.xlsx', {'G4': '2027-06-30'})
        page.wait_for_function("mergedRows()[2].EndDate === '2027-06-30'", timeout=5000)
        dt = time.time() - t0
        check('1.1 an outside save shows without a re-import, within 2 seconds', dt < 2.5, f'{dt:.2f}s')
        check('1.2 toast says Updated from Excel', any(t.startswith('Updated from Excel: 1 row') for t in toasts(page)), toasts(page))
        excel_edit(page, 'w.xlsx', {'D5': 'Swapped in by Excel'}, swap=True)
        page.wait_for_function("mergedRows()[3].Title === 'Swapped in by Excel'", timeout=5000)
        check('1.3 Excel-style swap (disappeared) is seen', True)
        excel_edit(page, 'w.xlsx', {'D6': 'Second swap'}, swap=True)
        page.wait_for_function("mergedRows()[4].Title === 'Second swap'", timeout=5000)
        check('1.4 the watch restarts after each swap: a second swap is seen too', True)
        page.evaluate("window.__toasts = []")
        page.evaluate("() => applyCellEdit(DATA_ROWS[1]._rowKey, 'Title', 'Own save')"); wait_saved(page)
        page.wait_for_timeout(1200)
        check('1.5 Lanetrace\'s own save is not reported as an outside change', not any('Updated from' in t for t in toasts(page)), toasts(page))
        check('1.6 no page errors', not errors, errors)

    # ── 2. Merge: different cells changed on each side both land, no prompt ───────────────────────────
    with app(pw, srv) as (page, errors):
        hook_toasts(page)
        open_live(page, 'm.xlsx', fx('template.xlsx'))
        page.evaluate("() => applyCellEdit(DATA_ROWS[0]._rowKey, 'TaskOwner', 'x')"); wait_saved(page)
        hold_file(page)   # Lanetrace's edit can't save yet
        page.evaluate("() => applyCellEdit(DATA_ROWS[4]._rowKey, 'Title', 'Lanetrace title')")
        page.wait_for_function("LIVE.status === 'waiting'", timeout=5000)
        excel_edit(page, 'm.xlsx', {'G4': '2027-07-31'})
        page.wait_for_function("mergedRows()[2].EndDate === '2027-07-31'", timeout=5000)
        check('2.1 both changes show, no dialog', row(page, 4, 'Title') == 'Lanetrace title' and page.locator('#conflict-back:not([hidden])').count() == 0)
        hold_file(page, False)
        page.evaluate("window.dispatchEvent(new Event('focus'))")
        wait_saved(page, 15000)
        check('2.2 after the file is free, the workbook has both', cell(page, 'm.xlsx', 'D6') == 'Lanetrace title' and str(cell(page, 'm.xlsx', 'G4'))[:10] == '2027-07-31',
              (cell(page, 'm.xlsx', 'D6'), cell(page, 'm.xlsx', 'G4')))
        check('2.3 no page errors', not errors, errors)

    # ── 3. Conflict: the same cell changed on both sides ───────────────────────────────────────────────
    with app(pw, srv) as (page, errors):
        hook_toasts(page)
        open_live(page, 'c.xlsx', fx('template.xlsx'))
        page.evaluate("() => applyCellEdit(DATA_ROWS[0]._rowKey, 'TaskOwner', 'x')"); wait_saved(page)
        hold_file(page)
        page.evaluate("() => { applyCellEdit(DATA_ROWS[2]._rowKey, 'EndDate', '2027-01-15'); applyCellEdit(DATA_ROWS[3]._rowKey, 'Title', 'Mine only'); }")
        page.wait_for_function("LIVE.status === 'waiting'", timeout=5000)
        excel_edit(page, 'c.xlsx', {'G4': '2027-02-20', 'D7': 'Excel only'})
        page.wait_for_selector('#conflict-back:not([hidden])', timeout=5000)
        dlg = page.locator('#conflict').inner_text()
        check('3.1 one dialog names the row and the field with both values', 'End date' in dlg and '2027-02-20' in dlg and '2027-01-15' in dlg and page.locator('#conflict .cf').count() == 1, dlg)
        on_disk = get_opfs(page, 'c.xlsx')
        hold_file(page, False)
        page.evaluate("window.dispatchEvent(new Event('focus')); liveSave({ gesture: false })")
        page.wait_for_timeout(1500)
        check('3.2 nothing saves while the dialog is open', get_opfs(page, 'c.xlsx') == on_disk and page.evaluate("LIVE.status") == 'conflict', page.evaluate("LIVE.status"))
        page.click('#conflict button[data-a="excel"]')
        wait_saved(page, 10000)
        check('3.3 Keep Excel\'s: Excel\'s date kept, the other edits on both sides kept',
              str(cell(page, 'c.xlsx', 'G4'))[:10] == '2027-02-20' and cell(page, 'c.xlsx', 'D5') == 'Mine only' and cell(page, 'c.xlsx', 'D7') == 'Excel only',
              (cell(page, 'c.xlsx', 'G4'), cell(page, 'c.xlsx', 'D5'), cell(page, 'c.xlsx', 'D7')))
        # again, keeping Lanetrace's value this time
        hold_file(page)
        page.evaluate("() => applyCellEdit(DATA_ROWS[2]._rowKey, 'EndDate', '2027-03-03')")
        page.wait_for_function("LIVE.status === 'waiting'", timeout=5000)
        excel_edit(page, 'c.xlsx', {'G4': '2027-04-04'})
        page.wait_for_selector('#conflict-back:not([hidden])', timeout=5000)
        hold_file(page, False)
        page.click('#conflict button[data-a="pick"]')   # Lanetrace's is checked by default
        page.evaluate("window.dispatchEvent(new Event('focus'))")
        wait_saved(page, 15000)
        check('3.4 Keep my choices (Lanetrace\'s): Lanetrace\'s date saved', str(cell(page, 'c.xlsx', 'G4'))[:10] == '2027-03-03', cell(page, 'c.xlsx', 'G4'))
        t = ' '.join(toasts(page))
        check('3.5 the toast counts the settled conflict', 'settled by you' in t, t)
        check('3.6 no page errors', not errors, errors)

    # ── 4. Rename in Excel; rows deleted and added on either side ─────────────────────────────────────
    with app(pw, srv) as (page, errors):
        hook_toasts(page)
        open_live(page, 'r.xlsx', fx('template.xlsx'))
        page.evaluate("() => applyCellEdit(DATA_ROWS[0]._rowKey, 'TaskOwner', 'x')"); wait_saved(page)
        hidden_before = page.evaluate("mergedRows().map(r => isRowShown(r))")
        hold_file(page)
        page.evaluate("() => applyCellEdit(DATA_ROWS[3]._rowKey, 'TaskOwner', 'Lanetrace owner')")
        page.wait_for_function("LIVE.status === 'waiting'", timeout=5000)
        excel_edit(page, 'r.xlsx', {'D5': 'Renamed in Excel', 'D11': 'New in Excel', 'A11': 20, 'B11': 'Product', 'G11': '2027-08-01'})
        page.wait_for_function("mergedRows().some(r => r.Title === 'New in Excel')", timeout=5000)
        got = page.evaluate("({ k: mergedRows()[3]._rowKey, t: mergedRows()[3].Title, o: mergedRows()[3].TaskOwner, shown: mergedRows().map(r => isRowShown(r)), n: mergedRows().length })")
        check('4.1 a rename in Excel keeps the row\'s Row ID, place and Lanetrace edit', got['k'] == 'id_4' and got['t'] == 'Renamed in Excel' and got['o'] == 'Lanetrace owner', got)
        check('4.2 Shown state kept for every row, and Excel\'s new row added', got['shown'][:8] == hidden_before and got['n'] == 9, got)
        # Excel deletes a row Lanetrace changed: a conflict
        excel_edit(page, 'r.xlsx', {'delete_row': 5})
        page.wait_for_selector('#conflict-back:not([hidden])', timeout=5000)
        dlg = page.locator('#conflict').inner_text()
        check('4.3 Excel deleting a row Lanetrace changed asks', 'Deleted in Excel' in dlg, dlg)
        page.click('#conflict button[data-a="excel"]')
        page.wait_for_timeout(400)
        check('4.4 Keep Excel\'s: the row stays deleted', not page.evaluate("mergedRows().some(r => r.Title === 'Renamed in Excel')"))
        # Excel deletes a row Lanetrace left alone: no question
        excel_edit(page, 'r.xlsx', {'delete_row': 3})
        page.wait_for_timeout(1500)
        check('4.5 a row deleted in Excel that Lanetrace left alone just goes', page.locator('#conflict-back:not([hidden])').count() == 0 and page.evaluate("mergedRows().length") == 7,
              page.evaluate("mergedRows().length"))
        # Lanetrace deleted a row that Excel changed: a conflict
        page.evaluate("() => { const k = DATA_ROWS[1]._rowKey; SETTINGS.deletedKeys = [...SETTINGS.deletedKeys, k]; pushHistory(); saveSettings(); applySettings(); render(); }")
        excel_edit(page, 'r.xlsx', {'D3': 'Changed in Excel'})
        page.wait_for_selector('#conflict-back:not([hidden])', timeout=5000)
        check('4.6 Lanetrace deleting a row Excel changed asks', 'Deleted in Lanetrace' in page.locator('#conflict').inner_text())
        page.click('#conflict button[data-a="excel"]')
        page.wait_for_timeout(400)
        check('4.7 Keep Excel\'s brings the row back', page.evaluate("mergedRows().some(r => r.Title === 'Changed in Excel')"))
        hold_file(page, False)
        page.evaluate("window.dispatchEvent(new Event('focus'))")
        wait_saved(page, 15000)
        wb = openpyxl.load_workbook(io.BytesIO(get_opfs(page, 'r.xlsx')))['TimelineExcel']
        titles = [wb.cell(r, 4).value for r in range(2, wb.max_row + 1) if wb.cell(r, 4).value]
        check('4.8 the saved workbook matches what Lanetrace shows', titles == page.evaluate("mergedRows().map(r => r.Title)"), titles)
        check('4.9 no page errors', not errors, errors)

    # ── 5. Without FileSystemObserver: the 5-second check ─────────────────────────────────────────────
    b = pw.chromium.launch(); ctx = b.new_context()
    ctx.add_init_script("delete window.FileSystemObserver")
    page = ctx.new_page(); errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{srv.server_port}/lanetrace.html'); page.wait_for_function('typeof liveOpenHandle === "function"')
    open_live(page, 'p.xlsx', fx('template.xlsx'))
    excel_edit(page, 'p.xlsx', {'D3': 'Seen by polling'})
    t0 = time.time()
    page.wait_for_function("mergedRows()[1].Title === 'Seen by polling'", timeout=9000)
    check('5.1 without the watcher, the 5-second check picks up the save', time.time() - t0 < 7, f'{time.time() - t0:.1f}s')
    check('5.2 no page errors', not errors, errors)
    ctx.close(); b.close()

    # ── 6. Edits left from the last visit, while Excel changed the same cell ────────────────────────────
    prof = tempfile.mkdtemp(prefix='lt-prof2-')
    with app(pw, srv, profile=prof) as (page, errors):
        open_live(page, 'b.xlsx', fx('template.xlsx'))
        page.evaluate("() => applyCellEdit(DATA_ROWS[0]._rowKey, 'TaskOwner', 'x')"); wait_saved(page)   # fingerprints written
        hold_file(page)
        page.evaluate("() => { applyCellEdit(DATA_ROWS[1]._rowKey, 'TaskOwner', 'Left unsaved'); applyCellEdit(DATA_ROWS[2]._rowKey, 'Notes', 'No clash'); }")
        page.wait_for_function("LIVE.status === 'waiting'", timeout=5000)
        page.evaluate("liveStopWatch()")
        excel_edit(page, 'b.xlsx', {'I3': 'Excel owner'})   # changed while Lanetrace was closed
        check('6.0 no page errors before closing', not errors, errors)
    with app(pw, srv, profile=prof) as (page, errors):
        page.wait_for_selector('#conflict-back:not([hidden])', timeout=8000)
        dlg = page.locator('#conflict').inner_text()
        check('6.1 reopening finds the clash from the saved row fingerprints', 'Excel owner' in dlg and 'Left unsaved' in dlg and page.locator('#conflict .cf').count() == 1, dlg)
        page.click('#conflict button[data-a="mine"]')
        wait_saved(page, 10000)
        check('6.2 Keep all mine saves the edits from the last visit', cell(page, 'b.xlsx', 'I3') == 'Left unsaved' and cell(page, 'b.xlsx', 'K4') == 'No clash',
              (cell(page, 'b.xlsx', 'I3'), cell(page, 'b.xlsx', 'K4')))
        check('6.3 no page errors', not errors, errors)

sys.exit(summary())
