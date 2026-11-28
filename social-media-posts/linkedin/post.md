I built MediQueue: a smart token and queue system for clinics. 🏥

We've all been there: a crowded waiting room, no idea how many people are ahead of you, and you can't step out for 5 minutes in case your name gets called.

So I built a system where patients can wait from anywhere:

📱 Scan a QR code (or open a link at home) and take a token
⏱️ See your live place in line, estimated wait and "your turn around 11:40"
🏠 Coming from home? It tells you when to leave
🔔 Your phone alerts you when it's your turn
📺 The waiting-room TV shows "Now serving" for each room, with a chime and a voice announcement: "Token A 17, please go to room 1"

Behind the scenes:
🗂️ Reception adds walk-ins, marks arrivals and sets senior or emergency priority
🩺 Doctors complete and call the next patient in one tap
📊 The owner sees patients per hour, average wait, consultation time, no-shows and patient ratings

🤖 The AI part: predicting each patient's wait
"People ahead x average time" is usually wrong: doctors speed up when it's busy, take breaks, and some patients ahead aren't even at the clinic yet. So I trained gradient-boosted trees (Python, scikit-learn) on 15 live signals, plus two quantile models that give a range: "~18 min, most likely 12 to 25".
📉 On 150 unseen days: average error 12.92 → 10.35 min (20% better; with 6+ people ahead 21.55 → 16.23 min)
🎯 The range held the real wait 80% of the time, exactly what it's built for
🌐 The model runs in the browser, and a test checks it gives the same answers as Python
To be upfront: there's no real clinic data yet, so I trained it on a clinic-day simulator I built. A clinic using it would retrain on its own history.

A few things I'm proud of:
✅ Smart ordering: emergency → seniors → arrival time, and patients who haven't arrived yet are skipped automatically
✅ Real-time sync across every phone, tablet and TV with Supabase (Postgres + Realtime): when the doctor presses "Call next", the patient's phone and the TV update in under a second
✅ Token numbers are handed out by a Postgres function under a lock, so two patients tapping at the same moment never get the same number
✅ Row-level security, and each demo visitor gets their own private clinic
✅ Vanilla JavaScript front end, no framework: runs on any phone, tablet or smart TV browser

🔗 Try the live demo: https://mediqueue-rabel.vercel.app
💻 Code: https://github.com/rabelfatima1010-cmd/mediqueue
Tip: open the demo on your laptop, scan the QR code with your phone and take a token, then press "Call next" on the doctor screen and watch your phone.

This is my third project in a series of real business tools, after QR Dine (QR ordering for restaurants) and DocuFlow AI (AI invoice processing).

If you run a clinic, lab or hospital, or know someone who does, I'd love your feedback. 🙌

#MachineLearning #AI #Python #WebDevelopment #JavaScript #HealthTech #Healthcare #Frontend #BuildInPublic #Portfolio #Freelancing #Pakistan
