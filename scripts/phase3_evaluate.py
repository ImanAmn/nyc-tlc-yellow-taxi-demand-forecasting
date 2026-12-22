"""Common-support scores, paired daily uncertainty and an auditable error breakdown."""
import numpy as np
import pandas as pd
from phase3_data import CFG, ROOT, N, require, dump


def write(out, name, rows):
    pd.DataFrame(rows).to_csv(out/f"{name}.csv", index=False, float_format="%.10g")


def blocks(days, width):
    rng = np.random.default_rng(CFG["seed"])
    start = rng.integers(0, days, size=(CFG["bootstrap_reps"], (days+width-1)//width))
    return ((start[:, :, None]+np.arange(width)) % days).reshape(len(start), -1)[:, :days]


def evaluate(t, y, preds, train_means, plan, out, metrics):
    overall, groups, zones, days, hourly = [], [], [], [], []
    w = plan["winner"]
    chosen = preds[w]
    scores = {}
    vol = np.digitize(train_means, CFG["volume_boundaries"])
    tags = pd.read_csv(ROOT/"outputs/phase2/cluster_assignments.csv").sort_values("zone_id")
    require(np.array_equal(tags.zone_id, np.arange(1, N+1)), "Prior zone keys")
    cluster = tags.cluster.to_numpy()
    strata = [
        ("volume", vol, ["Quiet", "Medium", "Busy"], 1),
        ("local_hour", t.hour.to_numpy()//CFG["time_band_hours"],
         ["00-05", "06-11", "12-17", "18-23"], 0),
        ("day_type", (t.dayofweek.to_numpy() >= 5).astype(int), ["Weekday", "Weekend"], 0),
        ("jan_cluster", cluster+1, ["Inactive", "Evening", "Morning"], 1)
    ]
    n_days = len(t)//24
    for name, p in preds.items():
        overall.append(dict(model=name, **metrics(y, p)))
        for kind, code, labels, axis in strata:
            for i, label in enumerate(labels):
                sel = code == i
                idx = (sel, slice(None)) if axis == 0 else (slice(None), sel)
                groups.append(dict(model=name, dimension=kind, group=label,
                                   zones=int(sel.sum()) if axis else N, **metrics(y[idx], p[idx])))
        for j in range(N):
            zones.append(dict(model=name, zone_id=j+1, train_mean=train_means[j],
                              **metrics(y[:, j], p[:, j])))
        scores[name] = np.abs(p-y).reshape(n_days, 24, N).mean(axis=(1, 2))
        for d in range(n_days):
            idx = slice(d*24, (d+1)*24)
            days.append(dict(model=name, date=t[d*24].date(), **metrics(y[idx], p[idx])))
        for h in range(24):
            idx = t.hour == h
            hourly.append(dict(model=name, hour=h, **metrics(y[idx], p[idx])))
    for title, table in [("benchmark", overall), ("subgroups", groups), ("by_zone", zones),
                         ("by_day", days), ("by_hour", hourly)]:
        write(out, title, table)
    contrasts = [(w, m) for m in preds if m != w]
    paired = ("FullTree", "MatchedSlow" if "MatchedSlow" in preds else "SlowTree")
    if paired not in contrasts:
        contrasts.append(paired)
    pairs = []
    for width in [CFG["block_days"], 7]:
        idx = blocks(n_days, width)
        for a, b in contrasts:
            diff = scores[a]-scores[b]
            lo, hi = np.quantile(diff[idx].mean(axis=1), [.025, .975])
            pairs.append(dict(model=a, reference=b, block_days=width, delta_MAE=diff.mean(),
                              lower=lo, upper=hi, days_better=int((diff < 0).sum()),
                              total_days=n_days, paired_day_sd=diff.std(ddof=1)))
    write(out, "paired_intervals", pairs)

    # Order matters. Large errors are split by sign and whether the seasonal
    # estimate also missed by at least the prespecified threshold in that direction.
    threshold = CFG["large_error"]
    err = chosen-y
    base_err = preds["Seasonal"]-y
    labels = ["Under, both", "Under, model only", "Over, both", "Over, model only", "Below threshold"]
    category = np.select([(err <= -threshold) & (base_err <= -threshold), err <= -threshold,
                          (err >= threshold) & (base_err >= threshold), err >= threshold],
                         [0, 1, 2, 3], default=4)
    failures = []
    for k, label in enumerate(labels):
        sel = category == k
        failures.append(dict(category=label, cells=int(sel.sum()), share_cells=float(sel.mean()),
                             share_abs_error=float(abs(err[sel]).sum()/abs(err).sum()),
                             share_squared_error=float((err[sel]**2).sum()/(err**2).sum())))
    write(out, "error_types", failures)
    worst = np.argsort(-abs(err).ravel(), kind="stable")[:25]
    cases = []
    for rank, ix in enumerate(worst, 1):
        i, j = np.unravel_index(ix, err.shape)
        cases.append(dict(rank=rank, zone_id=j+1, hour=t[i], actual=y[i, j],
                          prediction=chosen[i, j], signed_error=err[i, j],
                          seasonal=preds["Seasonal"][i, j], previous=preds["LastHour"][i, j],
                          last_week=preds["LastWeek"][i, j], category=labels[category[i, j]]))
    write(out, "largest_errors", cases)
    print(pd.DataFrame(overall).to_string(index=False), flush=True)
