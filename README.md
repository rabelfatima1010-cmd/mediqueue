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

## How the queue works

- **Fair, smart ordering:** emergency first, then seniors (60+), then by time. Patients who took a token from home but haven't arrived yet are skipped automatically, so the doctor never waits for an empty chair.
- **ETAs that learn:** each doctor's time per patient is a rolling average of their last 8 real consultations (it starts from the value set in Settings), so estimates get more accurate through the day.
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
scripts/make_screens.py     retakes docs/screenshots with Playwright + Edge (sample day at 12:40)
scripts/test_sync_cloud.py  two browser profiles as phone + clinic PC: tokens, Call next, numbering, security
scripts/test_sync_offline.py  same flow without Supabase (tabs of one browser)
docs/screenshots/           README and post screenshots
social-media-posts/         LinkedIn post text
```

## Tech

- **Front end:** plain HTML, CSS and JavaScript (no framework, no build step), Web Speech API, Web Audio, QR codes
- **Back end:** Supabase: Postgres with row-level security, a PL/pgSQL function for atomic token numbers, Realtime (database changes + broadcast)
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
