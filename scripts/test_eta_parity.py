"""Check that the browser computes the same wait-time features and predictions as Python.

    python scripts/test_eta_parity.py

1. Trees: the exported model (eta-model.js) run in the browser vs scikit-learn on 300 test rows.
2. Features: real queue states from the simulator are loaded into the app at the same clock time,
   and etaFeatures() in index.html must equal features() in ml/sim.py.
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ml"))
from sim import FEATURES, simulate_doctor_day  # noqa: E402

cases = json.loads((ROOT / "ml" / "parity_cases.json").read_text())
midnight = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
ok = True

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    page = browser.new_page()
    page.route("**/supabase-js*", lambda r: r.abort())  # offline mode: nothing is written to the server
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.clock.set_fixed_time(midnight + timedelta(hours=9))
    page.goto((ROOT / "index.html").as_uri() + "#/")
    page.wait_for_function("window.ETA_MODEL && ready")

    # 1. trees
    got = page.evaluate("X => ['p50','p10','p90'].map(k => X.map(x => treeSum(ETA_MODEL[k], x)))", cases["X"])
    for k, g in zip(("p50", "p10", "p90"), got):
        diff = float(np.max(np.abs(np.array(g) - np.array(cases[k]))))
        print(f"trees {k}: max difference vs scikit-learn {diff:.5f} min over {len(g)} rows")
        ok &= diff < 0.05

    # 2. features
    worst, checked = 0.0, 0
    for seed in range(1, 31):
        for minute in (10 * 60 + 5, 11 * 60 + 40, 13 * 60 + 20, 15 * 60 + 35):
            st = simulate_doctor_day(np.random.default_rng(seed), stop_at=minute)
            if not isinstance(st, dict):
                continue
            now = midnight + timedelta(minutes=minute)
            page.clock.set_fixed_time(now)
            base = midnight.timestamp() * 1000
            toks = [{"id": f"t{i}", "no": i + 1, "prefix": "A", "doctorId": "d1", "name": "x", "phone": "",
                     "priority": t["priority"], "source": "online", "arrived": t["arrived"], "status": t["status"],
                     "createdAt": base + t["created"] * 60000,
                     **({"startAt": base + t["startAt"] * 60000} if t["startAt"] is not None else {}),
                     **({"doneAt": base + t["doneAt"] * 60000} if t["doneAt"] is not None else {})}
                    for i, t in enumerate(st["tokens"])]
            js = page.evaluate("""([toks, cfg, onBreak]) => {
                S.tokens = toks; S.doctors[0].avg = cfg; S.doctors[0].onBreak = onBreak;
                return toks.filter(t => t.status === 'waiting').map(t => [t.id, etaFeatures(tok(t.id))]); }""",
                               [toks, st["cfg"], st["on_break"]])
            expect = {f"t{i}": t["features"] for i, t in enumerate(st["tokens"]) if t["features"]}
            for tid, f in js:
                d = np.abs(np.array(f, float) - np.array(expect[tid], float))
                if d.max() > 1e-6:
                    bad = [FEATURES[j] for j in np.where(d > 1e-6)[0]]
                    print(f"  seed {seed} {minute // 60}:{minute % 60:02d} {tid}: differs in {bad}")
                worst = max(worst, float(d.max())); checked += 1
    print(f"features: {checked} waiting patients compared, largest difference {worst:.2e}")
    ok &= worst < 1e-6 and checked > 50
    ok &= not errors
    if errors:
        print("page errors:", errors)
    browser.close()

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
