"""Offline-mode test (no Supabase): patient and doctor in two tabs of one browser.

Run with SUPABASE_URL / SUPABASE_KEY blank in index.html:

    python scripts/test_sync_offline.py index.html
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

url = Path(sys.argv[1]).resolve().as_uri()
errors = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    ctx = b.new_context()
    pat = ctx.new_page(); doc = ctx.new_page()
    for pg in (pat, doc):
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pat.goto(url + "#/patient")
    pat.wait_for_selector("input[name=name]")
    print("live label:", pat.inner_text("#live"))
    pat.fill("input[name=name]", "Test Patient")
    pat.click("text=Coming from home")
    assert pat.input_value("input[name=name]") == "Test Patient", "name wiped by toggle"
    pat.click("text=Get my token")
    pat.wait_for_selector(".ticket .no")
    print("ticket:", pat.inner_text(".ticket .no"))
    doc.goto(url + "#/doctor")
    doc.click("text=Call next")
    pat.wait_for_selector("text=IT'S YOUR TURN", timeout=3000)
    print("patient tab saw its turn: OK")
    doc.goto(url + "#/reception")
    doc.fill("input[name=name]", "Walk In")
    doc.click("text=Issue token")
    doc.wait_for_timeout(300)
    print("walk-in added:", "Walk In" in doc.inner_text("main"), "| form cleared:", doc.input_value("input[name=name]") == "")
    doc.goto(url + "#/dashboard")
    doc.once("dialog", lambda d: d.accept())
    doc.click("text=Load sample day")
    doc.wait_for_timeout(500)
    print("sample tokens:", doc.evaluate("S.tokens.length"))
    b.close()
print("errors:", errors or "none")
