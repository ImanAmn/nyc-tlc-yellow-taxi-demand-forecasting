"""Phase 2 report rendered only from executed pipeline tables and figures."""
from pathlib import Path
import json
import pandas as pd
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab import rl_config
rl_config.invariant = 1
from xml.sax.saxutils import escape

import argparse
parser = argparse.ArgumentParser()
parser.add_argument('--config', default='configs/phase2.json')
args = parser.parse_args()
c = json.loads(Path(args.config).read_text())
o = Path(c['output'])
f = Path(c['figures'])
a=json.loads((o/'population_audit.json').read_text());s=json.loads((o/'patterns_summary.json').read_text())
styles=getSampleStyleSheet();styles['BodyText'].fontSize=9;styles['BodyText'].leading=12
styles['Heading2'].fontSize=12;styles['Heading2'].textColor=colors.HexColor('#244e70')
styles.add(ParagraphStyle(name='Cell',fontSize=7.5,leading=9.5));styles.add(ParagraphStyle(name='Cap',fontSize=8,leading=10,textColor=colors.HexColor('#465462')))
story=[]
def p(text,style='BodyText'):
    story.append(Paragraph(text,styles[style]));story.append(Spacer(1,5))
def table(headers,rows,widths):
    data=[[Paragraph(escape(str(x)),styles['Cell']) for x in r] for r in [headers]+rows]
    t=Table(data,colWidths=[x*cm for x in widths],repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dde7ef')),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#b0bbc5')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]));story.extend([t,Spacer(1,8)])
def fig(name,caption,height):
    im=Image(str(f/name));scale=min(16.8*cm/im.imageWidth,height*cm/im.imageHeight);im.drawWidth=scale*im.imageWidth;im.drawHeight=scale*im.imageHeight
    story.append(KeepTogether([im,Spacer(1,3),Paragraph(caption,styles['Cap']),Spacer(1,7)]))
def page():story.append(PageBreak())

p('Phase 2: Data Preparation and Pattern Discovery','Title')
p('NYC TLC Yellow Taxi - next-hour pickup demand by zone','Heading2')
p('Scope: January 2024; official course specification, Section 6 (pages 8-10). This extends the published Phase 1 project. No predictive forecasting model was trained. The research question remains whether recent pickup history can improve next-hour zone-level demand forecasts over historical same-zone, same-hour-of-week demand.')
p('1. Provenance and reproducible preprocessing','Heading2')
p('We independently retrieved the official January 2024 Yellow Taxi Parquet. Technology providers supply these observational records. The download matched the recorded SHA-256, file size, Parquet metadata and five Phase 1 population totals.')
table(['Population / verification','Executed result'],[['Raw source rows',f'{a["raw_rows"]:,}'],['January pickup rows',f'{a["january_rows"]:,}'],['January pickup ID 1-263',f'{a["accepted_zone_rows"]:,}'],['Out-of-month / January outside selected zone range',f'{a["outside_january"]} / {a["january_outside_zones"]:,}'],['Source bytes',a['bytes']],['Complete panel: zones x hours',f'263 x 744 = {a["panel_rows"]:,}'],['Unique keys / count sum',f'{a["unique_keys"]:,} / {a["panel_sum"]:,}']],[10,6.8])
p('SHA-256: '+a['sha256'],'Cap')
p('The counting rule is unchanged: pickup timestamps in [2024-01-01, 2024-02-01), pickup zone IDs 1-263, with no fare, duration or speed filter. Negative fares may be corrections. TLC special codes 264 (Unknown/N/A) and 265 (Outside of NYC) are recognized identifiers outside the chosen study population. IDs 1-263 include Newark Airport. Zone identity is categorical, not an ordinal spatial distance.')
p('Every zone-hour is materialized. '+f'{a["zero_recorded_cells"]:,} cells have zero recorded pickups; {a["zones_without_records"]} zones have no January records. No city hour is entirely absent from the file. Nevertheless, no vendor-level reporting-completeness proof exists: a zero recorded count is not proof of zero true demand. Retrospective coverage flags are not operational predictors.')
p('Missing timestamp/zone records are counted before scope exclusion; there are no missing pickup timestamps or pickup IDs in the Phase 1 audit. Irrelevant passenger/fare missing fields are retained in raw data and not mean-imputed. Lag/rolling warm-up remains NaN with explicit availability flags. Parquet supplies typed timestamps and integer pickup IDs. Timestamps are floored to local hours and weekend and missing-history indicators are cast to integers. January contains no clock change.')
page()
p('2. Feature engineering and availability','Heading2')
p('Prediction unit: one selected zone and target hour beginning at tau. The target is submitted pickups in [tau, tau+1 hour); the origin is immediately before tau, after the preceding hour completes. This is the next-hour target in PROJECT_CARD. A complete grid includes recorded zeros. The following features are preparation outputs, not a trained forecasting model.')
table(['Feature family','Definition and rationale','Missing / availability'],[
['zone_id; hour','Spatial categorical key; target-interval start. Do not feed integer zone IDs as ordinal PCA features.','Known before tau'],
['hour / weekday / weekend','Daily/weekly timing; sin/cos encode 24-hour and 7-day cycles without artificial wraparound jumps.','Calendar known before tau'],
['month','January=1 throughout; recorded for schema continuity, not informative.','Constant; excluded from unsupervised fitting'],
['lag_1h / lag_24h / lag_168h','Earlier count in the same zone; captures recent level and daily/weekly repetition.','NaN before available history; indicator per lag'],
['past_24h / past_168h mean and std','Within-zone shift(1), then full-window rolling; std uses ddof=1.','NaN until full window exists; explicit flags'],
['past_zone_mean','Expanding within-zone mean of shifted counts.','First hour NaN; explicit flag'],
['profile weekday/weekend x hour','48 mean counts, divided by their sum. Daily-type means avoid unequal day-count exposure.','Defined after fitting window only; no-activity profile is undefined'],
['Coverage / window flags','Zero-record count, any city/zone records, unverified completeness, fit/comparison window.','Retrospective diagnostics; excluded from operational feature set']
],[3.3,7.2,6.3])
p('The full inventory is outputs/phase2/feature_inventory.csv, including units, source, rationale, missing policy, role and availability for every panel column. At midnight the raw hour changes by 23 units, versus 1 within the day. With sine/cosine the Euclidean step is 0.261 at both boundaries. Sunday to Monday likewise has the same cyclic distance (0.868) as Monday to Tuesday. Lags and calendar features follow the weekly baseline in the project card. No forecast test set informed these choices.')
p('Leakage safeguards','Heading2')
p('All lag/rolling operations are grouped by zone and use only completed earlier intervals. The target-hour count is a label, never an input. Future fare, payment, dropoff, trip distance, duration and derived speed do not enter the panel feature set. Modifying a future count was tested to leave earlier and same-time features unchanged; a later lag changes as expected, proving the test is sensitive.')
p('Reporting delay is unobserved: even a completed hour may not be operationally available immediately. Published-file backtesting assumes availability and needs a reporting-lag policy before deployment. No final test months were used or downloaded. The January-October / November / December proposal in the card is unchanged and cannot yet be executed with January alone.')
page()
p('3. PCA and cluster-number selection','Heading2')
p('Fitting window: January 1-21. Comparison window: January 22-31, used only after selection. Each observation is one pickup zone with a 48-column normalized weekday/weekend hourly profile. '+f'{s["eligible_zones"]} zones have fit-window activity; {s["zero_activity_fit_zones"]} no-activity zones are explicitly labeled -1 rather than silently removed. {s["low_volume_fit_zones"]} zones have fewer than {s["low_volume_threshold_pickups"]} fit pickups, including the no-activity zones. Sparse shapes can be noisy.')
p(f'StandardScaler and full-SVD PCA were fit only on the fitting profiles. {s["retained_components"]} components retain {s["retained_variance"]:.2%} variance. PC1 and PC2 explain {s["pc1_variance"]:.2%} and {s["pc2_variance"]:.2%}; the 2D map omits most structure and cannot by itself establish cluster separation. PCA provides a reproducible compact representation and visualization, not causal explanation.')
fig('pca_zones.png','Figure 1. Eligible fit-window zone profiles projected into the first two PCs; colors are computed K-means labels.',7.2)
score=pd.read_csv(o/'k_selection.csv')
table(['k','Silhouette','Minimum cluster size'],[[int(r.k),f'{r.silhouette:.4f}',int(r.min_cluster_size)] for r in score.itertuples()],[3,6.9,6.9])
fig('k_selection.png','Figure 2. Computed silhouettes in retained PCA space, fitted exclusively on January 1-21 profiles.',5.4)
page()
p('4. Pattern interpretation and stability','Heading2')
p(f"The original unrestricted search selected six groups, including sizes 1, 2 and 2 with median volumes of only 2 or 3 pickups in 21 days. For a description of recurring zone groups we require at least {s['minimum_cluster_zones']} zones per group (2% of active zones, rounded up). This exploratory review rule uses fit-window evidence. Among qualifying candidates, k={s['selected_k']} has the highest silhouette ({s['selected_silhouette']:.4f}). The table on page 3 retains every candidate. The selected fit uses {s['n_init']} starts and seed {s['seed']}.")
interp=pd.read_csv(o/'cluster_interpretation.csv')
table(['Cluster / computed peak','Zones','Median fit pickups','Low-volume zones','Representative IDs by volume'],[[f'C{r.cluster}: {r.name.split(": ")[1]} ({r.peak_hour}:00)',r.zones,f'{r.median_fit_pickups:,.0f}',r.low_volume_zones,r.representative_zone_ids] for r in interp.itertuples()],[5,1.3,2.9,2.6,5])
fig('cluster_profiles.png','Figure 3. Original normalized weekday/weekend profile means by cluster. Scaling and PCA were not used for naming these original-domain peaks.',6.7)
sensitivity = pd.read_csv(o/'volume_sensitivity.csv')
dense = sensitivity.loc[sensitivity.k.eq(s['selected_k'])].iloc[0]
p(f"After excluding zones with fewer than {int(dense.minimum_fit_pickups)} fit pickups, a separate scaler, PCA and fixed-k refit on {int(dense.fit_zones)} zones gives silhouette {dense.silhouette:.3f}. Agreement with the primary labels on these same zones is ARI {dense.ari_vs_all_fit_on_shared_zones:.3f}. In that refit k=3 scores {sensitivity.loc[sensitivity.k.eq(3),'silhouette'].iloc[0]:.3f}, close to k=2. Each curve gives one zone equal weight. Different peak times and the difference in median volumes motivate checking future forecast errors by both shape and volume. This analysis measures no forecast improvement.")
p(f'Five separate seeds {s["stability_seeds"]} yielded ten pairwise ARIs: mean {s["ari_seed_mean"]:.3f}, minimum {s["ari_seed_min"]:.3f}, maximum {s["ari_seed_max"]:.3f}. These assess initialization variability, not independent temporal sampling. Fixed scaler/PCA/centroids were then applied to the later profiles without retuning; ARI over {s["temporal_comparison_zones"]} zones active in both windows is {s["ari_temporal_comparison"]:.3f}. Membership changes over time, so stable operational segmentation is not established.')
p('Retrospective clusters learned through January 21 are unavailable for forecasting earlier hours in that same window. The assignment table includes all 263 selected zones, eligibility and low-volume flags. The January comparison window is not the final forecasting test split.')
page()
p('5. Anomaly candidates and initial decisions','Heading2')
p('Demand candidates use two prior same-zone, same-hour-of-week counts (lags 168 and 336 hours). The score is (observed - past mean) / sqrt(past mean + 1), computed only with both earlier values available. We rank the 20 largest absolute scores across all eligible January hours (January 15 onward). The two-week reference is noisy and the denominator is a heuristic scale. Recent reporting errors can imitate demand shifts; external event validation was not performed.')
an=pd.read_csv(o/'anomaly_candidates.csv')
table(['Zone','Target hour','Count','Past mean','Score'],[[r.zone_id,str(r.hour),r.pickup_count,f'{r.past_same_weekhour_mean:.1f}',f'{r.deviation_score:.1f}'] for r in an.head(5).itertuples()],[1.3,5.3,2.5,3.8,3.9])
fig('anomaly_candidates.png','Figure 4. Heuristic deviations ranked by absolute magnitude, using observed counts and past-only references. No significance interpretation is implied.',5.8)
qa=pd.read_csv(o/'trip_anomaly_summary.csv')
table(['Raw trip rule','Count','Initial interpretation'],[[r.rule,f'{r.count:,}','Candidate only; retain raw source'] for r in qa.itertuples()],[7,2.3,7.5])
p('Trip candidates are published as grouped month, duration or fare bands in trip_anomaly_candidates.csv. Within each rule, band counts sum to its raw count. Rules may overlap. Nonpositive durations invalidate calculated speed; speed is defined only for finite nonnegative distance and finite positive duration. Speed >80 mph is suspicious, not automatic proof of corruption. Negative fares may be adjustments/refunds; large fares or unusual demand may be real. The out-of-month timestamps are outside study scope. No such trip-quality rule removes events from pickup-demand counting.')
page()
p('6. Reproducibility, validation and limitations','Heading2')
p('Run scripts/phase2_run.py --input data/yellow_tripdata_2024-01.parquet from the repository root after installing requirements.txt. Gate 0 verification, preparation, preparation tests, patterns, validation, report build and report-aware validation are logged with commands, timestamps and exit status. Config, versions and source SHA-256 are recorded. Numeric transform arrays are portable NPZ, not executable pickle. The raw file is excluded from Git and the submission archive.')
p('Validation checks','Heading2')
p('Executed checks cover Parquet markers/size/metadata, raw and Phase 1 population counts, all 195,672 unique keys, demand conservation, each of the 24 hourly totals against Phase 1, lag values and missing flags, rolling means/std against independent window calculations, future-perturbation leakage tests, fit-only profile/scaler construction, PCA orthonormality and variance, k selection/silhouette, seed stability, profile curves/PCA plot coordinates, feature inventory, prohibited future fields and unchanged Phase 1 scientific files. outputs/phase2/validation.json contains the final per-check results; failed assertions stop execution rather than being labeled PASS.')
p('Official Phase 2 acceptance map','Heading2')
table(['Course Section 6 requirement','Evidence'],[
['Preprocessing, missing handling, feature engineering (p8)','phase2_prepare.py; panel; population audit; feature_inventory.csv'],
['Dimensionality reduction / unsupervised method (p8)','PCA variance/loadings/scaler/coordinates; K-means; Figures 1 and 3'],
['Parameter selection, stability and interpretation (p8)','k_selection.csv; stability.csv; cluster_interpretation.csv; Figure 2'],
['TLC temporal/spatial features and trip patterns (p8)','Calendar cycles, past-only zone aggregates, normalized zone profiles'],
['TLC anomaly candidates (p9)','Demand and trip anomaly CSVs; Figure 4; Section 5 decisions'],
['Report, code, figures, feature inventory and phase-2 tag (p10)','Report and artifacts supplied; tag/publication status must be externally verified after final checks']
],[8,8.8])
p('Limitations and ethics','Heading2')
p('The source is reported activity, not latent passenger demand. January has no month variation or evidence of annual seasonality. Cold starts and unverified completeness remain explicit. Low-volume profiles, modest silhouette, limited 2D variance and seed/temporal disagreement restrict cluster interpretation. No causal conclusions, personal identification, or external event claims are made. Publish aggregated results and avoid re-identification. TLC terms and reporting limitations apply; no separate blanket license is asserted. The original Phase 1 tag is preserved; no forecasting model, final annual test evaluation or Phase 3 experiment was run.')
p('Sources','Heading2')
p('Course project specification, Section 6, pages 8-10 (attached original). TLC source and definitions: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page ; https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf . Exact data URL and checksum are in outputs/phase2/data_provenance.json. Git baseline: https://github.com/ImanAmn/nyc-tlc-yellow-taxi-demand-forecasting , phase-1 commit 90535cf2eb98a6b9a9ffd825948bc7471ede4ebe. AI-assisted implementation and review are disclosed in AI_USAGE.md. Student understanding, repository publication and course submission require their own evidence.','Cap')
def footer(canvas,doc):
    canvas.saveState();canvas.setFont('Helvetica',8);canvas.drawRightString(A4[0]-1.6*cm,.8*cm,str(doc.page));canvas.restoreState()
Path('reports').mkdir(exist_ok=True)
SimpleDocTemplate('reports/phase2.pdf',pagesize=A4,leftMargin=1.6*cm,rightMargin=1.6*cm,topMargin=1.3*cm,bottomMargin=1.3*cm,title='Phase 2: NYC TLC Yellow Taxi').build(story,onFirstPage=footer,onLaterPages=footer)
print('reports/phase2.pdf')
