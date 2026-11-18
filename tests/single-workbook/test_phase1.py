"""Lanetrace 4.18.0 checks: one workbook (docs/single-workbook-spec.md, 16.2).
Run: python tests/single-workbook/test_phase1.py   (Excel checks run when Excel for Windows is installed; --no-excel skips)"""
import io, json, subprocess, sys, tempfile, zipfile
import openpyxl
from harness import *

USE_EXCEL = '--no-excel' not in sys.argv and os.name == 'nt'

def fx(name): return open(os.path.join(FIX, name), 'rb').read()

def open_live(page, name, data):
    put_opfs(page, name, data)
    return page.evaluate("""async n => {
      const root = await navigator.storage.getDirectory();
      window.__h = await root.getFileHandle(n);
      const ok = await liveOpenHandle(window.__h);
      return { ok, status: LIVE && LIVE.status, rows: DATA_ROWS.length };
    }""", name)

def wait_saved(page, timeout=8000):
    try: page.wait_for_function("LIVE && !LIVE.saving && LIVE.status === 'live' && !liveDirty()", timeout=timeout)
    except Exception:
        print('   wait_saved timed out:', page.evaluate("LIVE && [LIVE.status, LIVE.message, liveDirty(), JSON.stringify(SETTINGS.dataOverlay).slice(0, 300), JSON.stringify(SETTINGS.addedItems).slice(0, 300), SETTINGS.deletedKeys, SETTINGS.rowOrder]"))
        raise

def last_toasts(page):
    return page.evaluate("window.__toasts || []")

def hook_toasts(page):
    page.evaluate("""() => { window.__toasts = []; const t = toast; window.toast = toast = (m, k, ms, a) => { window.__toasts.push(m); return t(m, k, ms, a); }; }""")

def wb_of(data, formulas=True):
    return openpyxl.load_workbook(io.BytesIO(data), data_only=not formulas)

def lt_settings(data):
    wb = wb_of(data)
    ws = wb['Lanetrace']
    js = ''
    r = 5
    while ws.cell(r, 1).value not in (None, ''):
        js += str(ws.cell(r, 1).value); r += 1
    return ws.sheet_state, ws['A1'].value, json.loads(js)

def excel(path, resave=''):
    if not USE_EXCEL: return None
    cmd = ['pwsh', '-NoProfile', '-File', os.path.join(HERE, 'excel_check.ps1'), '-Path', path]
    if resave: cmd += ['-ResaveTo', resave]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    try: return json.loads(out.stdout.strip().splitlines()[-1])
    except Exception: return {'error': out.stdout + out.stderr}

srv = serve()
with sync_playwright() as pw:
    # ── 1. Round trip the template ──────────────────────────────────────────────────────────────────
    prof = tempfile.mkdtemp(prefix='lt-prof-')
    with app(pw, srv, profile=prof) as (page, errors):
        hook_toasts(page)
        r = open_live(page, 'plan.xlsx', fx('template.xlsx'))
        check('1.1 template opens live', r['ok'] and r['status'] == 'live' and r['rows'] == 8, r)
        page.evaluate("""() => {
          const k = DATA_ROWS.map(r => r._rowKey);
          window.check1 = k.every(x => x.startsWith('id_'));
          SETTINGS.timelineTitle = 'Round Trip Plan'; SETTINGS.timelineSubtitle = 'As of today';
          SETTINGS.blackouts = '2026-11-23 to 2026-11-27 Thanksgiving'; SETTINGS.swimlaneColors = { Product: '#743A83' };
          SETTINGS.themePack = Object.keys(THEME_PACKS)[1]; SETTINGS.density = 'comfortable'; SETTINGS.todayMode = 'custom'; SETTINGS.todayCustom = '2026-11-18';
          SETTINGS.dataColWidths = { Title: 333 };
          pushHistory(); saveSettings();
          applyCellEdit(k[1], 'Title', 'Round trip title');
          applyCellEdit(k[2], 'EndDate', '2027-04-15');
          applyCellEdit(k[3], 'PercentComplete', 65);
        }""")
        check('1.2 rows keyed by Row ID', page.evaluate("window.check1"))
        wait_saved(page)
        saved = get_opfs(page, 'plan.xlsx')
        open(os.path.join(OUT, '1-roundtrip.xlsx'), 'wb').write(saved)
        ws = wb_of(saved)['TimelineExcel']
        check('1.3 edits are in the workbook cells', ws['D3'].value == 'Round trip title' and str(ws['G4'].value)[:10] == '2027-04-15' and ws['H5'].value == 65,
              (ws['D3'].value, ws['G4'].value, ws['H5'].value))
        state, marker, st = lt_settings(saved)
        check('1.4 Lanetrace sheet is very hidden with the marker', state == 'veryHidden' and marker == 'lanetrace-workbook', (state, marker))
        check('1.5 plan settings saved, personal ones not', st.get('timelineTitle') == 'Round Trip Plan' and st.get('blackouts', '').startswith('2026-11-23')
              and st.get('swimlaneColors') == {'Product': '#743A83'} and 'dataColWidths' not in st and 'dataOverlay' not in st and 'theme' not in st, list(st)[:8])
        p = parts(saved)
        check('1.6 custom XML backup holds the settings', any(n.startswith('customXml/item') and b'urn:lanetrace:settings:1' in p[n] and b'Round Trip Plan' in p[n] for n in p))
        check('1.7 core properties title', b'Round Trip Plan' in p.get('docProps/core.xml', b''))
        check('1.8 overlay folded after save', page.evaluate("!liveHasEdits()"))
        # undo still works after an automatic save, and the undo saves too
        page.evaluate("undo()")
        wait_saved(page)
        ws = wb_of(get_opfs(page, 'plan.xlsx'))['TimelineExcel']
        check('1.9 undo after autosave reverts and saves', ws['H5'].value != 65, ws['H5'].value)
        page.evaluate("redo()"); wait_saved(page)
        # reload: the same browser reopens the workbook from IndexedDB
        page.reload(); page.wait_for_function('typeof LIVE !== "undefined" && LIVE && LIVE.status === "live"', timeout=8000)
        check('1.10 reload reopens the workbook', page.evaluate("LIVE.name === 'plan.xlsx' && SETTINGS.timelineTitle === 'Round Trip Plan'"))
        check('1.11 header shows the file and Live', 'plan.xlsx' in page.locator('#live-status').inner_text() and 'Live' in page.locator('#live-status').inner_text(),
              page.locator('#live-status').inner_text())
        roundtrip = get_opfs(page, 'plan.xlsx')
        check('1.12 no page errors', not errors, errors)
    with app(pw, srv) as (page, errors):   # a fresh profile: nothing in browser storage
        r = open_live(page, 'copy.xlsx', roundtrip)
        got = page.evaluate("""() => ({ title: SETTINGS.timelineTitle, sub: SETTINGS.timelineSubtitle, bl: SETTINGS.blackouts, col: SETTINGS.swimlaneColors,
          pack: SETTINGS.themePack, dens: SETTINGS.density, today: SETTINGS.todayCustom, widths: SETTINGS.dataColWidths,
          h1: document.getElementById('tl-title').textContent, t2: mergedRows()[1].Title, e3: mergedRows()[2].EndDate, p4: mergedRows()[3].PercentComplete,
          pack1: Object.keys(THEME_PACKS)[1] })""")
        check('2.1 fresh profile shows the saved look', got['title'] == 'Round Trip Plan' and got['h1'] == 'Round Trip Plan' and got['sub'] == 'As of today'
              and got['bl'].startswith('2026-11-23') and got['col'] == {'Product': '#743A83'} and got['pack'] == got['pack1']
              and got['dens'] == 'comfortable' and got['today'] == '2026-11-18', got)
        check('2.2 fresh profile shows the saved rows', got['t2'] == 'Round trip title' and got['e3'] == '2027-04-15' and got['p4'] == 65, got)
        check('2.3 personal settings did not travel', got['widths'] == {}, got['widths'])
        check('2.4 no page errors', not errors, errors)

    # ── 3. Excel-re-saved copy: formatting, an extra sheet and formulas stay ─────────────────────────
    with app(pw, srv) as (page, errors):
        hook_toasts(page)
        orig = fx('excel-resaved.xlsx')
        r = open_live(page, 'resaved.xlsx', orig)
        check('3.1 Excel-saved workbook opens live', r['ok'] and r['rows'] == 8, r)
        page.evaluate("""() => {
          const k = DATA_ROWS.map(r => r._rowKey);
          applyCellEdit(k[1], 'Title', 'Edited after Excel');
          SETTINGS.timelineTitle = 'Excel Copy'; saveSettings();
          SETTINGS.addedItems = [...SETTINGS.addedItems, { _rowKey: 'new_t', Swimlane: 'Product', Title: 'Added in Lanetrace', EndDate: '2027-05-01' }];
          pushHistory(); saveSettings(); applySettings(); render();
        }""")
        wait_saved(page)
        saved = get_opfs(page, 'resaved.xlsx')
        p0, p1 = parts(orig), parts(saved)
        allowed = {'xl/worksheets/sheet1.xml', 'xl/workbook.xml', 'xl/_rels/workbook.xml.rels', '[Content_Types].xml', 'docProps/core.xml'}
        changed = sorted(n for n in p0 if p1.get(n) != p0[n])
        added = sorted(n for n in p1 if n not in p0)
        check('3.2 only the plan sheet, workbook, rels, content types and title changed', set(changed) <= allowed, changed)
        check('3.3 added parts are the Lanetrace sheet and the XML backup', len(added) == 2 and any('worksheets/' in a for a in added) and any(a.startswith('customXml/') for a in added), added)
        check('3.4 sharedStrings, styles, calcChain, Budget sheet byte for byte', all(p1[n] == p0[n] for n in ['xl/sharedStrings.xml', 'xl/styles.xml', 'xl/calcChain.xml', 'xl/worksheets/sheet3.xml']))
        wb = wb_of(saved); ws = wb['TimelineExcel']
        check('3.5 the formula in Notes is still a formula', str(ws['K2'].value).startswith('=LEN('), ws['K2'].value)
        check('3.6 bold and fill kept on the title cell, column width kept', ws['D2'].font.bold and ws['D2'].fill.fgColor.rgb not in (None, '00000000') and abs(ws.column_dimensions['D'].width - 48) < 1,
              (ws['D2'].font.bold, ws['D2'].fill.fgColor.rgb, ws.column_dimensions['D'].width))
        check('3.7 edit and new row written; new row got a Row ID', ws['D3'].value == 'Edited after Excel' and ws['D10'].value == 'Added in Lanetrace' and ws['A10'].value == 9,
              (ws['D3'].value, ws['D10'].value, ws['A10'].value))
        check('3.8 the Budget formula is intact', wb['Budget']['B2'].value == '=A2*2', wb['Budget']['B2'].value)
        path = os.path.join(OUT, '3-excel-resaved-patched.xlsx'); open(path, 'wb').write(saved)
        # formula cells are Excel's: an edit is refused before it is saved
        page.evaluate("window.__toasts = []")
        blocked = page.evaluate("""() => { const k = DATA_ROWS[0]._rowKey; applyCellEdit(k, 'Notes', 'typed over a formula');
          return { notes: mergedRows()[0].Notes, edits: liveHasEdits() }; }""")
        check('3.9 an edit to a formula cell is refused', blocked['notes'] != 'typed over a formula' and not blocked['edits'] and any('formula in Excel' in t for t in last_toasts(page)), (blocked, last_toasts(page)))
        # deleting a row would renumber rows that hold formulas: refused, file unchanged
        before = get_opfs(page, 'resaved.xlsx')
        page.evaluate("""() => { SETTINGS.deletedKeys = [DATA_ROWS[4]._rowKey]; pushHistory(); saveSettings(); applySettings(); render(); }""")
        page.wait_for_function("LIVE.status === 'error'", timeout=8000)
        check('3.10 a delete that would break formulas is refused and the file is unchanged',
              get_opfs(page, 'resaved.xlsx') == before and 'formulas' in page.evaluate("LIVE.message"), page.evaluate("LIVE.message"))
        page.evaluate("undo()")
        check('3.11 no page errors', not errors, errors)
    if USE_EXCEL:
        ex = excel(path, resave=os.path.join(OUT, '3-excel-saved-again.xlsx'))
        check('3.12 Excel desktop opens the patched workbook', ex and ex.get('name') == '3-excel-resaved-patched.xlsx' and ex.get('D3') == 'Edited after Excel', ex)
        check('3.13 Excel sees the Lanetrace sheet as very hidden', ex and ex.get('ltVisible') == 2 and ex.get('ltA1') == 'lanetrace-workbook', ex)
        check('3.14 Excel keeps formatting and formulas', ex and ex.get('D2bold') and abs(ex.get('colD', 0) - 48) < 1 and str(ex.get('K2', '')).startswith('=LEN(') and ex.get('budgetB2') == '=A2*2', ex)
        with app(pw, srv) as (page, errors):   # Excel saved it again (shared strings, renamed parts): Lanetrace still reads its settings
            again = open(os.path.join(OUT, '3-excel-saved-again.xlsx'), 'rb').read()
            r = open_live(page, 'again.xlsx', again)
            got = page.evaluate("({ t: SETTINGS.timelineTitle, row: mergedRows()[2].Title, src: CURRENT_WB && readWorkbookExtras !== undefined })")
            check('3.15 after Excel saves it, Lanetrace reads the settings and Excel\'s edit', got['t'] == 'Excel Copy' and got['row'] == 'Renamed in Excel', got)
            page.evaluate("() => { applyCellEdit(DATA_ROWS[5]._rowKey, 'Title', 'Saved over Excel'); }")
            wait_saved(page)
            ws = wb_of(get_opfs(page, 'again.xlsx'))
            check('3.16 Lanetrace saves over Excel\'s version; Excel\'s Budget edit survives', ws['TimelineExcel']['D7'].value == 'Saved over Excel' and ws['Budget']['A5'].value == 'EXCEL-EDIT')
            check('3.17 no page errors', not errors, errors)

    # ── 4. Migration from a linked folder ────────────────────────────────────────────────────────────
    with app(pw, srv) as (page, errors):
        hook_toasts(page)
        put_opfs(page, 'mig-data.xlsx', fx('template.xlsx'))
        res = page.evaluate("""async () => {
          const root = await navigator.storage.getDirectory();
          const dir = await root.getDirectoryHandle('linked', { create: true });
          // data workbook and a 4.17 state file whose edit is keyed by the old Title and Swimlane hash
          const data = await (await root.getFileHandle('mig-data.xlsx')).getFile();
          const dh = await dir.getFileHandle('program-timeline.data.xlsx', { create: true });
          let w = await dh.createWritable(); await w.write(await data.arrayBuffer()); await w.close();
          const rows = (await loadXlsx(data)).rows;
          const legacy = rowKeyFor(rows[2]);
          const state = { version: 1, savedAt: new Date().toISOString(), settings: { ...SETTINGS_DEFAULTS, timelineTitle: 'Migrated Plan',
            blackouts: '2026-12-21 to 2027-01-01 Freeze', dataOverlay: { [legacy]: { Title: 'Edited in 4.17' } }, deletedKeys: [rowKeyFor(rows[6])] } };
          const sh = await dir.getFileHandle('program-timeline.state.json', { create: true });
          w = await sh.createWritable(); await w.write(JSON.stringify(state)); await w.close();
          SYNC_DIR = dir; SYNC_STATUS = { linked: true, dirName: 'linked', lastSaved: '', needsPermission: false, readOnly: false, restoredData: false, restoredState: false };
          const r = await fsRestoreFromDisk();
          SYNC_STATUS.restoredData = r.hadData; SYNC_STATUS.restoredState = r.hadState;
          applySettings(); syncSettingsUi(); render(); renderLiveUi();
          return { r, t2: mergedRows()[2].Title, n: mergedRows().length, banner: document.getElementById('live-banner').style.display,
                   msg: document.getElementById('live-banner-msg').textContent };
        }""")
        check('4.1 old folder still loads, with its 4.17 edits matched', res['r']['hadData'] and res['r']['hadState'] and res['t2'] == 'Edited in 4.17' and res['n'] == 7, res)
        check('4.2 the folder plan offers Save as one workbook', res['banner'] == 'flex' and 'one workbook' in res['msg'], res['msg'])
        page.evaluate("""async () => {
          const root = await navigator.storage.getDirectory();
          window.showSaveFilePicker = async () => root.getFileHandle('Migrated Plan.xlsx', { create: true });
          await saveAsOneWorkbook();
        }""")
        m = get_opfs(page, 'Migrated Plan.xlsx')
        open(os.path.join(OUT, '4-migrated.xlsx'), 'wb').write(m)
        ws = wb_of(m)['TimelineExcel']
        titles = [ws.cell(r, 4).value for r in range(2, ws.max_row + 1) if ws.cell(r, 4).value]
        state, marker, st = lt_settings(m)
        check('4.3 one workbook with the edit in its row and the deleted row gone', 'Edited in 4.17' in titles and len(titles) == 7, titles)
        check('4.4 settings moved into the Lanetrace sheet', st.get('timelineTitle') == 'Migrated Plan' and st.get('blackouts', '').startswith('2026-12-21'), st.get('timelineTitle'))
        got = page.evaluate("""async () => {
          const root = await navigator.storage.getDirectory(); const dir = await root.getDirectoryHandle('linked');
          const names = []; for await (const n of dir.keys()) names.push(n);
          return { live: LIVE && LIVE.name, status: LIVE && LIVE.status, paused: SYNC_PAUSED, edits: liveHasEdits(), names: names.sort(), banner: document.getElementById('live-banner').style.display };
        }""")
        check('4.5 the new workbook is live and the folder is paused', got['live'] == 'Migrated Plan.xlsx' and got['paused'] and not got['edits'] and got['banner'] == 'none', got)
        check('4.6 the folder files stay where they are', got['names'] == ['program-timeline.data.xlsx', 'program-timeline.state.json'], got['names'])
        # Lanetrace no longer writes to the folder: an edit lands in the workbook only
        st0 = page.evaluate("""async () => { const d = await (await navigator.storage.getDirectory()).getDirectoryHandle('linked');
          return (await (await d.getFileHandle('program-timeline.state.json')).getFile()).lastModified; }""")
        page.evaluate("() => applyCellEdit(DATA_ROWS[0]._rowKey, 'Title', 'After migration')")
        wait_saved(page)
        st1 = page.evaluate("""async () => { const d = await (await navigator.storage.getDirectory()).getDirectoryHandle('linked');
          return (await (await d.getFileHandle('program-timeline.state.json')).getFile()).lastModified; }""")
        check('4.7 edits after the move save to the workbook, not the folder', st0 == st1 and wb_of(get_opfs(page, 'Migrated Plan.xlsx'))['TimelineExcel']['D2'].value == 'After migration')
        check('4.8 no page errors', not errors, errors)

    # ── 5. Row IDs: blanks filled, repeats renumbered, a missing column added on request ──────────────
    with app(pw, srv) as (page, errors):
        hook_toasts(page)
        r = open_live(page, 'ids.xlsx', fx('rowids.xlsx'))
        keys = page.evaluate("DATA_ROWS.map(r => r._rowKey)")
        check('5.1 a repeated Row ID gets its own key', len(set(keys)) == len(keys) and 'id_1~2' in keys, keys)
        dep = page.evaluate("dependencyChecks(mergedRows()).issues.map(i => i.msg).join(' | ')")
        check('5.2 Depends On pointing at a repeated ID is flagged', 'more than one row uses' in dep, dep)
        page.evaluate("() => applyCellEdit(DATA_ROWS[0]._rowKey, 'TaskOwner', 'Someone')")
        wait_saved(page)
        ws = wb_of(get_opfs(page, 'ids.xlsx'))['TimelineExcel']
        ids = [ws.cell(r, 1).value for r in range(2, 10)]
        check('5.3 blank filled and repeat renumbered, first keeps its ID', None not in ids and len(set(ids)) == 8 and ids[3] != 1 and ids[0] == 1, ids)
        t = ' '.join(last_toasts(page))
        check('5.4 toast says what was filled and renumbered', 'Filled 1 blank Row ID' in t and 'renumbered 1 repeated Row ID' in t, t)
        check('5.5 no page errors', not errors, errors)
    with app(pw, srv) as (page, errors):
        r = open_live(page, 'noid.xlsx', fx('no-rowid.xlsx'))
        page.evaluate("() => applyCellEdit(DATA_ROWS[0]._rowKey, 'TaskOwner', 'Someone')")
        page.wait_for_selector('#choice-back:not([hidden])', timeout=6000)
        q = page.locator('#choice-title').inner_text()
        page.click('#choice-back button:has-text("Add Row ID column")')
        wait_saved(page)
        ws = wb_of(get_opfs(page, 'noid.xlsx'))['TimelineExcel']
        head = [c.value for c in ws[1]]
        check('5.6 asks before adding a Row ID column', 'Row ID' in q, q)
        check('5.7 Row ID added after the last column, values filled', head[-1] == 'Row ID' and head[0] == 'Swimlane' and [ws.cell(r, len(head)).value for r in range(2, 10)] == list(range(1, 9)), head)
        check('5.8 rows now keyed by Row ID', page.evaluate("DATA_ROWS.every(r => r._rowKey.startsWith('id_'))"))
        check('5.9 no page errors', not errors, errors)

    # ── 6. Refused and waiting saves ─────────────────────────────────────────────────────────────────
    with app(pw, srv) as (page, errors):
        hook_toasts(page)
        open_live(page, 'lock.xlsx', fx('template.xlsx'))
        # Excel desktop holds the file: writes fail with InvalidStateError (spec 14), then it closes
        page.evaluate("""() => { window.__fails = 2; const h = LIVE.handle, real = h.createWritable.bind(h);
          h.createWritable = async (...a) => { if (window.__fails > 0) { window.__fails--; throw new DOMException('locked', 'InvalidStateError'); } return real(...a); }; }""")
        before = get_opfs(page, 'lock.xlsx')
        page.evaluate("() => applyCellEdit(DATA_ROWS[1]._rowKey, 'Title', 'Saved after the lock')")
        page.wait_for_function("LIVE.status === 'waiting'", timeout=6000)
        w = page.locator('#live-status').inner_text()
        check('6.1 a held file waits, edits kept, file unchanged', 'Waiting for Excel' in w and get_opfs(page, 'lock.xlsx') == before and page.evaluate("liveHasEdits()"), w)
        page.evaluate("window.dispatchEvent(new Event('focus'))")   # focus retries; the second failure keeps waiting
        page.wait_for_timeout(800)
        page.evaluate("window.dispatchEvent(new Event('focus'))")
        wait_saved(page, 15000)
        check('6.2 the save lands once the file is free', wb_of(get_opfs(page, 'lock.xlsx'))['TimelineExcel']['D3'].value == 'Saved after the lock')
        # the edit permission is gone: nothing written, the header asks for a click
        page.evaluate("""() => { const h = LIVE.handle; h.queryPermission = async () => 'prompt'; h.requestPermission = async () => 'denied'; }""")
        before = get_opfs(page, 'lock.xlsx')
        page.evaluate("() => applyCellEdit(DATA_ROWS[2]._rowKey, 'Title', 'Not allowed')")
        page.wait_for_function("LIVE.status === 'needs-permission'", timeout=6000)
        check('6.3 without edit permission nothing is written and Save to this workbook shows',
              get_opfs(page, 'lock.xlsx') == before and page.locator('#live-save-btn').count() == 1)
        page.click('#live-save-btn')
        page.wait_for_timeout(300)
        check('6.4 a denied prompt offers Download a copy', any('did not allow saving' in t for t in last_toasts(page)), last_toasts(page))
        check('6.5 no page errors', not errors, errors)
    with app(pw, srv) as (page, errors):
        # a workbook saved by a newer Lanetrace opens read-only
        src = parts(roundtrip)
        name = next(n for n in src if n.startswith('xl/worksheets/') and b'lanetrace-workbook' in src[n])
        src[name] = src[name].replace(b'<c r="B1"><v>1</v></c>', b'<c r="B1"><v>99</v></c>')
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
            for n, d in src.items(): z.writestr(n, d)
        newer = buf.getvalue()
        r = open_live(page, 'newer.xlsx', newer)
        page.evaluate("() => applyCellEdit(DATA_ROWS[1]._rowKey, 'Title', 'Should not save')")
        page.wait_for_timeout(1800)
        check('6.6 a newer format opens read-only and never saves', page.evaluate("LIVE.readOnly && LIVE.status === 'readonly'") and get_opfs(page, 'newer.xlsx') == newer,
              page.evaluate("LIVE && [LIVE.status, LIVE.message]"))
        check('6.7a no page errors', not errors, errors)
    with app(pw, srv) as (page, errors):
        # Excel saved a change while Lanetrace had edits: both survive (4.18.0 re-reads on focus)
        open_live(page, 'focus.xlsx', fx('template.xlsx'))
        page.evaluate("""() => { const h = LIVE.handle; h.queryPermission = async () => 'prompt'; }""")   # keep Lanetrace's edit unsaved
        page.evaluate("() => applyCellEdit(DATA_ROWS[1]._rowKey, 'TaskOwner', 'Lanetrace owner')")
        wb = wb_of(fx('template.xlsx')); wb['TimelineExcel']['D6'] = 'Renamed in Excel'
        b = io.BytesIO(); wb.save(b); put_opfs(page, 'focus.xlsx', b.getvalue())
        page.evaluate("window.dispatchEvent(new Event('focus'))")
        page.wait_for_timeout(800)
        got = page.evaluate("({ t: mergedRows()[4].Title, o: mergedRows()[1].TaskOwner, toasts: window.__toasts || [] })")
        check('6.7 focus picks up Excel\'s save and keeps Lanetrace\'s unsaved edit', got['t'] == 'Renamed in Excel' and got['o'] == 'Lanetrace owner', got)
        check('6.8 no page errors', not errors, errors)

sys.exit(summary())
