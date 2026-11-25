"""Lanetrace 4.19.2 checks: two copies of lanetrace.html in different folders keep their own plan workbook,
settings and edits. Opened as files, every copy shares one browser storage (found in the 4.19 work test, where a
second folder's copy reopened the first folder's workbook of the same name).
Run: python tests/single-workbook/test_copies.py"""
import functools, http.server, shutil, sys, tempfile, threading
from harness import *

root = tempfile.mkdtemp()
for c in ('copyA', 'copyB', 'copyC'):
    os.makedirs(os.path.join(root, c))
    shutil.copy(os.path.join(PUBLIC, 'lanetrace.html'), os.path.join(root, c))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=root))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}'

def visit(page, copy):
    page.goto(f'{BASE}/{copy}/lanetrace.html')
    page.wait_for_function('typeof patchWorkbook === "function" && document.querySelector("#tl-title")')
    page.wait_for_timeout(1200)

def open_live(page, name):
    put_opfs(page, name, open(os.path.join(FIX, 'template.xlsx'), 'rb').read())
    return page.evaluate("""async n => { const r = await navigator.storage.getDirectory();
      return await liveOpenHandle(await r.getFileHandle(n)); }""", name)

live = lambda page: page.evaluate("LIVE && LIVE.name")

with sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(); page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    visit(page, 'copyA')
    open_live(page, 'a.xlsx')
    page.evaluate("() => { SETTINGS.timelineTitle = 'Plan A'; saveSettingsLocal(); }")
    check('1.1 copy A opens its workbook live', live(page) == 'a.xlsx', live(page))
    page.evaluate("() => applyCellEdit(DATA_ROWS[0]._rowKey, 'TaskOwner', 'Pending in A')")   # unsaved when we leave

    visit(page, 'copyB')
    check('1.2 copy B in another folder does not reopen copy A\'s workbook', live(page) is None, live(page))
    check('1.3 copy B shows Open plan, not A\'s plan', page.evaluate("!!document.getElementById('sp-live-open')"))
    check('1.4 copy B does not get copy A\'s title', page.evaluate("SETTINGS.timelineTitle") != 'Plan A', page.evaluate("SETTINGS.timelineTitle"))
    check('1.5 copy B does not get copy A\'s pending edits', page.evaluate("Object.keys(SETTINGS.dataOverlay || {}).length") == 0,
          page.evaluate("JSON.stringify(SETTINGS.dataOverlay)"))
    open_live(page, 'b.xlsx')
    check('1.6 copy B opens its own workbook', live(page) == 'b.xlsx', live(page))

    visit(page, 'copyA')
    check('2.1 copy A still reopens its own workbook after B opened another', live(page) == 'a.xlsx', live(page))
    check('2.2 copy A keeps its title', page.evaluate("SETTINGS.timelineTitle") == 'Plan A', page.evaluate("SETTINGS.timelineTitle"))
    visit(page, 'copyB')
    check('2.3 copy B reopens b.xlsx', live(page) == 'b.xlsx', live(page))

    # A copy's first visit picks up settings saved by 4.19.1 and earlier under the shared key, once
    page.evaluate("() => localStorage.setItem('lanetrace-settings', JSON.stringify({ timelineTitle: 'From 4.19.1' }))")
    visit(page, 'copyC')
    check('3.1 first visit of a copy moves the shared 4.19.1 settings over', page.evaluate("SETTINGS.timelineTitle") == 'From 4.19.1',
          page.evaluate("SETTINGS.timelineTitle"))
    check('3.2 the shared key stays for other copies', page.evaluate("localStorage.getItem('lanetrace-settings')") is not None)

    # 4. Open plan is always in the header (4.19.2, decision 1A)
    vis = lambda sel: page.evaluate("s => { const e = document.querySelector(s); return !!e && !e.hidden && e.offsetParent !== null; }", sel)
    check('4.1 no plan open: the header shows Open plan', vis('#live-open-btn'))
    check('4.2 the sync folder sits in a closed Older section', page.evaluate("!document.getElementById('sp-sync-section').open"))
    open_live(page, 'c.xlsx')
    check('4.3 a plan open: the header shows the file name as a button', vis('#live-file-btn') and not vis('#live-open-btn'))
    page.click('#live-file-btn')
    shown = page.evaluate("[...document.querySelectorAll('#live-menu button')].filter(b => !b.hidden).map(b => b.textContent)")
    check('4.4 the file menu offers Save, Open another plan, Download a copy and Close plan',
          shown == ['Save to this workbook', 'Open another plan…', 'Download a copy', 'Close plan'], shown)
    check('4.5 the menu says it is open and takes focus', page.evaluate("document.getElementById('live-file-btn').getAttribute('aria-expanded') === 'true' && document.activeElement.closest('#live-menu') !== null"))
    page.keyboard.press('Escape')
    check('4.6 Escape closes the menu', not page.evaluate("document.getElementById('live-menu').classList.contains('on')"))
    page.click('#settings-btn'); page.evaluate("document.querySelector('details[data-g=data]').open = true; document.getElementById('sp-sync-section').open = true")
    check('4.7 a paused sync folder offers Close plan to use it', vis('#btn-sync-close-plan'))
    page.evaluate("() => { window.askConfirm = askConfirm = async () => true; }")
    page.click('#btn-sync-close-plan'); page.wait_for_timeout(400)
    check('4.8 Close plan from there closes the plan and Open plan comes back', page.evaluate("LIVE === null") and vis('#live-open-btn'))
    check('4.9 no page errors', not errors, errors)
    ctx.close(); b.close()

sys.exit(summary())
