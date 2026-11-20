"""Independent checks using integer hour bins, array slicing and pair counts.

Run from the repository root with --input pointing to the official raw file.
Use --original to check an extracted copy of the original candidate package.
"""
import argparse
import json
import math
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits


def ari(x, y):
    _, x = np.unique(x, return_inverse=True)
    _, y = np.unique(y, return_inverse=True)
    table = np.zeros((x.max()+1, y.max()+1), dtype=np.int64)
    np.add.at(table, (x, y), 1)
    def pairs(a):
        return (a * (a-1) // 2).sum()
    first, second = pairs(table.sum(axis=1)), pairs(table.sum(axis=0))
    expected = first * second / math.comb(len(x), 2)
    denom = (first + second) / 2 - expected
    return (pairs(table) - expected) / denom if denom else 1.0


def silhouette(points, labels):
    distances = np.linalg.norm(points[:, None] - points[None, :], axis=2)
    values = []
    for i, label in enumerate(labels):
        own = labels == label
        if own.sum() == 1:
            values.append(0.0)
            continue
        a = distances[i, own].sum() / (own.sum() - 1)
        b = min(distances[i, labels == other].mean() for other in np.unique(labels) if other != label)
        values.append((b-a) / max(a, b))
    return np.mean(values)


def profiles(cube, indices):
    groups = (indices % 7 >= 5).astype(int)  # Jan 1, 2024 was Monday.
    flat = np.concatenate([cube[:, indices[groups == g], :].mean(axis=1) for g in (0, 1)], axis=1)
    total = flat.sum(axis=1, keepdims=True)
    return np.divide(flat, total, out=np.full_like(flat, np.nan), where=total > 0)


def run(args):
    root = Path(args.root)
    out = root/'outputs/phase2'
    def read(name):
        return pd.read_csv(out/(name+'.csv'))
    passed = []
    def check(title, result):
        if not result:
            raise ValueError(title)
        passed.append(title)
    d = pq.read_table(args.input, columns=['PULocationID','tpep_pickup_datetime','tpep_dropoff_datetime','trip_distance','fare_amount']).to_pandas()
    zones = d.PULocationID.to_numpy()
    hours = (d.tpep_pickup_datetime.to_numpy(dtype='datetime64[h]') - np.datetime64('2024-01-01T00','h')).astype('int64')
    jan = (hours >= 0) & (hours < 744)
    keep = jan & (zones >= 1) & (zones <= 263)
    cube = np.bincount((zones[keep]-1).astype('int64')*744+hours[keep], minlength=263*744).reshape(263,31,24)
    p = pd.read_parquet(out/'zone_hour_panel.parquet').sort_values(['zone_id','hour'])
    a = json.loads((out/'population_audit.json').read_text())
    for key, value in [('raw_rows',len(d)),('january_rows',jan.sum()),('accepted_zone_rows',keep.sum()),('outside_january',(~jan).sum()),('january_outside_zones',(jan & ~keep).sum())]:
        check(key, value == a[key])
    count = cube.reshape(263,744)
    check('every raw-to-panel count and exact zone/hour key', np.array_equal(count.ravel(),p.pickup_count) and np.array_equal(p.zone_id,np.repeat(np.arange(1,264),744)) and np.array_equal(p.hour.to_numpy(dtype='datetime64[h]'),np.tile(np.arange(np.datetime64('2024-01-01T00'),np.datetime64('2024-02-01T00'),dtype='datetime64[h]'),263)))
    weekdays = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
    weekday_hour = np.stack([cube[:,np.arange(31)%7==day,:].sum(axis=(0,1)) for day in range(7)])
    monthly = root/'outputs'
    check('canonical Phase 1 date, weekday and weekday-hour margins',
          np.array_equal(cube.sum(axis=(0,2)),pd.read_csv(monthly/'pickup_date.csv').sort_values('date')['count']) and
          np.array_equal(weekday_hour.sum(axis=1),pd.read_csv(monthly/'pickup_weekday.csv').set_index('weekday').loc[weekdays,'count']) and
          np.array_equal(weekday_hour,pd.read_csv(monthly/'weekday_hour.csv',index_col=0).loc[weekdays].to_numpy()))
    check('fit/comparison boundary', np.array_equal(p.window.eq('fit'),np.tile(np.arange(744)<504,263)))
    check('calendar including cyclic features', all(np.allclose(p[name], values) for name,values in {
        'weekday':p.hour.dt.dayofweek,'hour_of_day':p.hour.dt.hour,'weekend':p.hour.dt.dayofweek.ge(5),'month':1,
        **{f'{n}_{f}':getattr(np,f)(2*np.pi*v/period) for n,v,period in [('weekday',p.hour.dt.dayofweek,7),('hour_of_day',p.hour.dt.hour,24)] for f in ('sin','cos')}
    }.items()))
    check('coverage flags and missing expanding flag',np.array_equal(p.city_hour_has_records,np.tile(count.sum(0)>0,263)) and np.array_equal(p.zone_has_any_january_record,np.repeat(count.sum(1)>0,744)) and np.array_equal(p.missing_past_zone_mean,p.past_zone_mean.isna()))
    # Each profile is constructed directly from independently counted source records.
    fit = profiles(cube,np.arange(21))
    later = profiles(cube,np.arange(21,31))
    good = np.isfinite(fit[:,0])
    assignment = read('cluster_assignments').sort_values('zone_id')
    check('eligible zones, ordered keys and fit volumes',np.array_equal(assignment.zone_id,np.arange(1,264)) and np.array_equal(assignment.fit_pickups,cube[:,:21].sum((1,2))) and np.array_equal(assignment.eligible,good))
    profile = read('zone_profiles').sort_values('zone_id').filter(regex='^profile_')
    check('all 48 normalized profiles from raw day cubes', np.allclose(profile,fit,equal_nan=True))
    t = np.load(out/'unsupervised_transforms.npz', allow_pickle=False)
    mu, sigma = fit[good].mean(0), fit[good].std(0)
    check('scaler fit mean and population SD',np.allclose(mu,t['scaler_mean']) and np.allclose(sigma,t['scaler_scale']))
    scaled = (fit[good]-mu)/sigma
    comp = t['pca_components']
    points = (scaled-t['pca_mean']) @ comp.T
    var = np.linalg.svd(scaled-scaled.mean(0),compute_uv=False)**2
    check('PCA eigenvalues and minimum dimension for 90 percent',np.allclose(var[:len(comp)]/var.sum(),read('pca_variance').explained_variance_ratio) and len(comp)==1+np.searchsorted(var.cumsum()/var.sum(),.9))
    centers = t['cluster_centers']
    labs = assignment.loc[good,'cluster'].to_numpy()
    nearest = lambda x: np.linalg.norm(x[:,None]-centers[None,:],axis=2).argmin(1)
    check('fit assignments nearest saved center', np.array_equal(nearest(points),labs))
    summary=json.loads((out/'patterns_summary.json').read_text())
    check('selected silhouette from pairwise distances',np.isclose(silhouette(points,labs),summary['selected_silhouette']))
    overlap = good & np.isfinite(later[:,0])
    future = nearest(((later[overlap]-mu)/sigma-t['pca_mean']) @ comp.T)
    check('comparison labels, population and ARI',np.array_equal(future,assignment.loc[overlap,'comparison_cluster']) and assignment.loc[~overlap,'comparison_cluster'].isna().all() and overlap.sum()==summary['temporal_comparison_zones'] and np.isclose(ari(assignment.loc[overlap,'cluster'],future),summary['ari_temporal_comparison']))
    seeds = read('seed_cluster_labels').set_index('zone_id')
    stability = read('stability')
    check('all seed ARIs by contingency pair counts', all(np.isclose(ari(seeds[str(row.seed_a)],seeds[str(row.seed_b)]),row.ari) for row in stability.itertuples()))
    inter = read('cluster_interpretation')
    for r in inter.itertuples():
        group = fit[good][labs==r.cluster].mean(0).reshape(2,24)
        vols = assignment.loc[assignment.cluster.eq(r.cluster),'fit_pickups']
        check(f'group {r.cluster} size, peak, median, night and weekend shares',r.zones==len(vols) and r.peak_hour==group.mean(0).argmax() and r.median_fit_pickups==vols.median() and np.isclose(r.night_share,group[:,:6].sum()) and np.isclose(r.weekend_shape_share,group[1].sum()))
    ref = (count[:,168:-168]+count[:,:-336])/2
    dev = (count[:,336:]-ref)/np.sqrt(ref+1)
    top = read('anomaly_candidates')
    at = pd.to_datetime(top.hour).to_numpy(dtype='datetime64[h]')-np.datetime64('2024-01-01T00','h')
    row,col = top.zone_id.to_numpy()-1,at.astype(int)-336
    check('top 20 demand scores and lag values, complete risk set', len(top)==20 and not top.duplicated(['zone_id','hour']).any() and (col>=0).all() and np.allclose(np.sort(abs(dev).ravel())[-20:][::-1],abs(top.deviation_score)) and np.allclose(top.deviation_score,dev[row,col]) and np.allclose(top.lag_168h,count[row,col+168]) and np.allclose(top.lag_336h,count[row,col]))
    mins = (d.tpep_dropoff_datetime-d.tpep_pickup_datetime).dt.total_seconds().to_numpy()/60
    dist=d.trip_distance.to_numpy()
    speed = np.divide(60*dist,mins,out=np.full_like(mins,np.nan),where=(mins>0)&(dist>=0)&np.isfinite(dist)&np.isfinite(mins))
    totals={'pickup_outside_january':int((~jan).sum()),'nonpositive_duration':int((mins<=0).sum()),'speed_gt_80mph':int((speed>80).sum()),'negative_fare':int((d.fare_amount<0).sum()),'fare_gt_200':int((d.fare_amount>200).sum())}
    check('all five trip anomaly totals over raw population',read('trip_anomaly_summary').set_index('rule')['count'].to_dict()==totals)
    if args.original:
        samples=read('trip_anomaly_candidates')
        idx=samples.source_row_index.to_numpy()
        check('original trip examples point to the reported raw values',np.allclose(samples.fare_amount,d.fare_amount.to_numpy()[idx]) and np.allclose(samples.speed_mph,speed[idx],equal_nan=True) and np.allclose(samples.duration_min,mins[idx],equal_nan=True))
    if not args.original:
        check('published grouped anomaly bands conserve each rule',read('trip_anomaly_candidates').groupby('rule').source_rows.sum().to_dict()==totals)
        check('inventory lists every panel and profile field individually',set(p.columns).union(profile.columns)<=set(read('feature_inventory').feature))
        cfg=json.loads((root/'configs/phase2.json').read_text())
        # Refit from the raw cube; compare partitions without depending on numeric label order.
        dense=assignment.fit_pickups.ge(cfg['low_volume_threshold']).to_numpy()
        for mask, filename in [(good,'k_selection'),(dense,'volume_sensitivity')]:
            z=PCA(n_components=.9,svd_solver='full').fit_transform(StandardScaler().fit_transform(fit[mask]))
            for r in read(filename).itertuples():
                model=KMeans(n_clusters=r.k,n_init=cfg['n_init'],random_state=cfg['seed']).fit(z)
                check(f'{filename} independent k={r.k} silhouette and group support', np.isclose(silhouette(z,model.labels_),r.silhouette) and np.bincount(model.labels_).min()==r.min_cluster_size)
    print(json.dumps({'status':'PASS','checks':passed,'count':len(passed),'demand_scored_cells':dev.size,'trip_rules':totals},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',default='.')
    parser.add_argument('--input',required=True)
    parser.add_argument('--original',action='store_true')
    with threadpool_limits(limits=1):
        run(parser.parse_args())

