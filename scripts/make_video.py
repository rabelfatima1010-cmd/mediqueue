"""Make the LinkedIn walkthrough video (1920x1080 MP4, no sound) by driving the live app.

    python scripts/make_video.py

Three real screens side by side, all on the live site and the same demo clinic: the patient's phone,
the doctor's screen and the waiting-room TV. The script takes a token on the phone, then presses
"Call next" on the doctor's screen until it's the patient's turn, while captions explain each step.

Output: social-media-posts/linkedin/mediqueue-demo.mp4 and mediqueue-demo-cover.png
Needs ffmpeg on PATH and Playwright (uses the installed Microsoft Edge).
"""
import functools
import http.server
import json
import random
import shutil
import subprocess
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "social-media-posts" / "linkedin"
LIVE = "https://mediqueue-rabel.vercel.app/"
GITHUB = "github.com/rabelfatima1010-cmd/mediqueue"
FPS = 30

results = json.loads((ROOT / "ml" / "results.json").read_text())
ai = results["models"]["Gradient boosting (MediQueue AI)"]["mae"]
old = results["models"]["Old formula (people ahead x average)"]["mae"]

STAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box} html,body{margin:0;width:1920px;height:1080px;overflow:hidden}
body{font-family:Inter,"Segoe UI",system-ui,sans-serif;background:linear-gradient(135deg,#e3f4f1,#f4f7f8 45%,#eef3f5);color:#0f2a33}
#cap{position:absolute;left:40px;right:40px;top:26px;height:120px;display:flex;align-items:center;gap:22px}
#cap .n{flex:none;width:72px;height:72px;border-radius:20px;background:#0e8a7e;color:#fff;display:grid;place-items:center;font-size:38px;font-weight:800}
#cap .t{font-size:40px;font-weight:800;letter-spacing:-.01em;line-height:1.15}
#cap .s{font-size:24px;color:#5d7480;margin-top:6px;font-weight:500}
.row{position:absolute;left:40px;top:164px;display:flex;gap:40px}
.panel{display:flex;flex-direction:column;gap:8px}
.lbl{height:28px;font-size:20px;font-weight:700;color:#0a6b62}
.frame{border-radius:22px;overflow:hidden;background:#fff;box-shadow:0 10px 40px rgba(15,42,51,.16);border:1px solid #d5e4e7}
.phone .frame{border:10px solid #0f2a33;border-radius:44px}
iframe{border:0;display:block;background:#fff}
.mark{position:absolute;pointer-events:none;border:5px solid #f5a623;border-radius:16px;box-shadow:0 0 0 9999px rgba(15,42,51,.0);transition:opacity .2s}
.ripple{position:absolute;width:70px;height:70px;margin:-35px 0 0 -35px;border-radius:50%;background:rgba(245,166,35,.45);border:4px solid #f5a623;pointer-events:none}
.card{position:absolute;inset:0;display:none;flex-direction:column;align-items:center;justify-content:center;text-align:center;background:linear-gradient(135deg,#0a6b62,#06232a);color:#fff;z-index:10}
.card .logo{width:120px;height:120px;border-radius:32px;background:#fff;color:#0e8a7e;display:grid;place-items:center;font-size:84px;font-weight:900;margin-bottom:28px}
.card h1{font-size:96px;margin:0;letter-spacing:-.02em}
.card p{font-size:36px;margin:18px 0 0;color:#bfeee6;max-width:1400px;line-height:1.35}
.card .chips{display:flex;gap:16px;margin-top:40px;flex-wrap:wrap;justify-content:center}
.card .chips span{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.25);padding:12px 22px;border-radius:999px;font-size:26px}
.card .links{margin-top:48px;font-size:30px;line-height:1.7}
.card .links b{color:#5ee6d2}
</style></head><body>
<div id="cap"><div class="n">1</div><div><div class="t"></div><div class="s"></div></div></div>
<div class="row">
  <div class="panel phone"><div class="lbl">📱 Patient's phone</div><div class="frame"><iframe name="phone" width="390" height="824"></iframe></div></div>
  <div class="panel"><div class="lbl">🩺 Doctor's screen</div><div class="frame"><iframe name="doctor" width="560" height="844"></iframe></div></div>
  <div class="panel"><div class="lbl">📺 Waiting-room TV</div><div class="frame"><iframe name="tv" width="810" height="844"></iframe></div></div>
</div>
<div class="card" id="title"><div class="logo">+</div><h1>MediQueue</h1>
  <p>No more crowded waiting rooms. Patients take a token on their phone and wait from anywhere.</p>
  <div class="chips"><span>📱 Patient app</span><span>🩺 Doctor screen</span><span>📺 Waiting-room TV</span><span>⚡ Live sync</span><span>🤖 AI wait-time prediction</span></div></div>
<div class="card" id="end"><div class="logo">+</div><h1>MediQueue</h1>
  <p>Real-time sync with Supabase (Postgres + Realtime) · AI wait-time prediction with gradient boosting:
  average error <b style="color:#5ee6d2">__OLD__ → __AI__ min</b> on unseen days</p>
  <div class="links">▶ Try it: <b>mediqueue-rabel.vercel.app</b><br>💻 Code: <b>__GH__</b></div>
  <p style="font-size:28px;margin-top:40px">Built by Rabel Fatima</p></div>
<script>
function cap(n,t,s){document.querySelector('#cap .n').textContent=n;document.querySelector('#cap .t').textContent=t;document.querySelector('#cap .s').textContent=s||''}
function card(id,on){document.getElementById(id).style.display=on?'flex':'none'}
function mark(b){clearMarks();if(!b)return;const m=document.createElement('div');m.className='mark';Object.assign(m.style,{left:(b.x-8)+'px',top:(b.y-8)+'px',width:(b.width+16)+'px',height:(b.height+16)+'px'});document.body.append(m)}
function ripple(x,y){const r=document.createElement('div');r.className='ripple';r.style.left=x+'px';r.style.top=y+'px';document.body.append(r);setTimeout(()=>r.remove(),700)}
function clearMarks(){document.querySelectorAll('.mark').forEach(e=>e.remove())}
</script></body></html>"""


def serve(folder):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/stage.html"


class Recorder:
    def __init__(self, page, folder):
        self.page, self.folder, self.frames = page, folder, []

    def shoot(self, dur=None):
        p = self.folder / f"f{len(self.frames):05d}.png"
        t = time.time()
        self.page.screenshot(path=str(p))
        self.frames.append([p, dur, t])

    def hold(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            self.shoot()

    def still(self, seconds):
        self.shoot(dur=seconds)

    def durations(self):
        out = []
        for i, (p, dur, t) in enumerate(self.frames):
            if dur is None:
                nxt = self.frames[i + 1][2] if i + 1 < len(self.frames) else t + 0.2
                dur = min(max(nxt - t, 0.05), 0.6)
            out.append((p, dur))
        return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="mq-video-"))
    (work / "stage.html").write_text(STAGE.replace("__OLD__", f"{old:.1f}").replace("__AI__", f"{ai:.1f}")
                                     .replace("__GH__", GITHUB), encoding="utf-8")
    shots = work / "frames"; shots.mkdir()
    code = "video" + "".join(random.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(7))
    srv, stage_url = serve(work)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge")
            ctx = browser.new_context(viewport={"width": 1920, "height": 1080})
            ctx.clock.install(time=datetime.now().replace(hour=11, minute=40, second=0, microsecond=0))
            page = ctx.new_page()
            page.goto(stage_url)
            rec = Recorder(page, shots)

            def frame(name):
                return page.frame(name=name)

            def tap(loc, frames=3):
                b = loc.bounding_box()
                page.evaluate("([x,y]) => ripple(x,y)", [b["x"] + b["width"] / 2, b["y"] + b["height"] / 2])
                rec.shoot(); rec.shoot()
                loc.click()
                for _ in range(frames):
                    rec.shoot()

            # busy clinic first (sample day), then the TV and the phone join the same clinic
            page.evaluate("u => document.querySelector('iframe[name=doctor]').src = u", f"{LIVE}?c={code}&sample=1#/doctor")
            page.wait_for_function("() => true")
            time.sleep(1)
            frame("doctor").wait_for_function("typeof ready !== 'undefined' && ready && S.tokens.length > 20", timeout=30000)
            page.evaluate("u => document.querySelector('iframe[name=tv]').src = u", f"{LIVE}?c={code}#/display")
            page.evaluate("u => document.querySelector('iframe[name=phone]').src = u", f"{LIVE}?c={code}#/patient")
            time.sleep(1)
            frame("tv").wait_for_function("typeof ready !== 'undefined' && ready", timeout=30000)
            frame("tv").locator("text=Start display").click()
            frame("phone").wait_for_function("typeof ready !== 'undefined' && ready && S.tokens.length > 20", timeout=30000)
            for f in ("phone", "doctor", "tv"):
                frame(f).wait_for_function("document.querySelector('#live')?.textContent === 'Live sync'", timeout=30000)
            time.sleep(2.6)  # let the "sample day loaded" toast go

            # title
            page.evaluate("card('title', true)")
            rec.still(3.2)
            page.evaluate("card('title', false)")

            # 1. take a token
            phone = frame("phone")
            page.evaluate("cap(1, 'A patient takes a token on their phone', 'Scan the QR code at the clinic, or open the link from home')")
            rec.still(1.2)
            name = phone.locator("input[name=name]")
            b = name.bounding_box()
            page.evaluate("([x,y]) => ripple(x,y)", [b["x"] + 60, b["y"] + b["height"] / 2])
            name.click()
            for ch in "Sara Ahmed":
                name.type(ch)
                rec.shoot(dur=0.09)
            rec.still(0.4)
            phone.locator("button:has-text('Get my token')").scroll_into_view_if_needed()
            tap(phone.locator("button:has-text('Get my token')"))
            phone.wait_for_selector(".ai-note", timeout=15000)
            rec.hold(1.2)

            # 2. AI estimate
            page.evaluate("cap(2, 'AI predicts the wait, with a likely range', 'Gradient-boosted trees, trained in Python, running in the browser')")
            page.evaluate("b => mark(b)", phone.locator(".ai-note").bounding_box())
            rec.hold(2.2)
            page.evaluate("b => mark(b)", phone.locator(".kv").bounding_box())
            rec.hold(2.0)
            page.evaluate("mark(null)")

            # 3. doctor calls next, everything updates live
            doctor = frame("doctor")
            page.evaluate("cap(3, 'The doctor presses “Call next”…', '…and the TV and the patient\\'s phone update instantly')")
            rec.still(0.8)
            for i in range(8):
                if phone.evaluate("tok(myTokenId()).status") == "serving":
                    break
                tap(doctor.locator("button.btn.primary.big"), frames=1)
                if i == 0:
                    page.evaluate("cap(3, 'The doctor presses “Call next”…', '…and the TV and the patient\\'s phone update instantly (Supabase Realtime)')")
                rec.hold(2.3)

            # 4. your turn
            page.evaluate("cap(4, 'It\\'s your turn!', 'The phone alerts the patient and the TV calls the token with a voice announcement')")
            page.evaluate("b => mark(b)", phone.locator(".ticket").bounding_box())
            rec.hold(3.6)
            page.evaluate("mark(null)")
            rec.shoot()
            shutil.copy(rec.frames[-1][0], OUT / "mediqueue-demo-cover.png")

            # end card
            page.evaluate("card('end', true)")
            rec.still(5.5)
            browser.close()
    finally:
        srv.shutdown()

    lst = work / "frames.txt"
    items = rec.durations()
    lines = []
    for pth, d in items:
        lines += [f"file '{pth.as_posix()}'", f"duration {d:.3f}"]
    lines.append(f"file '{items[-1][0].as_posix()}'")
    lst.write_text("\n".join(lines), encoding="utf-8")
    total = sum(d for _, d in items)
    out = OUT / "mediqueue-demo.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-vf", f"fps={FPS},fade=t=in:st=0:d=0.4,fade=t=out:st={total - 0.5:.2f}:d=0.5,format=yuv420p",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-movflags", "+faststart", str(out)], check=True)
    print(f"wrote {out.relative_to(ROOT)} ({total:.1f}s, {len(items)} frames, {out.stat().st_size / 1e6:.1f} MB)")
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
