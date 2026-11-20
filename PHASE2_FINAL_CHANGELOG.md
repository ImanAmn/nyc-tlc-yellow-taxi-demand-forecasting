# Final Phase 2 changelog | 20 November 2026

Base for the upload is the canonical Phase 1 commit `90535cf2eb98a6b9a9ffd825948bc7471ede4ebe`. The original candidate ZIP is the reference for the corrections below. The two comparisons serve different purposes.

| Area | Change relative to submitted Phase 2 |
|---|---|
| k selection | Retained all five k candidates and all eligible fitting zones. Added an exploratory minimum 2% group support rule, a higher-volume refit across k and a separate sensitivity CSV. Selected k=2. Updated assignments, centers, seeds, ARIs, curves, interpretation and figures. |
| PCA and representation | Preserved the primary scaler and full-SVD approach. Used matching categorical colors across the scatter and curves, labeled the constrained selection and corrected anomaly rank numbering. |
| Forecasting features | Preserved target and past-only feature calculations. Documented the two cyclic encodings and expanded the individual feature definitions. |
| Data verification | Added strict pinned SHA verification before promotion, explicit validation exceptions, and a negative tamper test. Limited preparation reads to the required raw columns. |
| Anomaly publication | Replaced original trip-row examples with grouped month/duration/fare bands. Preserved the original diagnostic rule counts and separate zone-hour demand candidates. |
| Reproducibility | Locked the tested primary dependencies for Python 3.12. Replaced dependence on a local Git tag in the numerical validator with a canonical blob-hash ledger. Removed recursive scanning of local files from scientific validation. Added independent raw-derived checks and a repeatable PDF build. |
| Documentation | Updated README, AI disclosure, report generator, phase checklist, upload guide, QA and audit. PHASE2_PLAN.md and recovery_record.json retain the previous stage's history. |

## File-level accounting

`outputs/phase2/change_manifest.csv` lists every release file, including this document, with ADDED, MODIFIED or UNCHANGED relative to Phase 1. No deletion occurred. Before and after SHA-256 hashes refer to canonical bytes. Only the manifest's own after-hash is blank. Unchanged scientific outputs, scripts, reports and the original project card came from the candidate and were verified against the historical Git objects.

The full release has 79 files: 49 ADDED, 3 MODIFIED, 27 UNCHANGED, 0 DELETED. The incremental archive contains exactly the 52 added or modified files. The only changed baseline files are README.md, requirements.txt and AI_USAGE.md. The release receipt beside the downloads binds both ZIPs and the standalone report to their byte sizes and SHA-256 digests.

## Publication

Use GITHUB_PHASE2_UPLOAD_GUIDE.md. The phase-1 ref resolved to the specified commit and the remote phase-2 ref was absent during the review. No remote write was performed.
