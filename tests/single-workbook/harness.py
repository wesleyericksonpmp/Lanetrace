"""Shared helpers for the single-workbook tests: a local web server for public/, a headless Chromium page that
records page errors, and helpers to put workbook bytes into the page's private file system (OPFS), where a
FileSystemFileHandle behaves like a picked file: getFile, createWritable and FileSystemObserver all work."""
import base64, functools, http.server, io, os, threading, zipfile
from contextlib import contextmanager
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
PUBLIC = os.path.join(REPO, 'public')
FIX = os.path.join(HERE, 'fixtures')
OUT = os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    h = functools.partial(Quiet, directory=PUBLIC)
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s

RESULTS = []
def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    import time; print(time.strftime('%H:%M:%S '), end=''); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail and not ok else ''))
    return ok

@contextmanager
def app(pw, server, profile=None):
    """Yields (page, errors). profile: a folder for a persistent browser profile, or None for a fresh one."""
    b = None
    if profile:
        ctx = pw.chromium.launch_persistent_context(profile, headless=True, accept_downloads=True)
    else:
        b = pw.chromium.launch(); ctx = b.new_context(accept_downloads=True)
    page = ctx.pages[0] if profile and ctx.pages else ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append('console.error: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    page.goto(f'http://127.0.0.1:{server.server_port}/lanetrace.html')
    page.wait_for_function('typeof patchWorkbook === "function" && document.querySelector("#tl-title")')
    page.wait_for_timeout(300)
    try:
        yield page, errors
    finally:
        ctx.close()
        if b: b.close()

def b64(data): return base64.b64encode(data).decode()

def put_opfs(page, name, data):
    """Writes bytes to OPFS as name (atomic swap, like Excel's save)."""
    page.evaluate("""async ([n, d]) => {
      const root = await navigator.storage.getDirectory();
      const fh = await root.getFileHandle(n, { create: true });
      const w = await fh.createWritable(); await w.write(Uint8Array.from(atob(d), c => c.charCodeAt(0))); await w.close();
    }""", [name, b64(data)])

def get_opfs(page, name):
    d = page.evaluate("""async n => {
      const root = await navigator.storage.getDirectory();
      const f = await (await root.getFileHandle(n)).getFile();
      const b = new Uint8Array(await f.arrayBuffer()); let s = '';
      for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000));
      return btoa(s);
    }""", name)
    return base64.b64decode(d)

def parts(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: z.read(n) for n in z.namelist()}

def summary():
    bad = [r for r in RESULTS if not r[1]]
    print(f'\n{len(RESULTS) - len(bad)} of {len(RESULTS)} checks passed')
    for n, _, d in bad: print('  FAIL', n, d)
    return 1 if bad else 0
