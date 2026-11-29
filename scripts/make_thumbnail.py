"""Render the video thumbnail (docs/social/thumbnail.html) to a 1920x1080 PNG.

    python scripts/make_thumbnail.py      (run scripts/make_video.py first)

The TV and the phone are cut from the video's last frame (mediqueue-demo-cover.png), so they show
the same moment: the TV calling the patient's token while the phone says "It's your turn".

Output: social-media-posts/linkedin/mediqueue-demo-thumbnail.png
"""
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "social" / "thumbnail.html"
OUT = ROOT / "social-media-posts" / "linkedin" / "mediqueue-demo-thumbnail.png"

COVER = ROOT / "social-media-posts" / "linkedin" / "mediqueue-demo-cover.png"
# positions of the phone screen and the TV screen in the video's 1920x1080 frame
for name, crop in (("_phone.png", "390:824:50:210"), ("_tv.png", "800:834:1098:206")):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(COVER), "-vf", f"crop={crop}", str(SRC.with_name(name))], check=True)

r = json.loads((ROOT / "ml" / "results.json").read_text())
html = (SRC.read_text(encoding="utf-8")
        .replace("__OLD__", f"{r['models']['Old formula (people ahead x average)']['mae']:.1f}")
        .replace("__AI__", f"{r['models']['Gradient boosting (MediQueue AI)']['mae']:.1f}"))
tmp = SRC.with_name("_thumbnail_filled.html")
tmp.write_text(html, encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    page = b.new_page(viewport={"width": 1920, "height": 1080})
    page.goto(tmp.as_uri())
    page.wait_for_load_state("networkidle")
    page.screenshot(path=str(OUT))
    b.close()
tmp.unlink()
for name in ("_phone.png", "_tv.png"):
    SRC.with_name(name).unlink()
print("wrote", OUT.relative_to(ROOT))
