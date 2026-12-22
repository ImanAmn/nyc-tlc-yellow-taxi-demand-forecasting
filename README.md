# NYC TLC Yellow Taxi | Next-hour pickup forecasts

**Phase 3 · Predictive modeling and experimental design**

[Benchmark report](reports/phase3.pdf) · [Test scores](outputs/phase3/benchmark.csv) · [November search](outputs/phase3/validation_grid.csv) · [Evaluation protocol](configs/phase3.json) · [Verification](outputs/phase3/verification.json)

For each of 263 zones, how many submitted Yellow Taxi pickups will occur during the next hour? This repository follows the split proposed in the original [project card](PROJECT_CARD.md). Phases 1 and 2 use January 2024. Phase 3 extends the same counting rule to all twelve official monthly files.

### Main result

November selected Ridge with alpha 10. December MAE dropped from 5.572 for the expanding weekly average to 3.489 for Ridge, a 37.4% reduction. All 53 busy zones improved but only 11 of 158 quiet zones did. Full boosting scored 3.529 MAE and had a lower RMSLE. The paired interval for the Ridge versus boosting MAE difference included zero. See [subgroups](outputs/phase3/subgroups.csv) and [paired differences](outputs/phase3/paired_intervals.csv).

![December daily mean absolute error](figures/phase3/daily_mae.png)

### Run Phase 3 offline

Use 64-bit Python 3.12 from the repository root. Once requirements are installed the benchmark needs no network. The repository includes twelve small count matrices. No raw trips or executable model files are required.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/phase3_run.py --save-local
python scripts/build_phase3_report.py
python scripts/phase3_verify.py --predictions phase3-local/december.npz --pdf reports/phase3.pdf
```

The optional flag writes an ignored local prediction file for an independent metric check. Without it omit the predictions argument in the last command. For a quick audit of delivered results without fitting anything, run the following command after installing requirements.

```bash
python scripts/phase3_verify.py --pdf reports/phase3.pdf
```

### Recreate counts from official trip records

The raw route uses approximately 693 MB of downloaded files. Put any existing original TLC files under `data/raw/`. Missing months are fetched from the URLs in [the source ledger](data/phase3/sources.json). SHA-256 and count checks stop a silent source substitution. To regenerate all published evidence use these commands.

```bash
python scripts/phase3_data.py --raw-dir data/raw
python scripts/phase3_run.py --save-local
python scripts/build_phase3_report.py
python scripts/phase3_verify.py --raw-dir data/raw --predictions phase3-local/december.npz --pdf reports/phase3.pdf --save outputs/phase3/verification.json
```

Source [NYC TLC trip record data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). Each matrix stores one row per nominal local clock hour and one column per pickup ID in ascending order 1 through 263. A zero is an absence of recorded pickups. Official files are retrospective. Operational availability of the prior hour is an explicit assumption. All raw files remain outside version control.

### How to read the experiment

- The first week supplies history. Training targets run from January 8 through October 31. November selects settings. December evaluates frozen candidates. We exclude two ambiguous or skipped local clock bins from fitting, scoring and history.
- The weekly mean is the registered baseline. LastWeek and LastHour use individual prior counts. SlowTree and SlowRidge use a calendar and historical weekly mean. FullTree and Ridge add within-zone lags, shifted summaries and historical context. The matched Ridge control was added after the November comparison and before opening December.
- Each forecast uses all available completed hours, including earlier observations in the same evaluation month. Training-only model parameters stay fixed. All test rows use the same seven methods. R-squared is blank for constant targets and percentage volume bias is blank for zero totals.
- The [selection record](outputs/phase3/selection.json) identifies the candidate, training and validation sizes, features and hashes. [Ridge parameters](outputs/phase3/ridge.json) permit reconstruction from standardized inputs. [Environment](outputs/phase3/environment.json) records the release runtime. Report prose interprets this specific run. Revisit it if data or specifications change.
- [By zone](outputs/phase3/by_zone.csv), [by hour](outputs/phase3/by_hour.csv) and [by day](outputs/phase3/by_day.csv) give local scores. [Large errors](outputs/phase3/largest_errors.csv) and [error taxonomy](outputs/phase3/error_types.csv) give failure examples and their contributions. See the [requirements map](PHASE3_CHECKLIST.md) and [AI disclosure](AI_USAGE.md).

---

## Earlier work | Phases 1 and 2

This repository audits January 2024 NYC TLC Yellow Taxi trip records and defines an hour-ahead zone-demand forecasting project.

## Reproduce

Run the following commands from the project root. The recorded analysis environment is listed in `outputs/package_versions.txt` (Python 3.12.14).

```bash
python -m pip install -r requirements.txt
python scripts/acquire_data.py
python scripts/phase1_eda.py --input data/yellow_tripdata_2024-01.parquet
python scripts/build_phase1_report.py
```

The acquisition file is official TLC monthly Parquet data (49,961,641 bytes) and is excluded from the ZIP. Seed `20261108` selects a 50,000-row diagnostic trip-variable sample. Quality rules use raw rows; demand counts intentionally use January pickups with PULocationID 1-263 and do not filter on fares, duration or speed. Codes 264 (Unknown/N/A) and 265 (Outside of NYC) are recognized special TLC codes, outside this chosen study population rather than automatically corrupt. Join a TLC zone lookup by `PULocationID` or `DOLocationID` to its `LocationID`; the 1-263 range includes Newark Airport. Dropoff counts use all January pickup records with DOLocationID 1-263, regardless of pickup-zone validity. Calculated speed is defined only for finite, nonnegative distance and finite, strictly positive duration; the numeric speed summary reports its valid denominator. Capture the execution log with `python scripts/phase1_eda.py --input data/yellow_tripdata_2024-01.parquet > outputs/run_log.txt 2>&1`.

To rebuild only the PDF from the supplied validated outputs and figures, run `python scripts/build_phase1_report.py`. This does not download data or rerun the EDA.

## Outputs

- `reports/phase1.pdf`: rendered Phase 1 report.
- `outputs/audit_summary.json`, CSV tables, and `figures/`: generated evidence.
- `PROJECT_CARD.md`: project registration details.
- `AI_USAGE.md`: transparent tool-use record.
- `PHASE1_EXECUTION_CHECKLIST.md`: requirement-level evidence and remaining verification limits.

## Sources and licensing/access notes

- TLC Trip Record Data: <https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page>
- TLC Yellow Taxi Data Dictionary: <https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf>
- The TLC page states records are submitted by authorized technology providers and TLC does not guarantee accuracy/completeness. Use is subject to the source's terms; no claim of a separate open-data license is made here.

## Scope limitation

This Phase 1 uses only January 2024. The proposed Jan-Oct/Nov/Dec temporal split cannot be run yet. No model was trained.

## Phase 2: preparation and unsupervised patterns

Phase 2 extends the same repository and preserves every Phase 1 scientific file, including both PDFs and the pinned `phase-1` tag. No predictive model is trained. The original Phase 1 instructions above still reproduce Phase 1 only; use the separate commands below for Phase 2.

Use 64-bit CPython 3.12 from the repository root. Install dependencies and obtain **only** the original January file if you do not already have a verified copy:

```bash
python -m pip install -r requirements.txt
curl --fail --location --retry 2 --connect-timeout 25 --max-time 240 --output data/yellow_tripdata_2024-01.parquet.part https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet
python scripts/phase2_verify_data.py --input data/yellow_tripdata_2024-01.parquet.part --promote-to data/yellow_tripdata_2024-01.parquet
python scripts/phase2_run.py --input data/yellow_tripdata_2024-01.parquet --config configs/phase2.json
```

Skip download/promotion when the existing file passes `python scripts/phase2_verify_data.py --input data/yellow_tripdata_2024-01.parquet`. A `.part` file is promoted only after the pinned SHA-256, size, markers, metadata and regression counts pass. Keep truncated originals outside the repository for diagnosis. Raw data is never packaged or tracked. Exact tested versions and commands are in `outputs/phase2/environment.txt` and `outputs/phase2/run_log.txt`. On Windows PowerShell, use curl.exe for the download command. Use a virtual environment outside the delivery tree, or the ignored .venv directory.

New files are namespaced: `configs/phase2.json`, `scripts/phase2_*.py`, `scripts/build_phase2_report.py`, `outputs/phase2/`, `figures/phase2/`, `reports/phase2.pdf`, `PHASE2_EXECUTION_CHECKLIST.md`. The panel Parquet in outputs is a small **derived aggregate**, not the large raw trip file. `feature_inventory.csv` describes every column and its availability; warm-up lags/rolling features retain NaN and missing flags. Recorded zero demand is not verified true zero demand.

The fit window is January 1-21; January 22-31 is only a later descriptive comparison, never used for parameter/scaler/PCA selection and never called the final forecasting test. Cluster labels are retrospective and cannot be used as earlier-hour forecast inputs. Month is constant. Reporting delays and completeness are unobserved. The reviewed selection rule requires group support of at least 2% of fit-active zones. The unrestricted fit and a separate high-volume refit are documented in the report and audit.

`outputs/phase2/change_manifest.csv` distinguishes ADDED/MODIFIED/UNCHANGED; no tracked Phase 1 file is deleted. Shared changes are limited to this README, requirements and an appended Phase 2 AI disclosure. `PHASE2_PLAN.md` preserves the historical Step 1 plan, including the then-blocked data state; recovery is documented in `data_provenance.json` and `recovery_record.json`.

## Reviewed release

See PHASE2_INDEPENDENT_AUDIT.md for the original and reviewed scores and the official requirements matrix. PHASE2_FINAL_CHANGELOG.md describes changes relative to the candidate. The release manifest uses canonical Phase 1 Git blob hashes. A standalone ZIP uses configs/phase1_baseline.json to verify the preserved files without requiring Git history.

After the pipeline, the independent raw-to-output checks can also be rerun:

```bash
python scripts/phase2_crosscheck.py --input data/yellow_tripdata_2024-01.parquet
```

Use phase2_reviewed_upload_changes.zip to update the existing Git checkout. See GITHUB_PHASE2_UPLOAD_GUIDE.md for the exact commands and tag checks. The full ZIP includes both phases, all reviewed deliverables and the audit.
