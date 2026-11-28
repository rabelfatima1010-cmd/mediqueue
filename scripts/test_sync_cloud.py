"""Cross-device sync test: two separate browser profiles act as a phone and the clinic PC.

    python scripts/test_sync_cloud.py https://mediqueue-rabel.vercel.app/
    python scripts/test_sync_cloud.py index.html
"""
import sys, re, time
from pathlib import Path
from playwright.sync_api import sync_playwright

url = sys.argv[1] if sys.argv[1].startswith("http") else Path(sys.argv[1]).resolve().as_uri()
errors = []


def watch(pg, tag):
    pg.on("pageerror", lambda e: errors.append(f"{tag}: {e}"))
    pg.on("console", lambda m: m.type == "error" and errors.append(f"{tag}: {m.text}"))


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    pc = b.new_context(); phone = b.new_context(viewport={"width": 390, "height": 844})
    clinic_pc = pc.new_page(); watch(clinic_pc, "pc")
    clinic_pc.goto(url + "#/")
    clinic_pc.wait_for_function("ready === true", timeout=15000)
    clinic_pc.wait_for_function("document.querySelector('#live').textContent === 'Live sync'", timeout=15000)
    code = clinic_pc.evaluate("CLINIC")
    print("PC: cloud =", clinic_pc.evaluate("CLOUD"), "| clinic", code, "| live:", clinic_pc.inner_text("#live"))
    print("QR link:", clinic_pc.evaluate("checkinUrl()"))

    # phone opens the same clinic (as if it scanned the QR)
    ph = phone.new_page(); watch(ph, "phone")
    ph.goto(url + "?c=" + code + "#/patient")
    ph.wait_for_selector("input[name=name]", timeout=15000)
    ph.wait_for_function("document.querySelector('#live').textContent === 'Live sync'", timeout=15000)
    ph.fill("input[name=name]", "Phone Patient")
    ph.click("text=Get my token")
    ph.wait_for_selector(".ticket .no", timeout=10000)
    t0 = time.time()
    label = ph.inner_text(".ticket .no")
    print("phone got token:", label)

    # the PC (doctor screen) sees it without reloading
    clinic_pc.evaluate("location.hash = '#/doctor'")
    clinic_pc.wait_for_selector(f"text={label}", timeout=10000)
    print(f"PC doctor screen shows {label}: OK")

    # two tokens at the same moment from both devices get different numbers
    a, c = clinic_pc.evaluate("""() => Promise.all([
        createToken({ name: 'Same Time 1', doctorId: 'd1' }), createToken({ name: 'Same Time 2', doctorId: 'd1' })
      ]).then(r => r.map(label))""")
    print("simultaneous tokens:", a, c, "| different:", a != c)

    # doctor calls next -> phone sees its turn
    clinic_pc.evaluate("location.hash = '#/doctor'")
    clinic_pc.click("text=Call next")
    t1 = time.time()
    ph.wait_for_selector("text=IT'S YOUR TURN", timeout=10000)
    print(f"phone saw IT'S YOUR TURN after {time.time() - t1:.1f}s: OK")

    # reload the phone: state comes back from the server
    ph.reload(); ph.wait_for_selector("text=IT'S YOUR TURN", timeout=15000)
    print("phone after reload still shows its turn: OK")

    # sample day on PC -> phone's dashboard sees it
    clinic_pc.evaluate("location.hash = '#/dashboard'")
    clinic_pc.click("text=Load sample day")
    clinic_pc.wait_for_timeout(3000)
    n_pc = clinic_pc.evaluate("S.tokens.length")
    ph.evaluate("location.hash = '#/dashboard'"); ph.wait_for_timeout(1500)
    n_ph = ph.evaluate("S.tokens.length")
    print("sample day tokens: pc", n_pc, "| phone", n_ph)

    # settings change syncs
    clinic_pc.fill("input[value='City Care Clinic']", "Shifa Test Clinic"); clinic_pc.keyboard.press("Tab")
    ph.wait_for_function("S.clinic === 'Shifa Test Clinic'", timeout=10000)
    print("clinic name synced to phone: OK")

    # a different visitor gets a different clinic and sees none of this
    other = b.new_context().new_page(); watch(other, "other")
    other.goto(url + "#/"); other.wait_for_function("ready === true", timeout=15000)
    print("new visitor clinic:", other.evaluate("CLINIC"), "| tokens:", other.evaluate("S.tokens.length"), "| name:", other.evaluate("S.clinic"))

    # direct delete with the public key must be refused
    res = other.evaluate("""async () => { const r = await db.from('tokens').delete().eq('clinic_id', '%s').select(); return { error: r.error && r.error.message, deleted: (r.data || []).length }; }""" % code)
    print("anon delete attempt:", res)
    b.close()
print("errors:", errors or "none")
