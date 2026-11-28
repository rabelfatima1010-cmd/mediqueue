# MediQueue: smart token & queue system for clinics

Patients scan a QR code at the clinic (or open a link at home) to take a token. They see their live place in line, the estimated wait and the time their turn will come, so they can wait anywhere instead of in a crowded waiting room. When the doctor presses **Call next**, the patient's phone alerts them and the waiting-room TV shows the token with a chime and a voice announcement: *"Token A 17, please go to room 1."*

### 🔗 [Try the live demo](https://mediqueue-rabel.vercel.app) · [Source code](https://github.com/rabelfatima1010-cmd/mediqueue)

Tip: open the demo on your laptop and scan the QR code on the home page with your phone. Take a token on the phone, open the **waiting-room TV** on the laptop, then press **Call next** on the doctor screen: the phone and the TV update together, live. Every visitor gets their own demo clinic (the `?c=...` code in the link), so you never see anyone else's queue. Add `?sample=1` to the link to start with a busy sample day.

![Waiting-room TV](docs/screenshots/5-tv-display.png)

| Patient's phone | When it's their turn |
|---|---|
| ![Patient ticket](docs/screenshots/2-patient-ticket.png) | ![Your turn](docs/screenshots/7-patient-your-turn.png) |

| Reception | Doctor |
|---|---|
| ![Reception](docs/screenshots/3-reception.png) | ![Doctor](docs/screenshots/4-doctor.png) |

![Owner dashboard](docs/screenshots/6-dashboard.png)

## Five screens, one system

| Screen | Who uses it | What it does |
|---|---|---|
| 📱 Patient | Patients, on their own phone | Choose a doctor (sees how many are waiting), take a token, live position, ETA and "your turn around 11:40", "leave home in 15 min" advice, "I'm at the clinic" button, alert when it's their turn, 1–5 star rating after the visit |
| 🗂️ Reception | Front desk | Add walk-ins, mark online patients as arrived, raise priority (senior 60+ / emergency), cancel, printable check-in QR poster |
| 🩺 Doctor | Each doctor | Current patient and how long they waited, **Complete & call next** in one tap, recall, no-show, take a break, upcoming queue |
| 📺 Waiting-room TV | Screen in the waiting area | "Now serving" per room, next 4 tokens, clock, flashing card + chime + spoken announcement |
| 📊 Dashboard | Clinic owner | Patients today, % who booked online, average wait, average consultation, no-show rate, ratings, patients per hour chart, per-doctor table, settings |

## 🤖 AI wait-time prediction

The first version estimated a patient's wait as *people ahead x average consultation time*. That misses a lot: the average typed into Settings is often wrong, doctors speed up when the queue is long and slow down late in the day, lunch breaks, patients who took a token from home and aren't at the clinic yet (they get skipped), emergencies joining ahead of you.

So the estimate now comes from **gradient-boosted trees** (scikit-learn) that look at 15 live signals: people ahead and how many of them are actually here, how long the current patient has been inside, the doctor's real pace today, breaks, the time of day, how long the patient has already waited, and the old formula's answer. Two more models give a **likely range** (10th to 90th percentile), so the patient sees *"~18 min, most likely between 12 and 25"* instead of a number that sounds more certain than it is.

![Wait-time model results](docs/screenshots/8-eta-results.png)

| Tested on 150 unseen simulated clinic days (56,599 predictions) | Average error | 90% of errors under | Within 5 min |
|---|---|---|---|
| Old formula (people ahead x average) | 12.92 min | 32.0 min | 39.4% |
| Linear regression | 12.31 min | 27.06 min | 28.1% |
| **Gradient boosting (MediQueue AI)** | **10.35 min** | **23.98 min** | **41.1%** |

- **20% lower average error**, and the gain grows with the queue: with 6+ people ahead the error drops from 21.55 to 16.23 minutes.
- The **likely range held the real wait 79.8% of the time** (it is built to hold it 80% of the time), so it is honest about uncertainty.
- The model runs **in the browser**: `ml/train.py` exports the trees to `eta-model.js` (33.7 min average wait in the test set), and `scripts/test_eta_parity.py` checks that the browser computes exactly the same features and predictions as Python.

**Honest note:** there is no real clinic data here yet, so the model is trained on a clinic-day simulator (`ml/sim.py`) that follows the app's queue rules and models arrivals, consultation times, breaks, late arrivals and no-shows. The app already records every token's times, so a clinic using MediQueue would retrain the same pipeline on its own history.

## How the queue works

- **Fair, smart ordering:** emergency first, then seniors (60+), then by time. Patients who took a token from home but haven't arrived yet are skipped automatically, so the doctor never waits for an empty chair.
- **Wait-time estimates:** from the AI model above, with the old formula (people ahead x the doctor's rolling average of their last 8 consultations) as a fallback.
- **Real-time sync across devices:** patients' phones, the reception PC, the doctor's tablet and the TV all share one clinic in Supabase (Postgres). Supabase Realtime pushes every change to every open screen in under a second, and the TV announcement travels as a Realtime broadcast. If a device drops off the network it catches up when it reconnects.
- **No duplicate tokens:** token numbers are handed out by a Postgres function (`create_token`) under a lock, so two patients taking a token at the same moment always get different numbers.
- **Safe by default for a public demo:** row-level security lets the app read, add and edit, but never delete; clearing a day goes through one function that only touches that clinic. Each visitor gets their own clinic code, and the patient form asks for made-up details.
- **Voice & sound:** Web Speech API for announcements, a Web Audio chime, and phone vibration on the patient's ticket.
- **Day rollover:** tokens reset each day and a short summary of previous days is kept.

## Project layout

```
index.html                  the whole app (HTML + JavaScript, including the Supabase sync layer)
style.css                   styles
supabase/schema.sql         database: tables, security rules, create_token / clear_day functions, realtime
eta-model.js                the trained wait-time model (generated by ml/train.py)
ml/sim.py                   clinic-day simulator + the 15 features
ml/train.py                 trains and compares the models, exports eta-model.js, draws the results chart
ml/results.json             test results
scripts/make_screens.py     retakes docs/screenshots with Playwright + Edge (sample day at 12:40)
scripts/test_sync_cloud.py  two browser profiles as phone + clinic PC: tokens, Call next, numbering, security
scripts/test_sync_offline.py  same flow without Supabase (tabs of one browser)
scripts/test_eta_parity.py  browser vs Python: same features and predictions
docs/screenshots/           README and post screenshots
social-media-posts/         LinkedIn post text
```

## Tech

- **Front end:** plain HTML, CSS and JavaScript (no framework, no build step), Web Speech API, Web Audio, QR codes
- **Back end:** Supabase: Postgres with row-level security, a PL/pgSQL function for atomic token numbers, Realtime (database changes + broadcast)
- **AI:** Python, NumPy, scikit-learn (gradient boosting with quantile loss), exported to JSON and run in JavaScript
- **Hosting:** Vercel (static)
- **Testing:** Playwright scripts that drive two separate browser profiles as two devices

Without Supabase settings the app still runs fully offline, syncing between tabs of one browser.

## Run it

1. Create a free project at [supabase.com](https://supabase.com), open **SQL Editor**, paste `supabase/schema.sql` and press **Run**.
2. In **Project Settings → API Keys**, copy the Project URL and the **publishable** key into `SUPABASE_URL` and `SUPABASE_KEY` at the top of the script in `index.html`. (Never put the secret / service_role key in the page.)
3. Open `index.html` in a browser, or serve the folder:

```bash
python -m http.server 5173
# http://localhost:5173
```

Deploy for free as a static site on Vercel, Netlify, GitHub Pages or Render (no build command; publish the folder).

## Settings (top of the script in `index.html`)

| Setting | What it does |
|---|---|
| `DEVELOPER` | Your name and link in the footer |
| `PUBLIC_URL` | Live demo link used in the check-in QR code (blank = current page) |
| `SUPABASE_URL`, `SUPABASE_KEY` | Your Supabase project URL and publishable key (blank = offline mode) |

Clinic name, doctors, rooms, token letters and average consultation time are edited on the Dashboard.

## Demo vs real version

In this public demo, anyone who has a clinic's link can open and change that clinic, which is fine for made-up data. A version for a real clinic adds staff logins (so only reception and doctors can change the queue, and patients only see their own token), WhatsApp/SMS alerts when a patient is 3rd in line, appointment booking for later days, multiple branches, Urdu language and monthly reports.
