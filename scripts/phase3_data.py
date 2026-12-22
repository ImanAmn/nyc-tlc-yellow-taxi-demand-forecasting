"""Rebuild small zone-by-hour count files from the twelve public TLC Parquets."""
from pathlib import Path
import argparse
import calendar
import hashlib
import json
import os
import shutil
import time
import urllib.request

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/phase3"
CONFIG = ROOT / "configs/phase3.json"
CFG = json.loads(CONFIG.read_text(encoding="utf-8"))
BASE = "https://d37ci6vzurychx.cloudfront.net/trip-data/"
N = 263
START = pd.Timestamp("2024-01-01")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def dump(path, values):
    path.write_text(json.dumps(values, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def month_file(m):
    return CACHE / f"pickups_2024_{m:02}.npz"


def read_month(m):
    ledger = json.loads((CACHE / "sources.json").read_text())
    with np.load(month_file(m), allow_pickle=False) as z:
        a = z["counts"]
    check_month(a, m, ledger[f"{m:02}"])
    return a


def digest(a):
    return hashlib.sha256(a.astype("<i4", copy=False).tobytes()).hexdigest()


def check_month(a, m, info):
    shape = (calendar.monthrange(2024, m)[1] * 24, N)
    require(a.shape == shape and a.dtype.kind in "iu" and a.min() >= 0, "Invalid grid")
    require(info["count_sha256"] == digest(a), f"Incorrect counts for month {m}")
    require(a.sum() == info["accepted"] and info["rows"] ==
            info["invalid_time"] + info["zone_out_of_scope"] + info["accepted"],
            "Monthly conservation failed")
    if m == 1:
        expected = pd.read_parquet(ROOT / "outputs/phase2/zone_hour_panel.parquet",
                                   columns=["zone_id", "hour", "pickup_count"])
        table = expected.pivot(index="hour", columns="zone_id", values="pickup_count")
        require(table.index.equals(pd.date_range(START, periods=744, freq="h"))
                and np.array_equal(table.columns, np.arange(1, N+1))
                and np.array_equal(table, a), "January differs from Phase 2")


def aggregate(path, m):
    """Match each nominal month's pickup interval. Ignore other trip fields."""
    start = np.datetime64(f"2024-{m:02}-01T00", "h")
    hours = calendar.monthrange(2024, m)[1] * 24
    f = pq.ParquetFile(path)
    require(f.schema_arrow.field("tpep_pickup_datetime").type.tz is None, "Clock changed")
    counts = np.zeros(hours*N, dtype=np.int64)
    rows = other = outside = 0
    for b in f.iter_batches(batch_size=250000, columns=["tpep_pickup_datetime", "PULocationID"]):
        t = b.column(0).to_numpy(zero_copy_only=False).astype("datetime64[h]")
        z = b.column(1).to_numpy(zero_copy_only=False)
        valid = (t >= start) & (t < start + np.timedelta64(hours, "h"))
        inzone = (z >= 1) & (z <= N)
        take = valid & inzone
        rows += len(t)
        other += int((~valid).sum())
        outside += int((valid & ~inzone).sum())
        offsets = (t[take]-start).astype("int64")
        counts += np.bincount(offsets*N + z[take].astype("int64") - 1, minlength=hours*N)
    require(rows == f.metadata.num_rows and counts.max() < 2**31, "Count range or row error")
    a = counts.astype("<i4").reshape(hours, N)
    info = dict(url=BASE+path.name, bytes=path.stat().st_size, sha256=sha(path), rows=rows,
                invalid_time=other, zone_out_of_scope=outside, accepted=int(a.sum()),
                count_sha256=digest(a))
    check_month(a, m, info)
    return a, info


def fetch(path, expected):
    temp = path.with_suffix(".parquet.part")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(BASE+path.name, timeout=150) as r, open(temp, "wb") as w:
                shutil.copyfileobj(r, w)
            require(sha(temp) == expected, "Source mismatch. Do not mix release versions.")
            os.replace(temp, path)
            return
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def rebuild(raw_dir):
    raw_dir.mkdir(parents=True, exist_ok=True)
    ledger = json.loads((CACHE / "sources.json").read_text())
    for m in range(1, 13):
        info = ledger[f"{m:02}"]
        path = raw_dir / info["url"].split("/")[-1]
        if not path.exists():
            fetch(path, info["sha256"])
        require(sha(path) == info["sha256"], f"Check supplied file {path}")
        a, actual = aggregate(path, m)
        require(actual == info, f"Source audit failed for {path.name}")
        np.savez_compressed(month_file(m), counts=a)
        print(path.name, "validated", actual["accepted"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw-dir", type=Path, default=ROOT / "data/raw")
    rebuild(p.parse_args().raw_dir)
