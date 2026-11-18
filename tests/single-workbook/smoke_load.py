from harness import *
srv = serve()
with sync_playwright() as pw, app(pw, srv) as (page, errors):
    print(page.evaluate("PREVIEW_VERSION"), page.locator('#counts').inner_text())
    page.click('#settings-btn'); page.wait_for_timeout(300)
    page.evaluate("document.querySelector('details[data-g=data]').open = true")
    print(page.locator('#sp-live-section').inner_text()[:300])
    print('errors', errors)
