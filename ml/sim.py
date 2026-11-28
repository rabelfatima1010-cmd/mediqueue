"""Simulated clinic days, used to train and test the wait-time model.

One doctor = one queue. The simulation runs minute by minute through a clinic day and follows the
same queue rules as the app (emergency > senior > arrival order, patients who are not at the clinic
yet are skipped). It adds the things a simple "people ahead x average minutes" formula misses:

* the average consultation time in Settings is often wrong (here off by up to +-30%)
* doctors speed up when the queue is long and slow down as the day goes on
* lunch and short breaks, with the doctor finishing the current patient first
* busy mornings and evenings, a quiet lunch hour
* online patients who arrive later than they took the token, or never come (no-shows)
* emergencies and seniors who join the queue ahead of others

Every 5 minutes it takes a snapshot of each waiting patient: the features the app can see at that
moment, and the label = minutes until that patient's consultation actually started.
"""
import numpy as np

OPEN = 9 * 60            # clinic opens 09:00 (minutes after midnight)
LAST_TOKEN = 16 * 60 + 30  # no new tokens after 16:30
CLOSE_HARD = 21 * 60

# Same order as etaFeatures() in index.html
FEATURES = [
    "ahead", "pos", "ahead_arrived", "has_current", "elapsed", "roll_avg", "cfg_avg", "n_done",
    "hour", "on_break", "queue_len", "self_arrived", "self_priority", "min_since_token", "rule_eta",
]


def arrival_profile(m):
    h = m / 60
    return (0.6 + 0.8 * np.exp(-((h - 10.5) / 1.2) ** 2) + 0.6 * np.exp(-((h - 15.5) / 1.0) ** 2)
            - 0.5 * np.exp(-((h - 13.2) / 0.6) ** 2))


def queue_order(waiting):
    """The app's queue(): emergency first, then seniors, arrived before not-arrived, then by time."""
    return sorted(waiting, key=lambda t: (-t["priority"], -int(t["arrived"]), t["created"]))


def features(tok, q, cur, done_durs, cfg, m, on_break):
    """Features for one waiting token at minute m. Mirrors etaFeatures() in index.html."""
    pos = next(i for i, x in enumerate(q) if x is tok)
    elapsed = (m - cur["called"]) if cur else 0.0
    if len(done_durs) >= 2:
        last = done_durs[-8:]
        roll = sum(last) / len(last)
        avg_r = max(2, round(roll))          # the app rounds for its formula
    else:
        roll = float(cfg)
        avg_r = cfg
    rule = pos * avg_r + (max(1, avg_r - round(elapsed)) if cur else 0) + (10 if on_break else 0)
    return [
        pos + (1 if cur else 0),                       # ahead
        pos,                                           # pos
        sum(1 for x in q[:pos] if x["arrived"]),       # ahead_arrived
        1 if cur else 0,                               # has_current
        elapsed,                                       # elapsed
        roll,                                          # roll_avg
        cfg,                                           # cfg_avg
        min(len(done_durs), 30),                       # n_done
        m / 60,                                        # hour
        1 if on_break else 0,                          # on_break
        len(q),                                        # queue_len
        1 if tok["arrived"] else 0,                    # self_arrived
        tok["priority"],                               # self_priority
        m - tok["created"],                            # min_since_token
        rule,                                          # rule_eta (the app's old formula)
    ]


def simulate_doctor_day(rng, snapshot_every=5, stop_at=None):
    """Rows of (features, minutes until called). With stop_at, returns the queue state at that minute instead."""
    mu = rng.uniform(6, 15)                                 # true minutes per patient
    cfg = int(max(3, round(mu * rng.uniform(0.7, 1.3))))    # what the clinic typed in Settings
    rate = rng.uniform(0.8, 1.05) / mu                      # arrivals per minute at profile 1.0
    lunch_at = OPEN + 4 * 60 + rng.normal(0, 15) if rng.random() < 0.7 else None
    lunch_len = rng.uniform(25, 50)

    tokens, waiting, done_durs = [], [], []
    cur, state, until, on_break = None, "idle", 0.0, False
    snaps = []  # (token, minute, features)

    m = OPEN
    while m < CLOSE_HARD:
        # new tokens
        if m < LAST_TOKEN:
            for _ in range(rng.poisson(rate * arrival_profile(m))):
                pr = rng.choice([0, 1, 2], p=[0.86, 0.11, 0.03])
                online = pr != 2 and rng.random() < 0.6
                arrive_at = m if not online else (m + rng.uniform(5, 50) if rng.random() > 0.05 else None)
                t = {"created": m + rng.random() * 0.99, "priority": int(pr), "arrived": not online,
                     "arrive_at": arrive_at, "start": None, "status": "waiting"}
                tokens.append(t); waiting.append(t)
        for t in waiting:
            if not t["arrived"] and t["arrive_at"] is not None and t["arrive_at"] <= m:
                t["arrived"] = True

        # doctor
        if state != "idle" and m >= until:
            if state == "consult":
                done_durs.append(until - cur["start"]); cur["done"] = until
            cur, on_break = None, False
            state = "idle"
            if lunch_at is not None and m >= lunch_at:
                state, until, on_break, lunch_at = "break", m + lunch_len, True, None
            elif rng.random() < 0.04:
                state, until, on_break = "break", m + rng.uniform(5, 12), True
        if state == "idle" and lunch_at is not None and m >= lunch_at:
            state, until, on_break, lunch_at = "break", m + lunch_len, True, None
        if state == "idle" and waiting:
            q = queue_order(waiting)
            nxt = next((t for t in q if t["arrived"]), q[0])
            waiting.remove(nxt)
            nxt["start"] = nxt["called"] = m
            cur = nxt
            if nxt["arrived"]:
                fatigue = 0.95 + 0.03 * (m - OPEN) / 60
                rush = min(1.0, max(0.72, 1 - 0.035 * max(0, len(q) - 3)))
                dur = mu * fatigue * rush * rng.lognormal(-0.06, 0.35)
                state, until = "consult", m + max(1.5, dur)
                nxt["status"] = "done"
            else:  # called but not here: marked no-show after 2 minutes
                state, until = "calling", m + 2
                nxt["status"] = "noshow"; nxt["start"] = None

        if stop_at is not None and m == stop_at:
            return export_state(tokens, waiting, cur, cfg, on_break, done_durs, m)

        # snapshots
        if m % snapshot_every == 0 and waiting:
            q = queue_order(waiting)
            for t in q:
                snaps.append((t, m, features(t, q, cur, done_durs, cfg, m, on_break)))

        if m >= LAST_TOKEN and not waiting and state == "idle":
            break
        m += 1

    rows = [(f, t["start"] - mm) for t, mm, f in snaps if t["start"] is not None]
    return rows


def export_state(tokens, waiting, cur, cfg, on_break, done_durs, m):
    """The queue at minute m in the app's token format, plus the features Python computes, for the
    browser parity test (scripts/test_eta_parity.py)."""
    wait_ids = {id(t) for t in waiting}
    q = queue_order(waiting)
    out = []
    for t in tokens:
        if id(t) in wait_ids:
            st = "waiting"
        elif t is cur:
            st = "serving"
        else:
            st = t["status"]
        out.append({"created": t["created"], "priority": t["priority"], "arrived": t["arrived"], "status": st,
                    "startAt": t.get("called") if st == "serving" else (t["start"] if st == "done" else None),
                    "doneAt": t.get("done") if st == "done" else None,
                    "features": features(t, q, cur, done_durs, cfg, m, on_break) if st == "waiting" else None})
    return {"minute": m, "cfg": cfg, "on_break": on_break, "tokens": out}


def make_dataset(n_days, seed, doctors_per_day=3):
    rng = np.random.default_rng(seed)
    X, y, day = [], [], []
    for d in range(n_days):
        for _ in range(doctors_per_day):
            for f, label in simulate_doctor_day(rng):
                X.append(f); y.append(label); day.append(d)
    return np.array(X, dtype=float), np.array(y, dtype=float), np.array(day)
