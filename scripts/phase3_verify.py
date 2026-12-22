"""Cross-check the archived scores, time alignment, raw aggregates and report."""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd
from sklearn.metrics import (mean_absolute_error, r2_score, root_mean_squared_error,
                             root_mean_squared_log_error)

from phase3_data import ROOT, CACHE, CFG, CONFIG, N, START, digest, dump, read_month, require, sha
from phase3_features import FULL, make_features, clock, split_masks, regular_hours, matrix


def validate(out, raw=None, local=None, pdf=None):
    checks = []

    def check(message, ok):
        require(bool(ok), message)
        checks.append(message)

    def read(name):
        return pd.read_csv(out / f"{name}.csv")

    all_months = [read_month(m) for m in range(1, 13)]
    y = np.vstack(all_months)
    ledger = json.loads((CACHE / "sources.json").read_text())
    check("Twelve keyed count matrices, digests, conservation, every January cell vs Phase 2",
          len(ledger) == 12 and y.shape == (8784, 263) and y.sum() == 41023101)
    if raw is not None:
        for i, a in enumerate(all_months, 1):
            info = ledger[f"{i:02}"]
            path = raw / info["url"].split("/")[-1]
            check(f"Source bytes and hash, month {i}", path.stat().st_size == info["bytes"]
                  and sha(path) == info["sha256"])
            df = pd.read_parquet(path, columns=["tpep_pickup_datetime", "PULocationID"])
            tm = df.tpep_pickup_datetime
            begin = pd.Timestamp(2024, i, 1)
            hours = pd.date_range(begin, periods=len(a), freq="h")
            take = tm.between(begin, begin + pd.offsets.MonthBegin(), inclusive="left")
            take &= df.PULocationID.between(1, 263)
            h = tm[take].dt.floor("h")
            rebuilt = df.loc[take].groupby([h, "PULocationID"]).size().unstack()
            rebuilt = rebuilt.reindex(index=hours, columns=range(1, 264)).fillna(0)
            check(f"Independent pandas regrouping of all cells, month {i}",
                  np.array_equal(a, rebuilt.to_numpy()) and len(df) == info["rows"])
            del df, rebuilt, h, tm
    t = clock(len(y))
    train, val, test = split_masks(t)
    check("Chronological, disjoint, complete regular hours after warm-up",
          (int(train.sum()), int(val.sum()), int(test.sum())) == (7151, 719, 744)
          and t[train][-1] < t[val][0] and t[val][-1] < t[test][0]
          and np.array_equal(train | val | test, regular_hours(t) & (t >= t[168])))
    check("NY clock anomalies match schedule",
          np.array_equal(~regular_hours(t),
                         t.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").isna()))
    x = make_features(y)
    ok = regular_hours(t)
    # Independent reference, direct slicing instead of prefix sums.
    probes = [168, 169, 200, 744, 7319, 7320, 8039, 8040, 8041, 8783]
    for h in np.flatnonzero(~ok):
        probes.extend([h+1, h+24, h+168, h+169])
    for h in probes:
        prev = np.arange(h-168, -1, -168)
        prev = prev[ok[prev]]
        past = y[:h][ok[:h]]
        season = y[prev].mean(0) if len(prev) else past.mean(0)
        valid = np.allclose(x["weekly_mean"][h], season)
        valid &= np.allclose(x["zone_mean"][h], past.mean(0))
        for k in (1, 24, 168):
            expected = y[h-k] if ok[h-k] else season
            valid &= np.allclose(x[f"lag_{k}h"][h], expected)
        for k in (24, 168):
            part = y[h-k:h][ok[h-k:h]]
            valid &= np.allclose(x[f"mean_{k}h"][h], part.mean(0))
            valid &= np.allclose(x[f"std_{k}h"][h], part.std(0, ddof=1))
        check(f"Independent seasonal, zone, lag and rolling features at {t[h]}", valid)
    check("Feature allowlist and finite values", set(x) == set(FULL)
          and all(np.isfinite(v).all() for v in x.values()))
    for h in [7320, 8040, 8235]:
        sample = y[:, [0, 131, 185]].copy()
        sample[h:, 1] += 500
        changed = make_features(sample)
        check(f"Same-hour/future perturbation at {t[h]} leaves all earlier and current inputs fixed",
              all(np.array_equal(changed[k][:h+1, 1], x[k][:h+1, 131]) for k in FULL))
        check(f"Positive control and zone isolation at {t[h]}",
              changed["lag_1h"][h+1, 1] == x["lag_1h"][h+1, 131] + 500 and
              all(np.array_equal(changed[k][:, 2], x[k][:, 185]) for k in FULL))
    plan = json.loads((out/"selection.json").read_text())
    grid = read("validation_grid")
    first = grid[grid.family != "SlowRidge"].sort_values(["MAE", "RMSE", "candidate"])
    check("Nine selection candidates, one validation follow-up, frozen winner",
          len(grid) == 10 and len(first) == 9 and first.iloc[0].family == plan["winner"]
          and first.iloc[0].selected and grid.selected.sum() == 1
          and (grid.n == val.sum()*N).all())
    check("Configuration, development history and validation ledger match selection",
          sha(CONFIG) == plan["config_sha256"] and digest(y[~test]) == plan["history_sha256"]
          and sha(out/"validation_grid.csv") == plan["validation_sha256"])
    ridge = json.loads((out/"ridge.json").read_text())
    check("Ridge mean and scale match training data only",
          all(np.isclose(x[k][train].mean(dtype=float), m) and
              np.isclose(x[k][train].std(dtype=float), s) for k, m, s in
              zip(FULL, ridge["train_means"], ridge["train_scales"])))
    b = read("benchmark").set_index("model")
    check("All seven forecasts scored on identical December support",
          len(b) == 7 and (b.n == 744*N).all() and (b.observed == y[test].sum()).all())
    for name in ["by_zone", "by_day", "by_hour", "subgroups"]:
        table = read(name)
        for cols, part in table.groupby(["model", "dimension"] if name=="subgroups" else ["model"]):
            line = b.loc[cols[0]]
            require(part.n.sum() == line.n and np.isclose(np.average(part.MAE, weights=part.n), line.MAE)
                    and np.isclose(np.average(part.RMSE**2, weights=part.n), line.RMSE**2)
                    and part.observed.sum() == line.observed, name)
        check(f"{name} totals and weighted errors match benchmark", len(table) > 0)
    cases = read("largest_errors")
    types = read("error_types")
    check("Taxonomy partitions support and error mass", types.cells.sum() == y[test].size
          and np.allclose(types.filter(like="share_").sum(), 1))
    check("Worst cases ranked, distinct and aligned to source",
          cases.signed_error.abs().is_monotonic_decreasing
          and not cases.duplicated(["zone_id", "hour"]).any()
          and np.array_equal(y[t.get_indexer(pd.to_datetime(cases.hour)), cases.zone_id-1], cases.actual))
    by_day = read("by_day").pivot(index="date", columns="model", values="MAE")
    ci = read("paired_intervals")
    for row in ci.itertuples():
        d = by_day[row.model] - by_day[row.reference]
        require(np.isclose(d.mean(), row.delta_MAE) and (d < 0).sum() == row.days_better
                and row.lower <= row.upper, "Day agreement")
    check("Paired changes and day wins agree with daily scores", set(ci.block_days) == {3, 7})
    if local is not None:
        with np.load(local, allow_pickle=False) as pred:
            check("Prediction targets match the cached holdout", np.array_equal(pred["y"], y[test]))
            A = matrix(x, FULL, test).astype(float)
            direct = (A-ridge["train_means"])/ridge["train_scales"]
            estimate = np.maximum(0, direct @ ridge["standardized_weights"] + ridge["intercept"])
            check("Ridge predictions reconstructed from saved parameters", np.allclose(estimate, pred["Ridge"].ravel()))
            for model, line in b.iterrows():
                target, p = y[test].ravel().astype(float), pred[model].ravel().astype(float)
                check(f"Independent sklearn metrics and bias for {model}",
                      np.allclose([mean_absolute_error(target, p), root_mean_squared_error(target, p),
                                   root_mean_squared_log_error(target, p), r2_score(target, p),
                                   (p-target).mean()], [line.MAE, line.RMSE, line.RMSLE, line.R2, line.bias]))
            err = abs(pred[plan["winner"]]-y[test])
            check("Top 25 errors and large-error threshold agree with full output",
                  np.allclose(np.sort(err.ravel())[-25:][::-1], abs(cases.signed_error))
                  and (err >= CFG["large_error"]).sum() == types.cells.iloc[:4].sum())
    if pdf is not None:
        from pypdf import PdfReader
        doc = PdfReader(pdf)
        text = " ".join(page.extract_text() for page in doc.pages)
        check("Report contains benchmark numbers and required analysis",
              all(f"{m:.3f}" in text for m in b.MAE) and
              all(term in text for term in ["November", "RMSLE", "bootstrap", "December", "Ridge", "MAE"]))
    return {"status": "PASS", "count": len(checks), "checks": checks,
            "raw_recount": raw is not None, "prediction_checks": local is not None,
            "pdf_checked": pdf is not None}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT / "outputs/phase3")
    p.add_argument("--raw-dir", type=Path)
    p.add_argument("--predictions", type=Path)
    p.add_argument("--pdf", type=Path)
    p.add_argument("--save", type=Path)
    a = p.parse_args()
    result = validate(a.out, a.raw_dir, a.predictions, a.pdf)
    if a.save:
        dump(a.save, result)
    print("PASS", result["count"], "checks")
