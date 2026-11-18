"""Screenshots of the 4.18 UI for a visual check (out/shot-*.png)."""
import io, openpyxl
from harness import *
srv = serve()
def fx(n): return open(os.path.join(FIX, n), 'rb').read()
with sync_playwright() as pw, app(pw, srv) as (page, errors):
    page.set_viewport_size({'width': 1400, 'height': 900})
    put_opfs(page, 'Program Plan.xlsx', fx('template.xlsx'))
    page.evaluate("""async () => { const h = await (await navigator.storage.getDirectory()).getFileHandle('Program Plan.xlsx');
      await liveOpenHandle(h); LIVE.handle.queryPermission = async () => 'prompt'; LIVE.handle.requestPermission = async () => 'prompt';
      applyCellEdit(DATA_ROWS[1]._rowKey, 'Title', 'Edited'); }""")
    page.wait_for_timeout(1500)
    page.screenshot(path=os.path.join(OUT, 'shot-header-needs-save.png'), clip={'x': 0, 'y': 0, 'width': 1400, 'height': 140})
    page.click('#settings-btn'); page.wait_for_timeout(300)
    page.evaluate("document.querySelector('details[data-g=data]').open = true; document.getElementById('sp-live-section').scrollIntoView()")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(OUT, 'shot-settings.png'))
    page.keyboard.press('Escape')
    page.evaluate("""() => askConflicts([{ key: 'id_3', kind: 'field', field: 'EndDate', title: 'Build and integration', excel: '2027-02-20', mine: '2027-01-15' },
       { key: 'id_5', kind: 'deleted-excel', title: 'Pilot', excel: null, mine: {} }], 'Program Plan.xlsx')""") if False else None
    page.evaluate("""() => { askConflicts([{ key: 'id_3', kind: 'field', field: 'EndDate', title: 'Build and integration', excel: '2027-02-20', mine: '2027-01-15' },
       { key: 'id_5', kind: 'deleted-excel', title: 'Pilot', excel: null, mine: {} }], 'Program Plan.xlsx'); }""")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(OUT, 'shot-conflict.png'))
    page.set_viewport_size({'width': 390, 'height': 800}); page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(OUT, 'shot-conflict-phone.png'))
    print('errors', errors)
