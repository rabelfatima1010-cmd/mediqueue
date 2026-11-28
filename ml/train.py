"""Train the MediQueue wait-time model and export it for the browser.

    python ml/train.py

1. Simulates clinic days (ml/sim.py): separate days for training and for testing.
2. Compares three ways to predict "minutes until this patient is called":
     - the app's old formula: people ahead x average consultation time
     - linear regression on the same features
     - gradient-boosted trees (the model the app uses), plus two more for a 10%-90% range
3. Writes eta-model.js (loaded by index.html), ml/results.json and docs/screenshots/8-eta-results.png.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import Ridge

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ml"))
from sim import FEATURES, make_dataset  # noqa: E402

TRAIN_DAYS, TEST_DAYS = 600, 150


def export_tree_model(model, X_probe):
    """Flatten a fitted GradientBoostingRegressor into small arrays for JavaScript."""
    trees = []
    for est in model.estimators_[:, 0]:
        tr = est.tree_
        leaf = tr.feature < 0
        trees.append([
            [int(f) if f >= 0 else -1 for f in tr.feature],
            [0 if lf else float(f"{t:.7g}") for t, lf in zip(tr.threshold, leaf)],
            [int(c) for c in tr.children_left],
            [int(c) for c in tr.children_right],
            [round(float(v), 5) if lf else 0 for v, lf in zip(tr.value[:, 0, 0], leaf)],
        ])
    lr = model.learning_rate
    raw = sum(est.predict(X_probe[:1].astype(np.float32)) for est in model.estimators_[:, 0])
    init = float(model.predict(X_probe[:1])[0] - lr * raw[0])
    return {"init": round(init, 5), "lr": lr, "trees": trees}


def js_predict(m, x):
    """Same walk as treeSum() in index.html, to check the export."""
    s = m["init"]
    for f, thr, left, right, val in m["trees"]:
        i = 0
        while f[i] >= 0:
            i = left[i] if x[f[i]] <= thr[i] else right[i]
        s += m["lr"] * val[i]
    return s


def metrics(pred, y):
    err = np.abs(pred - y)
    return {
        "mae": round(float(err.mean()), 2),
        "median_ae": round(float(np.median(err)), 2),
        "p90_ae": round(float(np.percentile(err, 90)), 2),
        "within_5": round(float((err <= 5).mean() * 100), 1),
        "bias": round(float((pred - y).mean()), 2),
    }


def main():
    t0 = time.time()
    Xtr, ytr, _ = make_dataset(TRAIN_DAYS, seed=7)
    Xte, yte, _ = make_dataset(TEST_DAYS, seed=2026)
    print(f"train rows {len(ytr):,} ({TRAIN_DAYS} days x 3 doctors) | test rows {len(yte):,} ({TEST_DAYS} unseen days)"
          f" | {time.time() - t0:.0f}s")

    rng = np.random.default_rng(0)
    sub = rng.choice(len(ytr), size=min(150_000, len(ytr)), replace=False)
    Xs, ys = Xtr[sub], ytr[sub]

    rule = Xte[:, FEATURES.index("rule_eta")]
    ridge = Ridge(alpha=1.0).fit(Xs, ys)
    t0 = time.time()
    p50 = GradientBoostingRegressor(loss="absolute_error", n_estimators=160, max_depth=4, learning_rate=0.08,
                                    subsample=0.8, min_samples_leaf=40, random_state=1).fit(Xs, ys)
    p10 = GradientBoostingRegressor(loss="quantile", alpha=0.1, n_estimators=90, max_depth=3, learning_rate=0.1,
                                    subsample=0.8, min_samples_leaf=40, random_state=1).fit(Xs, ys)
    p90 = GradientBoostingRegressor(loss="quantile", alpha=0.9, n_estimators=90, max_depth=3, learning_rate=0.1,
                                    subsample=0.8, min_samples_leaf=40, random_state=1).fit(Xs, ys)
    print(f"trained gradient boosting in {time.time() - t0:.0f}s")

    pred = {
        "Old formula (people ahead x average)": rule,
        "Linear regression": np.clip(ridge.predict(Xte), 0, None),
        "Gradient boosting (MediQueue AI)": np.clip(p50.predict(Xte), 0, None),
    }
    res = {name: metrics(p, yte) for name, p in pred.items()}
    lo, hi = np.clip(p10.predict(Xte), 0, None), np.clip(p90.predict(Xte), 0, None)
    lo, hi = np.minimum(lo, pred["Gradient boosting (MediQueue AI)"]), np.maximum(hi, pred["Gradient boosting (MediQueue AI)"])
    coverage = float(((yte >= lo) & (yte <= hi)).mean() * 100)
    width = float((hi - lo).mean())

    # by how many people are ahead
    ahead = Xte[:, FEATURES.index("ahead")]
    buckets = [(0, 2, "0-2 ahead"), (3, 5, "3-5 ahead"), (6, 99, "6+ ahead")]
    by_ahead = {}
    for a, b, name in buckets:
        mk = (ahead >= a) & (ahead <= b)
        by_ahead[name] = {"rows": int(mk.sum()),
                          "old_mae": round(float(np.abs(rule[mk] - yte[mk]).mean()), 2),
                          "ai_mae": round(float(np.abs(pred["Gradient boosting (MediQueue AI)"][mk] - yte[mk]).mean()), 2)}

    imp = sorted(zip(FEATURES, p50.feature_importances_), key=lambda x: -x[1])
    old, ai = res["Old formula (people ahead x average)"]["mae"], res["Gradient boosting (MediQueue AI)"]["mae"]
    summary = {
        "train_days": TRAIN_DAYS, "test_days": TEST_DAYS, "train_rows": int(len(ytr)), "test_rows": int(len(yte)),
        "test_mean_wait": round(float(yte.mean()), 1),
        "models": res, "range_coverage": round(coverage, 1), "range_width": round(width, 1),
        "by_ahead": by_ahead, "improvement_pct": round(100 * (old - ai) / old),
        "feature_importance": {k: round(float(v), 3) for k, v in imp},
    }

    for name, r in res.items():
        print(f"{name:40s} MAE {r['mae']:5.2f} min | P90 err {r['p90_ae']:5.1f} | within 5 min {r['within_5']:4.1f}% | bias {r['bias']:+.1f}")
    print(f"10-90% range: holds the real wait {coverage:.1f}% of the time (target 80%), average width {width:.1f} min")
    print("by people ahead:", by_ahead)
    print("top features:", ", ".join(f"{k} {v:.2f}" for k, v in imp[:6]))

    # export + parity check against sklearn
    model = {"features": FEATURES, "version": time.strftime("%Y-%m-%d"),
             "metrics": {"old_mae": old, "ai_mae": ai, "improvement_pct": summary["improvement_pct"],
                         "coverage": summary["range_coverage"], "test_days": TEST_DAYS, "within_5": res["Gradient boosting (MediQueue AI)"]["within_5"]},
             "p50": export_tree_model(p50, Xte), "p10": export_tree_model(p10, Xte), "p90": export_tree_model(p90, Xte)}
    probe = Xte[rng.choice(len(Xte), 2000, replace=False)]
    for k, mdl in (("p50", p50), ("p10", p10), ("p90", p90)):
        diff = np.abs(np.array([js_predict(model[k], x) for x in probe]) - mdl.predict(probe)).max()
        print(f"export check {k}: max difference {diff:.4f} min")
        assert diff < 0.05, "exported model does not match"

    js = "// Generated by ml/train.py - wait-time model (gradient-boosted trees). Do not edit by hand.\n"
    js += "window.ETA_MODEL = " + json.dumps(model, separators=(",", ":")) + ";\n"
    (ROOT / "eta-model.js").write_text(js, encoding="utf-8")
    (ROOT / "ml" / "results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    # a few test rows with the expected outputs, for the browser parity test
    sample = rng.choice(len(Xte), 300, replace=False)
    (ROOT / "ml" / "parity_cases.json").write_text(json.dumps({
        "X": Xte[sample].round(6).tolist(),
        "p50": [float(v) for v in p50.predict(Xte[sample].round(6))],
        "p10": [float(v) for v in p10.predict(Xte[sample].round(6))],
        "p90": [float(v) for v in p90.predict(Xte[sample].round(6))]}), encoding="utf-8")
    print(f"wrote eta-model.js ({(ROOT / 'eta-model.js').stat().st_size / 1024:.0f} KB)")
    chart(summary)


def chart(s):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed, skipping chart"); return
    names = ["Old formula", "Linear\nregression", "MediQueue AI\n(gradient boosting)"]
    vals = [m["mae"] for m in s["models"].values()]
    within = [m["within_5"] for m in s["models"].values()]
    colors = ["#aab4b8", "#7fb3ad", "#0e8a7e"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=150)
    for ax, data, title, fmt in ((axes[0], vals, "Average error (minutes, lower is better)", "{:.1f} min"),
                                 (axes[1], within, "Predictions within 5 minutes (higher is better)", "{:.0f}%")):
        bars = ax.bar(names, data, color=colors, width=0.6)
        for b, v in zip(bars, data):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt.format(v), ha="center", va="bottom",
                    fontsize=12, fontweight="bold", color="#0f2a33")
        ax.set_title(title, fontsize=11, color="#0f2a33", loc="left")
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.set_yticks([]); ax.tick_params(axis="x", labelsize=10, colors="#0f2a33")
        ax.set_ylim(0, max(data) * 1.22)
    fig.suptitle(f"Predicting a patient's wait: tested on {s['test_days']} unseen simulated clinic days "
                 f"({s['test_rows']:,} predictions)", fontsize=12, x=0.01, ha="left", color="#0f2a33")
    fig.text(0.01, 0.01, f"The AI also gives a range (10th-90th percentile) that held the real wait "
             f"{s['range_coverage']:.0f}% of the time (target 80%).", fontsize=9.5, color="#5d7480")
    fig.tight_layout(rect=(0, 0.05, 1, 0.92))
    out = ROOT / "docs" / "screenshots" / "8-eta-results.png"
    fig.savefig(out); print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
