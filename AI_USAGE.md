# AI usage disclosure

**Tool:** ChatGPT Work (Codex), November 2026.

**Purpose:** assist with extracting the attached course specification, drafting reproducible Python/report scaffolding, and identifying official dataset documentation.

**Protocol:** the assistant was instructed to use official sources, download only a bounded official January 2024 file, and execute the analysis rather than invent statistics. The executed command was `python scripts/phase1_eda.py --input data/yellow_tripdata_2024-01.parquet`.

**Validation:** the assistant revised the pickup-demand population after finding an inappropriate fare/trip filter, executed the revised audit on the existing Parquet, produced tables and figures, and regenerated the PDF from generated CSV/JSON outputs. This is assistant-performed validation, not a claim of independent student review.

**Limitations:** AI prose and code require student review. No model was trained and no GitHub/CW submission occurred. The student remains responsible for understanding and defending the work.

## Phase 2 extension — 20 November 2026

ChatGPT Work provided substantial assistance: recovery and integrity validation of the explicitly authorized original January file, implementation of preprocessing/feature engineering, PCA/K-means, stability/anomaly analysis, execution of validation scripts, and report/documentation generation. The student's protocol required preserving the exact Phase 1 population, past-only features, a fit-only unsupervised window, actual executed results, unchanged Phase 1 artifacts and no Phase 3 predictive models.

Validation used actual restored Parquet counts, an independently computed rolling-window comparison, future-count perturbation tests, fit-only scaler/PCA reconstruction, computed silhouette/ARI tables, source-control comparisons and PDF rendering. The final per-check status is in outputs/phase2/validation.json, and actual subprocess commands and exit codes are in outputs/phase2/run_log.txt. The assistant did not infer strong clustering from weak scores or independently validate external events, vendor completeness or the student's personal understanding.

The report text and code are AI-assisted; they are not claimed to be human-only work. Same-environment reruns are not independent student reproduction. The student must review, understand and defend the submitted work. No forecasting model was trained. GitHub/CW publication is complete only if supported by separate remote/submission evidence; status will be reported at handoff.

## Independent package review | 20 November 2026

Codex reviewed the submitted archive against Section 6 and the published Phase 1 Git objects. The user asked for a strict independent review, repair, second validation and two offline archives. The assistant examined the six-group solution, introduced an exploratory minimum-support rule using the fit window, tested sensitivity to sparse zones, reconstructed outputs from the official raw file and revised code, figures and report. The audit identifies executed checks, evidence and remaining limits. Review by a second computational workflow does not establish the student's personal authorship, independent execution or ability to defend the work.

## Phase 3 | December 22, 2026

**Tool and purpose.** ChatGPT Work (Codex) provided substantial assistance with the benchmark. It reviewed the course specification and the Phase 2 snapshot, proposed using the registered annual split, acquired the 2024 official files, authored and ran the new Python analyses, produced tables, plots and the report, and prepared reproducible delivery files. This is AI-assisted work.

**Protocol.** The student asked for continuity with the two delivered phases, a defensible decision on the data window, a tested implementation and upload-ready files. The assistant used only the course materials, previous repository and the published Yellow Taxi data for model inputs. It used the original forecasting question and the January-October, November, December split. MAE was fixed for selection. The extra matched Ridge control was decided after seeing November validation results, before December acquisition. The test month was evaluated with the frozen rule. Later executions check reproducibility. No language model produces the numerical forecasts, labels or scores.

**Checks.** Counts were compared with an independent grouping of the raw trips and every January Phase 2 cell. Perturbation checks, direct window calculations, independent metric functions, parameter reconstruction, a separate clean execution and PDF inspection were performed by the assistant. The configuration, environment, monthly digests and per-check results are stored with the submission.

**Limits.** Same-environment reruns do not establish independent student reproduction. The assignment requires personal understanding and oral defense. Reporting latency is unknown and the holdout covers one month. The effect of dispatching vehicles was not tested. No external submission or student review is asserted here.
