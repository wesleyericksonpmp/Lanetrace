import sys
from harness import *
srv = serve()
with sync_playwright() as pw, app(pw, srv) as (page, errors):
    for fx in ['template.xlsx', 'excel-resaved.xlsx']:
        data = open(os.path.join(FIX, fx), 'rb').read()
        r = page.evaluate("""async d => {
          const bytes = Uint8Array.from(atob(d), c => c.charCodeAt(0));
          const loaded = await loadXlsx(new File([bytes], 'x.xlsx'));
          const base = loaded.rows; assignRowKeys(base);
          const target = base.map(r => ({...r}));
          target[1] = {...target[1], Title: 'Edited title', EndDate: '2027-02-01'};
          target.push({ _rowKey: 'new_1', RowID: 99, Swimlane: 'Product', Title: 'Added row', EndDate: '2027-03-01' });
          try {
            const res = await patchWorkbook(bytes, base, target, { settings: planSettings() });
            const back = await loadXlsx(new File([res.bytes], 'y.xlsx'));
            return { ok: true, stats: res.stats, n: back.rows.length, t: back.rows[1].Title, e: back.rows[1].EndDate,
              extras: back.workbook.extras.found, src: back.workbook.extras.source, fp: back.workbook.extras.fingerprints.size,
              b64: btoa(String.fromCharCode(...res.bytes)) };
          } catch (e) { return { ok: false, err: e.code + ': ' + e.message + e.stack }; }
        }""", b64(data))
        if not r['ok']: print(fx, r['err']); continue
        out = base64.b64decode(r.pop('b64'))
        open(os.path.join(OUT, 'smoke-' + fx), 'wb').write(out)
        print(fx, r)
        a, b = parts(data), parts(out)
        print('  changed:', [n for n in b if a.get(n) != b[n]])
    print('errors', errors)
