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
                expect(page.locator(".decision-summary article")).to_have_count(3)
                expect(page.locator("#coverage-chart .coverage-row")).to_have_count(2)
                expect(page.locator("#coverage-chart")).to_contain_text("71 / 186")
                expect(page.locator("#coverage-chart")).to_contain_text("0 / 186")
                expect(page.locator(".queue-head strong")).to_have_text("65")
                expect(page.locator("#approach [data-metric=koWay]")).to_have_text("71")
                expect(page.locator("#evidence-register .receipt-links a")).to_have_count(3)
                expect(page.locator("#operations .priority")).to_have_count(3)
                expect(page.locator("#operations .kpi")).to_have_count(3)
                expect(page.locator("footer, .eyebrow, .sources")).to_have_count(0)
                expect(page.locator("#voc-rows tr")).to_have_count(13)
                expect(page.locator("#voc-chart .voc-line")).to_have_count(5)
                page.locator("#case-details summary").click()
                page.locator("#voc-filters button[data-rule=ACCESS_METADATA]").click()
                expect(page.locator("#voc-rows tr")).to_have_count(5)
                page.locator("#voc-filters button[data-rule=all]").click()
                expect(page.locator("#voc-rows tr")).to_have_count(13)
                page.locator("#audit-details summary").click()
                expect(page.locator("#records tr")).to_have_count(6)
                expect(page.locator("#audit-chart .audit-line")).to_have_count(6)
                expect(page.locator("#geography tbody tr")).to_have_count(6)
                expect(page.locator("#decision")).to_have_text("HOLD")
                expect(page.locator("#sim-reason")).to_contain_text("policy_version")
                expect(page.locator("#tickets")).to_contain_text("Vehicle UI")
                expect(page.locator("#tickets")).to_contain_text("기준 p2 / 관측 p1")
                page.locator("#scenario").select_option("warning")
                expect(page.locator("#decision")).to_have_text("READY + WARNING")
                expect(page.locator("#tickets")).to_contain_text("개통 후 48시간 이내")
                page.locator("#scenario").select_option("unverified")
                expect(page.locator("#decision")).to_have_text("HOLD")
                page.locator("#scenario").select_option("ready")
                expect(page.locator("#decision")).to_have_text("READY")
                expect(page.locator("#tickets")).to_have_text("생성할 티켓 없음")
                expect(page.locator("#evidence .stall-grid span")).to_have_count(8)
                expect(page.locator("#visuals img")).to_have_count(0)
                page.locator("#scenario").select_option("availability")
                expect(page.locator("#decision")).to_have_text("READY")
                assert page.locator("#visuals img, #geography img").evaluate_all("imgs => imgs.every(i => i.complete && i.naturalWidth > 0)"), "missing visual asset"
                # Check actual content bounds, excluding intentionally scrollable table cells.
                overflow = page.evaluate("""() => [...document.querySelectorAll('main *')]
                  .filter(e => !e.closest('.tablewrap') || e.matches('.tablewrap'))
                  .filter(e => e.getBoundingClientRect().right > innerWidth + 0.5 || e.getBoundingClientRect().left < -0.5)
                  .map(e => ({tag: e.tagName, id: e.id, class: e.className}))""")
                assert not overflow, overflow
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "page-level horizontal scroll"
                assert not errors, errors
                print(f"PASS report {width}×{height}: both datasets, filters, layout")
                page.close()
            browser.close()
    finally:
        server.shutdown();server.server_close()

if __name__=="__main__": main()
