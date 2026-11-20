# Independent Phase 2 review | NYC TLC Yellow Taxi

**Verdict: SUBMIT WITH RESERVATIONS. Original 83/100. Reviewed 95/100.** The reviewed archive is ready for local reproduction and publication. The required remote tag was absent at the read-only check. The analysis describes recorded activity. Weak separation limits claims about durable zone types. These are estimates against the requested rubric; the course awards Phase 2 1.25 course points and determines its own grade.

## Scope and identity

The governing source was the supplied 20-page Persian course PDF, Section 6, printed pages 8–10, with shared rules in Sections 11–15. Page 10 starts Phase 3 after the Phase 2 deliverables. Forecast training, metrics for trained models and an annual split are outside this review. The final-project video, oral defense and CW delivery rules are separate from this Phase 2 computation. No incremental input ZIP was supplied.

- Specification SHA-256: `46e3acf2be95d2475cc602c2dd60ddaae881598f6eaafd6c20a9a1a3f681e438`.
- Submitted ZIP SHA-256: `6e5f45e0a58b42b7c721851cc05124abd15d2877ab6dbce75904d7ba22e74ac3`.
- [Canonical repository](https://github.com/ImanAmn/nyc-tlc-yellow-taxi-demand-forecasting), [Phase 1 commit](https://github.com/ImanAmn/nyc-tlc-yellow-taxi-demand-forecasting/commit/90535cf2eb98a6b9a9ffd825948bc7471ede4ebe). Both remote HEAD and phase-1 resolved to that commit during review. Git blob comparison covered all 30 baseline paths. Only README.md, requirements.txt and AI_USAGE.md changed in either package.
- [Official January input](https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet), 49,961,641 bytes. Independent download SHA-256: `c4d59da7bbc8abaeeeb1727947ee93d9891a71acb42854bd80db1571b2030510`. The archive contains the aggregate panel. The source Parquet is excluded.

## Requirements matrix

Paths below are repository-relative. CSV and JSON names without a directory are under `outputs/phase2/`. Report pages refer to `reports/phase2.pdf`. PASS refers to the demonstrated scope of the row. The final tag has a separate row because the remote read was conclusive.

| Ref / requirement | Original | Reviewed | Evidence and test |
|---|---|---|---|
| p8 rerunnable preprocessing chain | PARTIAL | PASS | `scripts/phase2_run.py`, run_log.txt. Original standalone validation failed on Git history. Corrected extraction ran all gates. |
| p8 cleaning and type conversion | PASS | PASS | `scripts/phase2_prepare.py`, PDF p1. Typed Parquet timestamp/zone, local-hour binning, integer indicators, bounds, no fare-based exclusion. Independent integer-bin reconstruction matches every cell. |
| p8 missing values by type and mechanism | PASS | PASS | PDF pp1–2, inventory and preparation_validation.json. Missing history is structural; raw passenger/payment fields are irrelevant to counts. File absence cannot establish true zero. |
| p8 domain features and advance rationale | PASS | PASS | PROJECT_CARD.md, PDF p2, feature_inventory.csv. Daily and same-week lags, variation, historical zone level, calendar and explicit availability. Fit-window review decision about k is retrospective and disclosed. |
| p8 appropriate scaling | PASS | PASS | profile_scaler.csv and unsupervised_transforms.npz. Raw-derived 48-column fitting means and population SD independently match. |
| p8 reduction or representation and purpose | PASS | PASS | pca_variance.csv, pca_loadings.csv, pca_coordinates.csv, PDF p3. Raw-cube SVD confirms minimal dimension for 90% variance. |
| p8 real unsupervised pattern discovery | PASS | PASS | Cluster assignments recompute by Euclidean nearest centroid in retained PCA space. |
| p8 defensible parameter choice | PARTIAL | PASS | k_selection.csv and volume_sensitivity.csv. Original unrestricted maximum isolated extremely sparse profiles. Review labels its fit-only support criterion exploratory and retains all candidates. |
| p8 stability | PASS | PASS | seed_cluster_labels.csv, stability.csv, cluster_assignments.csv. Ten pairwise ARIs from five seeds, independent contingency-count ARI and fixed-transform time comparison. Review also refits above 99 pickups. |
| p8 distinctive patterns and research question | PARTIAL | PASS | cluster_interpretation.csv, PDF p4. Peaks, group supports and curves motivate future zone-level error comparisons. Improvement in forecast accuracy has not been measured. |
| p8 TLC hour, weekday and month | PASS | PASS | Independent calendar check across 195,672 rows. January month is constant. |
| p8 TLC cyclic versus simple clock representation where useful | PARTIAL | PASS | PDF p2 contrasts raw jumps and equal chord lengths at hour/day wraparounds. Verified sine/cosine values in panel. |
| p8 TLC spatial features | PASS | PASS | Categorical pickup-zone key and shifted within-zone mean. Zone is the unit. Origin/destination pairs and geographic distances are alternatives in the specification. |
| p8 TLC cluster trips, zones or times by meaningful patterns | PASS | PASS | Weekday/weekend hourly demand shape per zone. No-activity profiles carry an explicit status. Fit volume retained separately. |
| p8 TLC name and interpret groups | PARTIAL | PASS | cluster_interpretation.csv, cluster_hour_profiles.csv and Figure 3. Peak-based names have membership and fit-volume context. Tiny original groups had little supporting evidence. |
| p9 TLC unusual time, fare, speed or demand | PASS | PASS | anomaly_candidates.csv, trip_anomaly_summary.csv and grouped trip_anomaly_candidates.csv, PDF p5. Recomputed rank scores, both lags and all five raw counts. |
| p9 TLC distinguish data error from possible activity | PASS | PASS | PDF p5. Nonpositive duration invalidates speed, refunds are plausible, large departures could be real or a reporting issue. External events unconfirmed. |
| p10 report | PASS | PASS | Six-page generated PDF; inspected rasterized pages of both versions. |
| p10 preprocessing code or pipeline | PASS | PASS | `scripts/phase2_prepare.py`, `configs/phase2.json`, README.md. Tested entry point and report generator. |
| p10 dimensionality-reduction figure | PASS | PASS | `figures/phase2/pca_zones.png`, Figure 1. Coordinates reproduce; corrected discrete legend matches profile colors. |
| p10 clustering and interpretation figures | PASS | PASS | Figures 2–3, k_selection.csv and cluster_hour_profiles.csv. The chosen k is highlighted with the support condition. |
| p10 feature list with rationale | PARTIAL | PASS | feature_inventory.csv explicitly enumerates panel fields, each of 48 profile coordinates and anomaly reference/score fields. Original used a shorthand range and generic calendar rows. |
| shared Git continuity | PASS | PASS | `configs/phase1_baseline.json`, change_manifest.csv. 27 preserved files match canonical Git blobs byte for byte. |
| p10 exact phase-2 publication tag | FAIL | FAIL | `git ls-remote` returned phase-1 and no phase-2. Remote publication requires the owner's action. |
| shared seeds, data access, no large raw data, documentation | PARTIAL | PASS | README.md, requirements.txt, environment.txt, SHA check before promotion, checked manifests and ZIP members. |
| shared AI transparency and educational integrity | PASS | PASS | AI_USAGE.md documents tool, purpose, protocol, validation and limits. No claim of human-only authorship or guaranteed course credit. |
| independent student work, originality and oral defense | NOT VERIFIED | NOT VERIFIED | Packages alone cannot establish who can explain an implementation or demonstrate originality relative to classmates. |
| shared ethics, privacy and governance | PARTIAL | PASS | PROJECT_CARD.md and PDF pp1, 5–6. Review replaced exported row indices, exact pickup times, fares and zones with grouped diagnostic bands. Coverage, licensing, privacy and observational bias are discussed. |
| real-time reporting completeness and confirmed external events | NOT VERIFIED | NOT VERIFIED | No ingestion timestamps, external event records or latent-demand observations. These limits constrain interpretation, not Section 6 completion. |

## Scoring

| Category (maximum) | Original | Reviewed | Award, deductions, actual correction and remaining uncertainty |
|---|---:|---:|---|
| Official coverage (20) | 18 | 19 | Original supplied computational deliverables but gave only a qualitative clock-encoding comparison and no remote tag. Added numerical comparisons and explicit field list. Publication remains outstanding. |
| Methodology and leakage (25) | 21 | 24 | Both protect forecast-time information and separate fit from later comparison. Review changed the support criterion, preserved unconstrained evidence and enforced aggregate-only release. Single-window observational design limits transportability. |
| Numerical correctness (15) | 15 | 15 | All source population counts, complete panel, lag/window tests, PCA variance, selected silhouette and seed/time agreement held under independent checks. No deduction for honest weak scores. Support-aware reruns change the analysis, not the raw population. |
| Reproducibility, execution and tests (15) | 10 | 14 | Original needs phase-1 Git history, records rather than enforces the SHA, and recursively inventories local files (including raw input under the documented data path). Fixed with a verified baseline ledger, pinned SHA, release-only manifest, compatible pins and independent checks. Full clean installation on every supported OS and independent student execution remain unverified. |
| Clustering, stability, anomaly interpretation (10) | 7 | 9 | Original reported actual seed/temporal ARI and plausible anomaly candidates, with no volume refit to test sparse-group sensitivity. Reviewed fit-only sweep and refit quantify this. Two previous weeks make a noisy anomaly reference and one comparison period limits stability evidence. |
| Academic report and figures (10) | 8 | 9 | Original plots were readable, but PCA used a numeric colorbar for category IDs and the report gave little connection to the forecast question. Corrected color mapping, selection marker, fit-window sensitivity and an explicit forecast implication. The report summarizes one sensitivity comparison; the full k sweep is in CSV. |
| Phase 1 preservation and Git/package integrity (5) | 4 | 5 | All 27 protected paths match. Original manifest could drift as the runner appended its own log and scanned arbitrary local files. Final baseline-relative ZIP overlays the exact full tree and omits raw/secret/environment material. Remote tag deduction is counted under coverage. |
| **Total** | **83** | **95** | Reviewer estimates against the requested 100-point rubric. |



## Independent scientific results

### Population, availability and anomaly candidates

Integer hour offsets and a flat zone-by-hour bin count reconstructed every panel cell from the newly downloaded source, independently of the pandas groupby used in preparation. The raw/January/accepted counts were 2,964,624, 2,964,606 and 2,952,588. The 18 out-of-month rows and 12,018 January rows outside pickup zones 1–263 partition all exclusions. All 195,672 keys are unique, 119,463 cells contain zero submitted pickups, five zones have no January activity and every city hour contains at least one record. No exclusion uses trip price, distance, speed or payment. All Phase 1 hour, date, weekday and weekday-hour margins reconciled.

For target hour tau (tau = t+1 in the project card), the response counts pickups over [tau,tau+1h). History uses only completed earlier zone-hours. Direct array checks cover lags 1/24/168, both shifted rolling means and sample SDs, expanding historical means and warm-up flags. A one-zone perturbation leaves the same-hour predictors unchanged and moves the subsequent lag. Coverage flags, actual counts, comparison indicators and retrospective cluster labels must be excluded from model inputs. The monthly file cannot establish when each pickup became available to a live system.

Both archived outputs and recalculation identify the largest demand deviation at zone 186, 23 January 00:00: 249 pickups against 47 and 24 in the preceding matching weeks, mean 35.5 and score 35.3388. All 20 ranks were checked among 107,304 eligible zone-hours (263 × 408). The score is (count − mean) / √(mean + 1); the top-20 cutoff is a review budget. No p-values, attribution to events or automatic record exclusions follow. Across all 2,964,624 trips the five overlapping flags count 18 out-of-month, 870 nonpositive-duration, 1,107 speeds above 80 mph, 37,448 negative fares and 1,070 fares above $200. A negative fare may be a correction. An unusually high speed can reflect time or distance errors. Aggregate bands preserve each rule count.

### Clustering and sensitivity

One observation is one active pickup zone. Compute 24 means for each day type, then divide by the sum of all 48 means. Each zone has equal weight, each day type uses its own number of days, and raw trip volume is kept separately. Fit period January 1–21 has 15 weekdays and six weekend days. The later January 22–31 period has eight weekdays and two weekend days. All scaling, PCA, K-means and parameter decisions used fitting data only. In total 256 of 263 zones were active in fitting, 94 active zones had fewer than 100 fit pickups and seven had zero. The 48 standardized coordinates yielded 32 components explaining 90.09%. PC1/PC2 explain 9.09%/6.31%. The silhouette is computed in the full retained space.

The submitted selection at k=6 had sizes 18, 121, 2, 2, 112 and 1 (label order), mean silhouette 0.122664, mean seed ARI 0.732221 and temporal ARI 0.421051. Its five zones in groups of at most two had median group volumes of 3, 3 and 2 pickups. Maximizing average silhouette can reward isolating such noisy vectors. These groups could be genuine unusual zones, but the small counts provide little basis for calling them recurring zone types.

The review asks for shared zone patterns. We retained sparse observations and required at least 2% support, rounded up (6 zones), per group. This is an exploratory practical criterion introduced after inspecting the original fit, not a preregistered hypothesis or statistical significance test. The original sweep's minimum sizes for k=2..6 were 111, 3, 3, 1 and 1. Any minimum between 4 and 111 selects k=2 in that sweep. The later ARI did not enter either rule. The independent higher-volume refit addresses the separate question of sensitivity to noisy profile measurements.

| Reviewed fit k | Mean silhouette | Smallest group | Meets support | Selected |
|---:|---:|---:|---|---|
| 2 | 0.10809 | 111 | True | True |
| 3 | 0.10657 | 3 | False | False |
| 4 | 0.10050 | 3 | False | False |
| 5 | 0.11137 | 1 | False | False |
| 6 | 0.12266 | 1 | False | False |

The reviewed groups have sizes 111 / 145, silhouette 0.10809, seed ARI 0.95672 (range 0.90808–0.98437), and temporal ARI 0.49657 over 245 shared active zones. Label numbers are arbitrary; ARI compares pair memberships. Temporal agreement mixes changes in activity and sampling variability, especially with two later weekend days. Clusters may stratify future forecast-error analyses; they establish no forecast improvement.

| Group | Peak hour | Zones | Median fit pickups | Zones below 100 | Highest-volume example IDs |
|---|---:|---:|---:|---:|---|
| Cluster 0: evening peak | 18 | 111 | 2474.0 | 19 | 132, 161, 237, 236 |
| Cluster 1: morning peak | 7 | 145 | 97.0 | 75 | 42, 116, 193, 244 |

For the sensitivity analysis, all transforms and centroids were refitted on 162 zones with at least 100 fitting pickups. At the primary k, silhouette was 0.22459 and ARI against primary labels restricted to the same zones was 0.76675. Silhouettes across these two populations have different denominators and PCA spaces. In this cohort, k=2 and k=3 scored 0.22459 and 0.22400. Their near tie weakens any claim of a uniquely correct k. The 111 evening-peak zones had median volume 2,474 versus 97 among the 145 morning-peak zones, so sparsity and demand shape can still be associated after normalization. A 100-pickup cutoff is a diagnostic choice, not a guarantee of precise estimates for all 48 bins. See volume_sensitivity.csv for each k.

## Executed commands and acceptance

| Actual entry point / condition | Exit | Observed outcome |
|---|---:|---|
| Original validator with --report, standalone ZIP and no accessible Git tag | 1 | Reached git ls-tree; missing history raised CalledProcessError. |
| Original validator with --report, same data and a separate canonical Git clone | 0 | VALIDATION PASS 77. Original per-check file contained 77 passes; this rerun used the original code. |
| scripts/phase2_crosscheck.py --original on original files | 0 | 27 independent checks including raw examples, all counts and temporal ARI. |
| python -m compileall -q scripts | 0 | All Python sources compiled. |
| scripts/phase2_run.py --input ../raw.parquet --config configs/phase2.json, reviewed ZIP tree without Git history | 0 | Seven logged subprocesses exited 0. Final report-aware validation: 76 passes. |
| scripts/phase2_crosscheck.py --input ../raw.parquet, reviewed outputs | 0 | 34 independent assertions; raw-to-panel reconstruction, independent SVD, silhouette, ARI and anomaly ranks, plus refits across k. |
| Tampered source, same size and markers, --promote-to existing test destination | 1 | SHA-256 mismatch, existing destination preserved. Expected negative result. |
| scripts/build_phase2_report.py, repeated after full run | 0 | Second PDF byte-identical, SHA-256 `ebf63d78d51bab458ad5a8b1b340ad290ba830ae81b6089b1ce3c1633204fc25`. |
| PDFium rasterization of original and reviewed reports | 0 | Six pages each. Reviewed all page images, tables, captions, four figures and footers. |
| Release CRC, membership, source byte equality, canonical-base-plus-delta overlay | 0 | Full and incremental releases verified after final writing. See external release_verification.json for exact sizes and checksums. |

independent_checks.json records commands, outputs and exit codes. run_log.txt records each actual pipeline gate, and environment.txt records tested versions. Both anonymous and credentialed remote writes were outside this review. The original post-run manifest matched its delivered files when checked; the recursive scan and timing issue affects future executions. The corrected release manifest is constructed after validation from explicit delivery paths. The pre-existing acquisition recovery narrative is historical evidence supplied by the original package, not an independently observed event.

## Remaining limits and release decision

A single January cannot establish monthly or annual seasonality, validate a full-year split, measure reporting latency or confirm external events. Low separation and short comparison windows limit stable behavioral interpretation. No student defense, independent clean-machine execution, official grade, CW submission or remote publication is claimed. The full and incremental packages are ready for owner review and publication subject to these qualifications. Follow GITHUB_PHASE2_UPLOAD_GUIDE.md to publish and verify the exact phase-2 tag.
