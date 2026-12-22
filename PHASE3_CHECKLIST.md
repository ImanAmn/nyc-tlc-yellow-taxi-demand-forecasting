# Phase 3 evidence map

Course project, Section 7, pages 10-12. The reference report is [phase3.pdf](reports/phase3.pdf). Numbers below refer to its printed pages.

| Requirement | Evidence |
|---|---|
| Target, prediction unit, feature timing and decision | pp. 1-2, [project card](PROJECT_CARD.md), [feature calculations](scripts/phase3_features.py) |
| Simple baseline | pp. 3-4, expanding same-zone weekly mean with fallback, previous week and previous hour |
| Time-dependent split and boundary rationale | p. 2, January-October training with one-week warm-up, November selection, December test |
| Fit preprocessing within training | pp. 2-3, [training script](scripts/phase3_run.py), training-only Ridge scaler and trees, shifted features, clock checks |
| At least three model families | pp. 3-4, historical rules, regularized linear model and histogram gradient boosting |
| Settings and locked selection | p. 3, [config](configs/phase3.json), [all validation scores](outputs/phase3/validation_grid.csv), [frozen decision](outputs/phase3/selection.json) |
| Multiple regression measures | p. 4, [seven methods on common test support](outputs/phase3/benchmark.csv), MAE, RMSE, RMSLE, R-squared, volume bias |
| Uncertainty | p. 4, [paired circular day-block bootstrap](outputs/phase3/paired_intervals.csv), 5,000 draws each at 3 and 7 days |
| Failure cases and categories | p. 6, [ranks](outputs/phase3/largest_errors.csv), [taxonomy](outputs/phase3/error_types.csv) |
| TLC forecasting and forward split | pp. 1-3, fixed weights and hourly updates, monthly [data ledger](data/phase3/sources.json) |
| TLC linear and nonlinear comparison within subgroups | p. 5, [volume, clock, weekday and January profile groups](outputs/phase3/subgroups.csv) |
| TLC local performance | p. 5, [all zones](outputs/phase3/by_zone.csv), [all hours](outputs/phase3/by_hour.csv), [each test day](outputs/phase3/by_day.csv) |
| Reproduction, AI use and limitations | p. 7, [instructions](README.md), [AI disclosure](AI_USAGE.md), [unit tests](tests/test_phase3.py), [verification](outputs/phase3/verification.json) |
| Git history | The Phase 2 base is commit 56b9a96f484b68ef709db69f4637616de4427e29. The required Phase 3 tag is phase-3. Check published references separately. |

The score files contain the full comparisons. The earlier reports, code, figures and output directories are preserved. The Phase 2 train/comparison labels were never substituted for the Phase 3 test split.
