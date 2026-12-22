"""Time-major panel. A row is the next interval, all observations precede it."""
import numpy as np
import pandas as pd

from phase3_data import CFG, START, N, require

CAL = ["hour_sin", "hour_cos", "weekday_sin", "weekday_cos", "weekend", "month"]
SLOW = CAL + ["weekly_mean"]
RECENT = ["lag_1h", "lag_24h", "lag_168h", "mean_24h", "std_24h",
          "mean_168h", "std_168h", "zone_mean", "previous_slot_mean"]
FULL = SLOW + RECENT


def clock(length):
    return pd.date_range(START, periods=length, freq="h")


def regular_hours(t):
    return ~t.isin(pd.to_datetime(CFG["unusable_hours"]))


def past_sum(x, width=None):
    """Exclusive prefix sums for one or many locations."""
    h = np.zeros_like(x, dtype=np.float64)
    h[1:] = np.cumsum(x[:-1], axis=0, dtype=np.float64)
    if width:
        h[width:] = h[width:] - h[:-width]
    return h


def divide(num, den, default):
    return np.divide(num, den, out=np.broadcast_to(default, num.shape).astype(float).copy(),
                     where=den > 0)


def make_features(y):
    """Exclude the two clock-change bins from every historical statistic."""
    t = clock(len(y))
    ok = regular_hours(t)
    v = np.where(ok[:, None], y, 0).astype(np.float64)
    n = ok.astype(float)[:, None]
    avg = divide(past_sum(v), past_sum(n), 0)
    seasonal = np.empty_like(avg)
    for slot in range(168):  # Jan 1 is Monday. Every slot repeats weekly.
        s = slice(slot, None, 168)
        seasonal[s] = divide(past_sum(v[s]), past_sum(n[s]), avg[s])
    d = {"weekly_mean": seasonal, "zone_mean": avg}
    for hours in (1, 24, 168):
        lag = seasonal.copy()
        lag[hours:] = np.where(ok[:-hours, None], v[:-hours], seasonal[hours:])
        d[f"lag_{hours}h"] = lag
        if hours == 1:
            prev = seasonal.copy()
            prev[1:] = np.where(ok[:-1, None], seasonal[:-1], seasonal[1:])
            d["previous_slot_mean"] = prev
        else:
            den = past_sum(n, hours)
            mu = divide(past_sum(v, hours), den, 0)
            ss = past_sum(v*v, hours) - den*mu**2
            d[f"mean_{hours}h"] = mu
            d[f"std_{hours}h"] = np.sqrt(np.maximum(0, divide(ss, den-1, 0)))
    for key, arr, cycle in (("hour", t.hour, 24), ("weekday", t.dayofweek, 7)):
        for fun in (np.sin, np.cos):
            d[key + "_" + fun.__name__] = fun(2*np.pi*arr.to_numpy()/cycle)[:, None]
    d["weekend"] = (t.dayofweek.to_numpy() >= 5)[:, None]
    d["month"] = t.month.to_numpy()[:, None]
    return {k: np.broadcast_to(a, y.shape).astype("float32") for k, a in d.items()}


def split_masks(t):
    valid = regular_hours(t)
    boundaries = [pd.Timestamp(CFG[x]) for x in
                  ("train_begin", "validation_begin", "test_begin", "end_exclusive")]
    return [valid & (t >= a) & (t < b) for a, b in zip(boundaries, boundaries[1:])]


def matrix(features, keys, mask):
    x = np.empty((int(mask.sum())*N, len(keys)), dtype=np.float32, order="F")
    for j, k in enumerate(keys):
        x[:, j] = features[k][mask].ravel()
    require(np.isfinite(x).all(), "Nonfinite inputs")
    return x
