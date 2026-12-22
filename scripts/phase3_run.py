"""Select using November, persist a frozen plan, then open December once."""
import os
for name, val in (("OPENBLAS_NUM_THREADS", "1"), ("MKL_NUM_THREADS", "1"),
                  ("OMP_NUM_THREADS", "4")):
    os.environ[name] = val
import argparse
import gc
import importlib.metadata
import json
from pathlib import Path
import platform
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from phase3_data import (CFG, CONFIG, N, ROOT, digest, dump, read_month,
                         require, sha)
from phase3_features import FULL, SLOW, clock, make_features, matrix, split_masks

OUT = ROOT / "outputs/phase3"
SIMPLE = {"Seasonal": "weekly_mean", "LastWeek": "lag_168h", "LastHour": "lag_1h"}


def metrics(y, pred):
    y = np.asarray(y, dtype=float)
    p = np.asarray(pred, dtype=float)
    require(np.isfinite(p).all() and (p >= 0).all() and p.shape == y.shape, "Predictions")
    err = p-y
    denom = np.sum((y-y.mean())**2)
    return dict(n=y.size, observed=int(y.sum()), predicted=float(p.sum()),
                MAE=float(np.abs(err).mean()), RMSE=float(np.sqrt(np.mean(err**2))),
                RMSLE=float(np.sqrt(np.mean((np.log1p(p)-np.log1p(y))**2))),
                R2=float(1-(err**2).sum()/denom) if denom else None,
                bias=float(err.mean()),
                volume_bias_pct=float(100*err.sum()/y.sum()) if y.sum() else None)


def simple(X, mask):
    return {name: X[col][mask].ravel().astype(float) for name, col in SIMPLE.items()}


def model_grid(family):
    if family == "Ridge":
        for alpha in CFG["ridge_alpha"]:
            yield f"Ridge-{alpha}", make_pipeline(StandardScaler(), Ridge(alpha=alpha, solver="cholesky"))
    else:
        for leaves in CFG["boost_leaves"]:
            yield f"{family}-{leaves}", HistGradientBoostingRegressor(
                max_leaf_nodes=leaves, random_state=CFG["seed"], **CFG["boost_fixed"])


def rank(row):
    return row["MAE"], row["RMSE"], row["candidate"]


def select(out):
    """Only Jan-Nov are passed into this function. No random validation split."""
    y = np.concatenate([read_month(m) for m in range(1, 12)])
    t = clock(len(y))
    train, val, test = split_masks(t)
    require(not test.any() and str(t[-1]) == "2024-11-30 23:00:00", "Development split")
    require(t[train][-1] < t[val][0] and train.sum() == 7151 and val.sum() == 719,
            "Unexpected split boundary")
    x = make_features(y)
    truth, target = y[val].ravel(), y[train].ravel().astype(float)
    require(truth.size == 719*N, "Validation coverage")
    results = []
    winners, fitted = {}, {}
    for family, p in simple(x, val).items():
        results.append(dict(family=family, candidate=family, **metrics(truth, p)))
        winners[family] = family
    for family in ("Ridge", "SlowTree", "FullTree"):
        keys = SLOW if family == "SlowTree" else FULL
        A, B = matrix(x, keys, train), matrix(x, keys, val)
        if family == "Ridge":
            A, B = A.astype(float), B.astype(float)
        for key, model in model_grid(family):
            print("Fitting", key, flush=True)
            model.fit(A, target)
            if family == "Ridge":
                require(np.allclose(model[0].mean_, A.mean(0)), "Scaler must fit training only")
            pred = np.maximum(0, model.predict(B))
            results.append(dict(family=family, candidate=key, **metrics(truth, pred)))
            fitted[key] = model
            print("Validation", key, results[-1]["MAE"], flush=True)
        winners[family] = min((r for r in results if r["family"] == family), key=rank)["candidate"]
        del A, B
    best = min(results, key=rank)
    matched = winners["FullTree"].replace("FullTree", "SlowTree")
    for r in results:
        r["family_winner"] = winners[r["family"]] == r["candidate"]
        r["selected"] = best["candidate"] == r["candidate"]
    # Extra matched control prompted by November only. The winner stays frozen.
    chosen_alpha = fitted[winners["Ridge"]][1].alpha
    ctrl = make_pipeline(StandardScaler(), Ridge(alpha=chosen_alpha, solver="cholesky"))
    ctrl.fit(matrix(x, SLOW, train).astype(float), target)
    fitted["SlowRidge"] = ctrl
    pred = np.maximum(0, ctrl.predict(matrix(x, SLOW, val).astype(float)))
    results.append(dict(family="SlowRidge", candidate="SlowRidge", family_winner=False,
                        selected=False, **metrics(truth, pred)))
    m = fitted[winners["Ridge"]]
    dump(out/"ridge.json", dict(features=FULL, alpha=chosen_alpha,
         intercept=float(m[1].intercept_), standardized_weights=m[1].coef_.tolist(),
         train_means=m[0].mean_.tolist(), train_scales=m[0].scale_.tolist()))
    frame = pd.DataFrame(results)
    frame.to_csv(out/"validation_grid.csv", index=False, float_format="%.10g")
    plan = dict(primary=CFG["primary"], winner=best["family"], candidates=winners,
                matched_control=matched, features={"slow": SLOW, "full": FULL},
                train_rows=int(train.sum()*N), validation_rows=int(val.sum()*N),
                history_sha256=digest(y), config_sha256=sha(CONFIG),
                validation_sha256=sha(out/"validation_grid.csv"),
                train_end=str(t[train][-1]), validation_end=str(t[val][-1]))
    dump(out/"selection.json", plan)
    print("LOCKED development selection", best["candidate"], "before loading December", flush=True)
    return plan, fitted, y, y[train].mean(axis=0)


def score_frozen(plan, fitted, history, means, out, save_local=False):
    require(json.loads((out/"selection.json").read_text()) == plan, "Selection changed")
    dec = read_month(12)
    y = np.vstack((history, dec))
    t = clock(len(y))
    _, _, test = split_masks(t)
    require(test.sum() == 744 and y.shape == (8784, N), "Final split")
    # Vectorization is equivalent to revealing one completed interval at a time.
    x = make_features(y)
    predictions = simple(x, test)
    choices = dict(plan["candidates"], SlowRidge="SlowRidge")
    if plan["matched_control"] != choices["SlowTree"]:
        choices["MatchedSlow"] = plan["matched_control"]
    for name, key in choices.items():
        if name in SIMPLE:
            continue
        z = matrix(x, SLOW if "Slow" in key else FULL, test)
        if name in ("Ridge", "SlowRidge"):
            z = z.astype(float)
        predictions[name] = np.maximum(0, fitted[key].predict(z))
    p = {k: z.reshape(dec.shape) for k, z in predictions.items()}
    del x
    if save_local:
        local = ROOT / "phase3-local"
        local.mkdir(exist_ok=True)
        np.savez_compressed(local/"december.npz", y=dec, **p)
    from phase3_evaluate import evaluate
    evaluate(t[test], dec, p, means, plan, out, metrics)
    require(json.loads((out/"selection.json").read_text()) == plan, "Post-test selection changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--save-local", action="store_true", help="Save local aggregate predictions for auditing")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    tic = time.monotonic()
    with threadpool_limits(limits=1, user_api="blas"), threadpool_limits(limits=CFG["threads"], user_api="openmp"):
        plan, models, history, means = select(args.out)
        gc.collect()
        score_frozen(plan, models, history, means, args.out, args.save_local)
    env = {pkg: importlib.metadata.version(pkg) for pkg in
           ("numpy", "pandas", "pyarrow", "scipy", "scikit-learn", "matplotlib", "reportlab", "threadpoolctl")}
    dump(args.out/"environment.json", {"python": platform.python_version(), **env})
    print("Finished in", round(time.monotonic()-tic, 1), "seconds")


if __name__ == "__main__":
    main()
