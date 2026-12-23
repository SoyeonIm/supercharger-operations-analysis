"""Browser regression checks for report data, filters and responsive layout."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import os
import shutil
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            executable=os.getenv("CHROMIUM_PATH") or (None if Path(p.chromium.executable_path).exists() else shutil.which("chromium"))
            browser=p.chromium.launch(executable_path=executable)
            for width,height in [(1440,900),(390,844)]:
                page=browser.new_page(viewport={"width":width,"height":height})
                errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.goto(f"http://127.0.0.1:{server.server_port}/",wait_until="networkidle")
                expect(page.locator("#voc-rows tr")).to_have_count(13)
                expect(page.locator("#voc-chart .voc-line")).to_have_count(5)
                page.locator("#voc-filters button[data-rule=ACCESS_METADATA]").click()
                expect(page.locator("#voc-rows tr")).to_have_count(5)
                page.locator("#voc-filters button[data-rule=all]").click()
                expect(page.locator("#voc-rows tr")).to_have_count(13)
                expect(page.locator("#records tr")).to_have_count(6)
                expect(page.locator("#audit-chart .audit-line")).to_have_count(6)
                expect(page.locator("#geography tbody tr")).to_have_count(6)
                expect(page.locator("#decision")).to_have_text("READY")
                page.locator("#scenario").select_option("policy")
                expect(page.locator("#decision")).to_have_text("HOLD")
                expect(page.locator("#sim-reason")).to_contain_text("policy_version")
                page.locator("#scenario").select_option("availability")
                expect(page.locator("#decision")).to_have_text("READY")
                assert page.locator("#visuals img, #geography img").evaluate_all("imgs => imgs.every(i => i.complete && i.naturalWidth > 0)"), "missing visual asset"
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.evaluate("""() => ({width: innerWidth, scrollWidth: document.documentElement.scrollWidth, candidates: [...document.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > innerWidth).slice(0,40).map(e => ({tag:e.tagName, class:typeof e.className==='string'?e.className:'svg', id:e.id, right:e.getBoundingClientRect().right, parent:e.parentElement?.className}))})""")
                assert not errors, errors
                print(f"PASS report {width}×{height}: both datasets, filters, layout")
                page.close()
            browser.close()
    finally:
        server.shutdown();server.server_close()

if __name__=="__main__": main()
