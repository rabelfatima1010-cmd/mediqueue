Nobody should have to sit in a crowded clinic for an hour just to hear their name called. 🏥

So I built MediQueue: patients take a token on their phone and wait from anywhere. 🔊 Watch with sound on.

What you're seeing in the video, all live on three separate screens:
📱 A patient takes a token and sees their place in line
🩺 The doctor taps "Call next"
📺 The TV and the patient's phone update in under a second, and the TV announces the token

The part I'm proudest of: AI wait-time prediction 🤖
"People ahead × average time" is usually wrong. Doctors speed up when it's busy, take breaks, and some people ahead aren't even at the clinic yet. So I trained a gradient-boosting model (Python, scikit-learn) on 15 live signals. It gives a range, not just one number: "~18 min, most likely 12 to 25".

On 150 unseen days, the average error dropped from 12.9 to 10.3 minutes, and the range held the real wait 80% of the time. To be upfront: there's no real clinic data yet, so it's trained on a clinic simulator I built.

Built with JavaScript, Supabase (Postgres + Realtime), Python and scikit-learn, deployed on Vercel.

▶ Try it: open the demo on your laptop and scan the QR with your phone
🔗 https://mediqueue-rabel.vercel.app
💻 https://github.com/rabelfatima1010-cmd/mediqueue

Project #3 in my series of real business tools, after QR Dine and DocuFlow AI.

Run a clinic, lab or hospital? I'd love your feedback 🙌

#MachineLearning #HealthTech #Python #WebDevelopment #BuildInPublic
