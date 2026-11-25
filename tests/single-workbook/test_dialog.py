"""Lanetrace 4.19.1 checks: the item form (Description grows and expands, Notes toolbar and Preview,
Tab stays in the form, field layout, field border contrast).
Run: python tests/single-workbook/test_dialog.py"""
import sys
from harness import *

def fx(name): return open(os.path.join(FIX, name), 'rb').read()

LONG = ('Scope: every unit in the first wave, the training plan, the go-live checklist and the support rota. '
        'Deliverables: signed-off plan, trained super users, a working report. Definition of done: all units live.')

srv = serve()
with sync_playwright() as pw:
    with app(pw, srv) as (page, errors):
        page.set_viewport_size({'width': 1366, 'height': 900})
        put_opfs(page, 'plan.xlsx', fx('template.xlsx'))
        page.evaluate("""async () => { const root = await navigator.storage.getDirectory();
          await liveOpenHandle(await root.getFileHandle('plan.xlsx')); render(); }""")
        key = page.evaluate("() => DATA_ROWS[0]._rowKey")
        page.evaluate("k => openEditor(k)", key)
        page.wait_for_timeout(300)

        # 1. Description grows with its text, up to 8 lines, then scrolls
        h0 = page.evaluate("() => document.getElementById('f-desc').getBoundingClientRect().height")
        page.fill('#f-desc', LONG)
        d = page.evaluate("""() => { const el = document.getElementById('f-desc');
          return { h: el.getBoundingClientRect().height, hidden: el.scrollHeight - el.clientHeight }; }""")
        check('1.1 Description grows with its text and shows all of it', d['h'] > h0 and d['hidden'] <= 1, {'h0': h0, **d})
        page.fill('#f-desc', LONG * 6)
        big = page.evaluate("() => document.getElementById('f-desc').getBoundingClientRect().height")
        check('1.2 Description stops growing at about 8 lines', big < 220, big)

        # 2. Expand description, one field at a time, Escape shrinks first
        page.click('#desc-expand')
        s = page.evaluate("""() => ({ wide: document.getElementById('modal').classList.contains('desc-wide'),
          pressed: document.getElementById('desc-expand').getAttribute('aria-pressed'),
          name: document.getElementById('desc-expand').getAttribute('aria-label'),
          h: document.getElementById('f-desc').getBoundingClientRect().height,
          focus: document.activeElement.id })""")
        check('2.1 Expand description widens the form and makes Description tall', s['wide'] and s['pressed'] == 'true' and s['h'] >= 240 and s['focus'] == 'f-desc', s)
        check('2.2 the button is renamed Shrink description', s['name'] == 'Shrink description', s['name'])
        page.click('#notes-expand')
        s = page.evaluate("""() => ({ desc: document.getElementById('modal').classList.contains('desc-wide'),
          notes: document.getElementById('modal').classList.contains('notes-wide') })""")
        check('2.3 expanding Notes shrinks Description', s['notes'] and not s['desc'], s)
        page.keyboard.press('Escape')
        s = page.evaluate("""() => ({ open: document.getElementById('modal-back').classList.contains('on'),
          notes: document.getElementById('modal').classList.contains('notes-wide') })""")
        check('2.4 Escape shrinks the expanded field and keeps the form open', s['open'] and not s['notes'], s)

        # 3. Notes toolbar: link with Ctrl+K, the palette stays shut, Preview shows a clickable link
        page.fill('#f-notes', 'See the plan')
        page.evaluate("() => { const t = document.getElementById('f-notes'); t.focus(); t.setSelectionRange(8, 12); }")
        page.keyboard.press('Control+k')
        page.keyboard.type('https://example.com/plan')
        n = page.evaluate("() => ({ v: document.getElementById('f-notes').value, pal: PAL.open })")
        check('3.1 Ctrl+K in Notes wraps the selection as a link and selects the address', n['v'] == 'See the [plan](https://example.com/plan)', n)
        check('3.2 Ctrl+K in Notes does not open the command palette', not n['pal'], n)
        page.evaluate("() => { const t = document.getElementById('f-notes'); t.setSelectionRange(t.value.length, t.value.length); }")
        page.keyboard.press('Enter'); page.keyboard.type('one'); page.keyboard.press('Enter'); page.keyboard.type('two')
        page.evaluate("() => { const t = document.getElementById('f-notes'); const v = t.value; t.focus(); t.setSelectionRange(v.indexOf('one'), v.length); }")
        page.click('#notes-toolbar [data-md="ul"]')
        page.evaluate("() => { const t = document.getElementById('f-notes'); t.setSelectionRange(0, 3); }")
        page.click('#notes-toolbar [data-md="strike"]')
        v = page.evaluate("() => document.getElementById('f-notes').value")
        check('3.3 Bullet prefixes every selected line and Strikethrough wraps', v == '~~See~~ the [plan](https://example.com/plan)\n- one\n- two', v)
        page.click('#notes-preview-btn')
        p = page.evaluate("""() => { const pv = document.getElementById('notes-preview'), a = pv.querySelector('a');
          return { shown: !pv.hidden, taHidden: document.getElementById('f-notes').hidden, href: a && a.href, target: a && a.target,
                   del: !!pv.querySelector('del'), li: pv.querySelectorAll('li').length,
                   disabled: document.querySelector('#notes-toolbar [data-md="bold"]').disabled }; }""")
        check('3.4 Preview shows the formatted notes with a clickable link', p['shown'] and p['taHidden'] and p['href'] == 'https://example.com/plan' and p['target'] == '_blank' and p['del'] and p['li'] == 2, p)
        check('3.5 formatting buttons are off while previewing', p['disabled'], p)
        page.click('#notes-preview-btn')
        check('3.6 Write again shows the Markdown box', page.evaluate("() => !document.getElementById('f-notes').hidden"))
        page.evaluate("() => document.getElementById('f-notes').focus()")
        page.keyboard.press('Escape')   # closes (nothing expanded)
        page.keyboard.press('Control+k')
        check('3.7 Ctrl+K outside Notes still opens the command palette', page.evaluate("() => PAL.open"))
        page.keyboard.press('Escape')

        # 4. Tab stays inside the form
        page.evaluate("k => openEditor(k)", key); page.wait_for_timeout(200)
        out = False
        for _ in range(80):
            page.keyboard.press('Tab')
            if not page.evaluate("() => !!document.activeElement.closest('#modal')"): out = True; break
        back = False
        for _ in range(80):
            page.keyboard.press('Shift+Tab')
            if not page.evaluate("() => !!document.activeElement.closest('#modal')"): back = True; break
        check('4.1 Tab and Shift+Tab never leave the form', not out and not back, {'tab': out, 'shiftTab': back})
        check('4.2 the form is announced as modal', page.evaluate("() => document.getElementById('modal-back').getAttribute('aria-modal')") == 'true')

        # 5. Layout: Depends on is wide enough, Health stays inside, toolbar targets are 32px
        L = page.evaluate("""() => { const r = s => document.querySelector(s).getBoundingClientRect();
          const sec = document.getElementById('fld-start').parentElement.getBoundingClientRect();
          return { dep: r('#f-deps').width, healthRight: r('#f-health').right, rowRight: sec.right,
                   btns: [...document.querySelectorAll('#notes-toolbar button, #desc-expand')].map(b => [Math.round(b.getBoundingClientRect().width), Math.round(b.getBoundingClientRect().height)]) }; }""")
        check('5.1 the Depends on box is at least 90px wide', L['dep'] >= 90, L['dep'])
        check('5.2 Health stays inside the form edge', L['healthRight'] <= L['rowRight'] + 0.5, L)
        check('5.3 toolbar and expand buttons are at least 32x32', all(w >= 32 and h >= 32 for w, h in L['btns']), L['btns'])

        # 6. Field borders reach 3:1 in light and dark
        RATIO = r"""() => { const lum = c => { const m = c.match(/[\d.]+/g).map(Number).slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * m[0] + .7152 * m[1] + .0722 * m[2]; };
          const el = document.getElementById('f-owner'); const b = getComputedStyle(el).borderTopColor, bg = getComputedStyle(document.getElementById('modal')).backgroundColor;
          const x = lum(b), y = lum(bg); return +((Math.max(x, y) + .05) / (Math.min(x, y) + .05)).toFixed(2); }"""
        page.mouse.move(5, 5)
        light = page.evaluate(RATIO)
        page.evaluate("() => document.documentElement.setAttribute('data-theme', 'dark')"); page.wait_for_timeout(200)
        dark = page.evaluate(RATIO)
        page.evaluate("() => document.documentElement.removeAttribute('data-theme')")
        check('6.1 field borders are at least 3:1 in light and dark', light >= 3 and dark >= 3, {'light': light, 'dark': dark})

        # 7. A toast while the form is open sits above the footer
        page.evaluate("() => toast('Title is required', 'err')"); page.wait_for_timeout(250)
        t = page.evaluate("() => ({ toast: document.getElementById('toast').getBoundingClientRect().bottom, foot: document.getElementById('modal-foot').getBoundingClientRect().top })")
        check('7.1 the toast does not cover the form buttons', t['toast'] <= t['foot'], t)
        check('7.2 no page errors', not errors, errors)

sys.exit(summary())
