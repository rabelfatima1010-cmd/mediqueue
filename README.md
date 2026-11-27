# MediQueue: smart token & queue system for clinics

Patients scan a QR code at the clinic (or open a link at home) to take a token. They see their live place in line, the estimated wait and the time their turn will come, so they can wait anywhere instead of in a crowded waiting room. When the doctor presses **Call next**, the patient's phone alerts them and the waiting-room TV shows the token with a chime and a voice announcement: *"Token A 17, please go to room 1."*

### 🔗 [Try the live demo](https://mediqueue-rabel.vercel.app) · [Source code](https://github.com/rabelfatima1010-cmd/mediqueue)

Tip: open the **waiting-room TV** and the **patient view** in two windows side by side, take a token, then press **Call next** on the doctor screen and watch everything update instantly. Add `?sample=1` to the link to load a busy sample day.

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
- **Real-time sync:** every open screen updates instantly using the browser's `BroadcastChannel` API, with a `localStorage` event fallback. No server, no refresh.
- **Voice & sound:** Web Speech API for announcements, a Web Audio chime, and phone vibration on the patient's ticket.
- **Day rollover:** tokens reset each day and a short summary of previous days is kept.

## Project layout

```
index.html                  the whole app (HTML + JavaScript)
style.css                   styles
scripts/make_screens.py     retakes docs/screenshots with Playwright + Edge (sample day at 12:40)
docs/screenshots/           README and post screenshots
social-media-posts/         LinkedIn post text
```

## Tech

Plain HTML, CSS and JavaScript in two files (`index.html`, `style.css`); no framework, no build step, no backend. One small library from a CDN generates the QR code. Works on phones, tablets, desktops and smart TV browsers.

## Run it

Open `index.html` in a browser, or serve the folder:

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

Clinic name, doctors, rooms, token letters and average consultation time are edited on the Dashboard.

## Demo vs real version

This demo keeps data in the visitor's browser, so screens sync between tabs and windows on the same device. A production version for a clinic adds a small backend (e.g. Supabase/Firebase or Node + Postgres) for sync across every phone and the TV, WhatsApp/SMS alerts when a patient is 3rd in line, staff logins, appointment booking for later days, multiple branches, Urdu language, and monthly reports.
