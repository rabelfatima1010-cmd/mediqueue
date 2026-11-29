"""Render the LinkedIn carousel (docs/social/carousel.html) to a PDF and one PNG per slide.

    python scripts/make_carousel.py

Numbers on the AI slide come from ml/results.json, so re-run this after re-training.
Output: social-media-posts/linkedin/mediqueue-carousel.pdf and carousel/slide-1.png ... slide-9.png
"""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "social" / "carousel.html"
OUT = ROOT / "social-media-posts" / "linkedin"

r = json.loads((ROOT / "ml" / "results.json").read_text())
old = r["models"]["Old formula (people ahead x average)"]["mae"]
ai = r["models"]["Gradient boosting (MediQueue AI)"]["mae"]
values = {
    "__OLD__": f"{old:.1f}", "__AI__": f"{ai:.1f}", "__IMP__": str(r["improvement_pct"]),
    "__OLD6__": f"{r['by_ahead']['6+ ahead']['old_mae']:.1f}", "__AI6__": f"{r['by_ahead']['6+ ahead']['ai_mae']:.1f}",
    "__COV__": f"{r['range_coverage']:.0f}", "__TEST_DAYS__": str(r["test_days"]), "__TRAIN_DAYS__": str(r["train_days"]),
}

html = SRC.read_text(encoding="utf-8")
for k, v in values.items():
    html = html.replace(k, v)
filled = SRC.with_name("_carousel_filled.html")
filled.write_text(html, encoding="utf-8")

(OUT / "carousel").mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    page = b.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
    page.goto(filled.as_uri())
    page.wait_for_load_state("networkidle")
    slides = page.locator("section.slide")
    for i in range(slides.count()):
        slides.nth(i).screenshot(path=str(OUT / "carousel" / f"slide-{i + 1}.png"))
    page.pdf(path=str(OUT / "mediqueue-carousel.pdf"), width="1080px", height="1350px", print_background=True,
             margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
    b.close()
filled.unlink()
print(f"wrote 9 slides to social-media-posts/linkedin/carousel/ and mediqueue-carousel.pdf")
