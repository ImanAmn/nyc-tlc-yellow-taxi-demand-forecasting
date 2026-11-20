# Publish the reviewed Phase 2 in the existing repository

Use a clean clone of ImanAmn/nyc-tlc-yellow-taxi-demand-forecasting with your own authorized Git credentials. The commands below use PowerShell. Git reported master as the default branch during review. Work from that branch and review any newer commits before merging. Keep both ZIP files outside the clone.

```powershell
git clone https://github.com/ImanAmn/nyc-tlc-yellow-taxi-demand-forecasting.git
Set-Location nyc-tlc-yellow-taxi-demand-forecasting
git fetch origin --tags
git status --short
git rev-parse 'phase-1^{commit}'
git ls-remote --tags origin 'refs/tags/phase-2' 'refs/tags/phase-2^{}'
```

The Phase 1 commit must be 90535cf2eb98a6b9a9ffd825948bc7471ede4ebe. If a phase-2 ref already exists, inspect it and its commit before proceeding. The commands below assume the tag is available. If newer work changes a path listed as MODIFIED in the manifest, merge that edit deliberately. Set $delta to the downloaded incremental ZIP path.

```powershell
$delta = (Resolve-Path ../phase2_reviewed_upload_changes.zip).Path
Expand-Archive -LiteralPath $delta -DestinationPath . -Force
git add --all
git diff --cached --stat
git diff --cached --name-status
```

Compare the staged paths with outputs/phase2/change_manifest.csv. Only README.md, AI_USAGE.md and requirements.txt change among the 30 baseline files. All other release paths are additions. Exclude raw data, caches and environments. Inspect the PDF, review the AI disclosure and reproduce the checks in README.md. Run reproducibility checks in a second extracted copy if you want to preserve the exact reviewed run log and manifest in the commit.

```powershell
git commit -m "Complete reviewed Phase 2 preparation and pattern discovery"
git tag -a phase-2 -m "Reviewed Phase 2"
git rev-parse HEAD
git rev-parse 'phase-2^{commit}'
git rev-parse 'phase-1^{commit}'
git push --atomic origin HEAD:refs/heads/master refs/tags/phase-2
git ls-remote origin refs/heads/master refs/tags/phase-1 'refs/tags/phase-1^{}' refs/tags/phase-2 'refs/tags/phase-2^{}'
```

The peeled phase-2 commit and master should match the reviewed commit. The phase-1 target must still equal the original hash. A rejected push leaves publication pending. Reconcile upstream changes or use the repository owner's normal review/merge process; tag the final published commit. The course also specifies a separate CW delivery for the final project. Check course instructions for timing and upload the full ZIP where applicable.
