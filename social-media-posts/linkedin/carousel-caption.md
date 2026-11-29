"People ahead × average time" is how most queue apps guess your wait. It's usually wrong. 🤖

A few days ago I shared MediQueue, my clinic token and queue system. This time, the part I learned the most from: predicting how long each patient will actually wait.

The simple formula misses what really happens in a clinic:
⚙️ the average typed into Settings is often off
🏃 doctors speed up when it's busy and slow down later in the day
☕ breaks and lunch stop the queue
🚶 some people ahead aren't at the clinic yet, so they get skipped

What I built:
🧪 a clinic-day simulator in Python that follows the app's queue rules
🌲 gradient-boosted trees (scikit-learn) on 15 live signals
📏 two quantile models, so patients see a range ("most likely 12 to 25 min"), not false precision
🌐 the model exported to JSON and running in the browser, with a test that checks it matches Python exactly

Results on 150 unseen days:
📉 average error 12.9 → 10.3 min (20% lower)
📉 with 6+ people ahead: 21.6 → 16.2 min
🎯 the range held the real wait 80% of the time, which is exactly what it's built for

To be upfront: there's no real clinic data yet, so this is trained and tested on simulated days. The app already records every visit's times, so a real clinic could retrain it on its own history.

Swipe through the slides for the full story 👉

🔗 Live demo: https://mediqueue-rabel.vercel.app
💻 Code: https://github.com/rabelfatima1010-cmd/mediqueue

#MachineLearning #AI #Python #ScikitLearn #HealthTech #DataScience #BuildInPublic #Portfolio
