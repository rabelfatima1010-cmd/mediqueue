"""Take the README / LinkedIn screenshots (docs/screenshots) with Playwright + Microsoft Edge.

Loads a sample day (?sample=1) with the browser clock set to 12:40 today, so the
charts and times look like a normal clinic morning whenever you run it.

    python scripts/make_screens.py                    # uses index.html in this folder
    python scripts/make_screens.py http://localhost:5173
"""

import sys
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "screenshots"
BASE = sys.argv[1] if len(sys.argv) > 1 else (ROOT / "index.html").as_uri()
NOON = datetime.now().replace(hour=12, minute=40, second=0, microsecond=0)


def new_page(browser, **ctx):
    context = browser.new_context(**ctx)
    context.clock.install(time=NOON)
    page = context.new_page()
    page.goto(f"{BASE}?sample=1#/")
    page.wait_for_function("window.qrcode && S.tokens.length > 0")
    page.wait_for_timeout(2600)  # let the "sample loaded" toast disappear
    return page


def go(page, route, wait=500):
    page.evaluate(f"location.hash = '#/{route}'")
    page.wait_for_timeout(wait)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")

        # desktop screens
        page = new_page(browser, viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        go(page, "")
        page.screenshot(path=OUT / "1-home.png")
        go(page, "reception")
        page.screenshot(path=OUT / "3-reception.png")
        go(page, "doctor")
        page.screenshot(path=OUT / "4-doctor.png")
        go(page, "dashboard")
        page.screenshot(path=OUT / "6-dashboard.png", full_page=True)
        go(page, "display")
        page.click("text=Start display")
        page.wait_for_timeout(400)
        page.screenshot(path=OUT / "5-tv-display.png")

        # phone screens
        phone = new_page(browser, viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        go(phone, "patient")
        phone.click("text=Dr. Bilal Ahmed")
        phone.fill("input[name=name]", "Ahmed Raza")
        phone.click("text=Coming from home")
        phone.click("text=Get my token")
        phone.wait_for_timeout(2600)
        phone.screenshot(path=OUT / "2-patient-ticket.png")
        # the doctor calls this patient
        phone.evaluate("""() => { const t = tok(myTokenId()); t.arrived = true;
            S.tokens.filter(x => x.doctorId === t.doctorId && x.status !== 'done' && x.id !== t.id)
              .forEach(x => { x.status = 'done'; x.startAt = x.startAt || Date.now(); x.doneAt = Date.now(); });
            callNext(t.doctorId); }""")
        phone.wait_for_timeout(500)
        phone.screenshot(path=OUT / "7-patient-your-turn.png")

        browser.close()
    for f in sorted(OUT.glob("*.png")):
        print(f.relative_to(ROOT))


if __name__ == "__main__":
    main()
