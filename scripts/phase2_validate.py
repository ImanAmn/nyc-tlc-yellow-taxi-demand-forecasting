"""Actual regression, leakage, unsupervised and phase-isolation assertions."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import silhouette_score,adjusted_rand_score
from phase2_prepare import features
from phase2_verify_data import verify

def main(a):
    c=json.loads(Path(a.config).read_text());o=Path(c['output']);p=pd.read_parquet(o/'zone_hour_panel.parquet');passed=[]
    def check(name,value):
        if not bool(value):
            raise ValueError('Validation failed: ' + name)
        passed.append({'check':name,'status':'PASS'})
    raw=verify(a.input);check('raw provenance and five Phase 1 regression counts',raw['accepted_zone_rows']==2952588)
    check('263 zones x 744 hours, unique zone-hour keys',len(p)==195672 and p.zone_id.nunique()==263 and not p.duplicated(['zone_id','hour']).any())
    check('sum of all panel counts equals accepted population',p.pickup_count.sum()==raw['accepted_zone_rows'])
    h=pd.read_csv('outputs/pickup_hour.csv');w=pd.read_csv('outputs/pickup_weekday.csv');d=pd.read_csv('outputs/pickup_date.csv');m=pd.read_csv('outputs/weekday_hour.csv')
    check('hour/weekday/date/matrix totals equal Phase 1',all(v==raw['accepted_zone_rows'] for v in [h.demand.sum(),w['count'].sum(),d['count'].sum(),m[[str(i) for i in range(24)]].to_numpy().sum()]))
    actual=p.groupby(p.hour.dt.hour).pickup_count.sum().to_numpy();check('all 24 hourly totals match Phase 1 individually',np.array_equal(actual,h.demand.to_numpy()))
    check('calendar rows all January; month constant',p.hour.min()==pd.Timestamp(c['start']) and p.hour.max()==pd.Timestamp('2024-01-31 23:00') and p.month.eq(1).all())
    counts=p.pickup_count.to_numpy().reshape(263,744)
    for lag in [1,24,168]:
        x=p[f'lag_{lag}h'].to_numpy().reshape(263,744)
        check(f'lag {lag} equals past count and warmup is NaN',np.isnan(x[:,:lag]).all() and np.array_equal(x[:,lag:],counts[:,:-lag]))
        check(f'missing flag lag {lag}',np.array_equal(p[f'missing_lag_{lag}h'].to_numpy(),p[f'lag_{lag}h'].isna().astype(int).to_numpy()))
    for window in [24,168]:
        expected=np.lib.stride_tricks.sliding_window_view(counts,window,axis=1)[:,:-1,:]
        for stat in ['mean','std']:
            target=p[f'past_{window}h_{stat}'].to_numpy().reshape(263,744)
            wanted=expected.mean(axis=2) if stat=='mean' else expected.std(axis=2,ddof=1)
            check(f'past-only {window}h rolling {stat}',np.isnan(target[:,:window]).all() and np.allclose(target[:,window:],wanted))
    # Perturb the label at a future time and ensure all features at earlier times
    # (and at that target time itself) remain unchanged, then prove a later lag reacts.
    toy=p[['zone_id','hour','pickup_count']].loc[p.zone_id.isin([1,2])].copy();original=features(toy)
    cutoff=pd.Timestamp('2024-01-15 12:00');toy.loc[(toy.zone_id==1)&toy.hour.eq(cutoff),'pickup_count']+=1000;modified=features(toy)
    fc=[x for x in original.columns if x.startswith(('lag_','past_','missing_'))]
    check('future perturbation cannot change present/past engineered features',np.allclose(original.loc[original.hour<=cutoff,fc],modified.loc[modified.hour<=cutoff,fc],equal_nan=True))
    check('test actually changes later lag',not np.allclose(original.loc[(original.zone_id==1)&original.hour.eq(cutoff+pd.Timedelta(hours=1)),'lag_1h'],modified.loc[(modified.zone_id==1)&modified.hour.eq(cutoff+pd.Timedelta(hours=1)),'lag_1h']))
    check('coverage flags distinct from missing history',p.reporting_completeness.eq('unverified').all() and np.array_equal(p.zero_recorded_pickups,p.pickup_count.eq(0)))
    expected_expanding=(counts.cumsum(axis=1)-counts)[:,1:]/np.arange(1,744)
    actual_expanding=p.past_zone_mean.to_numpy().reshape(263,744)
    check('expanding zone mean excludes current hour',np.isnan(actual_expanding[:,0]).all() and np.allclose(actual_expanding[:,1:],expected_expanding))
    for w in [24,168]:
        check(f'rolling {w}h availability flag correct',np.array_equal(p[f'missing_past_{w}h'].to_numpy(),p[f'past_{w}h_mean'].isna().astype(int).to_numpy()))
    if a.preparation_only:
        (o/'preparation_validation.json').write_text(json.dumps(passed,indent=2));print('PREPARATION PASS',len(passed));return
    z=pd.read_csv(o/'zone_profiles.csv',index_col='zone_id');cols=[x for x in z if x.startswith('profile_')];eligible=z.eligible.astype(bool);X=z.loc[eligible,cols].to_numpy()
    npz=np.load(o/'unsupervised_transforms.npz');summary=json.loads((o/'patterns_summary.json').read_text())
    # Independently reconstruct fitting means using only Jan 1-21 rows.
    fit=p[p.hour<c['fit_end_exclusive']];keys=pd.MultiIndex.from_product([[0,1],range(24)])
    means=fit.groupby(['zone_id','weekend','hour_of_day']).pickup_count.mean().unstack(['weekend','hour_of_day']).reindex(index=z.index,columns=keys).fillna(0)
    normal=means.div(means.sum(axis=1).replace(0,np.nan),axis=0)
    check('profiles constructed only from fit window',np.allclose(X,normal.loc[eligible].to_numpy()))
    check('scaler mean is fit-only',np.allclose(X.mean(axis=0),npz['scaler_mean']))
    scaled=(X-npz['scaler_mean'])/npz['scaler_scale'];Z=(scaled-npz['pca_mean'])@npz['pca_components'].T
    check('PCA orthonormal components',np.allclose(npz['pca_components']@npz['pca_components'].T,np.eye(Z.shape[1]),atol=1e-8))
    variance=pd.read_csv(o/'pca_variance.csv');check('PCA explained variance equals actual projected variance',np.allclose(Z.var(axis=0,ddof=1)/scaled.var(axis=0,ddof=1).sum(),variance.explained_variance_ratio))
    check('PCA variance threshold actually reached',variance.explained_variance_ratio.sum()>=c['pca_variance'])
    assign=pd.read_csv(o/'cluster_assignments.csv');labels=assign.loc[assign.eligible,'cluster'].to_numpy();score=pd.read_csv(o/'k_selection.csv')
    check('all 263 zones labeled or explicitly zero-activity',len(assign)==263 and assign.zone_id.nunique()==263 and len(labels)==summary['eligible_zones'] and assign.loc[~assign.eligible,'cluster'].eq(-1).all())
    supported = score[score.min_cluster_size >= np.ceil(c['minimum_cluster_fraction'] * len(labels))]
    check('selected k maximizes fit silhouette subject to minimum group size',
          summary['selected_k'] == supported.sort_values(['silhouette','k'], ascending=[False,True]).iloc[0].k)
    check('reported selected silhouette recomputes',np.isclose(silhouette_score(Z,labels),summary['selected_silhouette']))
    stable=pd.read_csv(o/'stability.csv');check('five seeds evaluated, ten pairwise ARIs',len(stable)==10 and len(set(stable.seed_a)|set(stable.seed_b))>=5 and stable.ari.between(-1,1).all())
    seeds=pd.read_csv(o/'seed_cluster_labels.csv',index_col='zone_id')
    check('all ten ARIs independently recompute from saved seed labels',all(np.isclose(adjusted_rand_score(seeds[str(int(r.seed_a))],seeds[str(int(r.seed_b))]),r.ari) for r in stable.itertuples()))
    check('stability summary matches table',np.isclose(stable.ari.mean(),summary['ari_seed_mean']))
    hp=pd.read_csv(o/'cluster_hour_profiles.csv');check('plotted cluster curves match original profiles',all(np.allclose(hp[hp.cluster.eq(lab)].mean_shape.to_numpy(),X[labels==lab].mean(axis=0)) for lab in range(summary['selected_k'])))
    check('PCA plotted coordinates match transform',np.allclose(pd.read_csv(o/'pca_coordinates.csv')[['PC1','PC2']],Z[:,:2]))
    for name in ['pca_zones.png','k_selection.png','cluster_profiles.png','anomaly_candidates.png']:
        check('figure exists: '+name,(Path(c['figures'])/name).stat().st_size>1000)
    inventory=pd.read_csv(o/'feature_inventory.csv');check('every panel column inventoried',set(p.columns).issubset(set(inventory.feature)))
    check('no future trip fields in panel',not {'fare_amount','DOLocationID','payment_type','trip_distance','duration_min'}.intersection(p.columns))
    baseline = json.loads(Path('configs/phase1_baseline.json').read_text())
    for name, digest in baseline['sha256'].items():
        if name not in ('README.md','requirements.txt','AI_USAGE.md'):
            body = Path(name).read_bytes()
            matches = hashlib.sha256(body).hexdigest() == digest
            if not matches and Path(name).suffix in ('.py', '.md', '.csv', '.json', '.txt'):
                matches = hashlib.sha256(body.replace(b'\r\n', b'\n')).hexdigest() == digest
            check('Phase 1 scientific file matches baseline: '+name, matches)
    # The manifest was made against the canonical git objects at release. A bare ZIP has no refs.
    if a.report:
        from pypdf import PdfReader
        pdf=PdfReader('reports/phase2.pdf');text=' '.join(page.extract_text() or '' for page in pdf.pages)
        for term in ['Preprocessing','Feature','PCA','Stability','Anomal','Limitations','Reproducibility']:
            check('PDF section: '+term,term.lower() in text.lower())
        check('PDF has all four figure captions',all(f'Figure {i}.' in text for i in range(1,5)))
    result={'status':'PASS','checks':passed,'count':len(passed),'limitations':['same-environment reproduction, not independent student execution','full vendor reporting completeness not verified','no predictive model trained','GitHub write access not tested']}
    (o/'validation.json').write_text(json.dumps(result,indent=2));print('VALIDATION PASS',len(passed))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--input',required=True);a.add_argument('--config',default='configs/phase2.json');a.add_argument('--preparation-only',action='store_true');a.add_argument('--report',action='store_true');main(a.parse_args())
