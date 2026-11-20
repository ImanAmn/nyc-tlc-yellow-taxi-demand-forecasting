"""Fit zone profiles on Jan 1-21 only; later days are descriptive comparison."""
import argparse,json,itertools
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score,adjusted_rand_score
from threadpoolctl import threadpool_limits

def profiles(p,zones):
    means=p.groupby(['zone_id','weekend','hour_of_day']).pickup_count.mean().unstack(['weekend','hour_of_day'])
    keys=pd.MultiIndex.from_product([[0,1],range(24)])
    means=means.reindex(index=zones,columns=keys,fill_value=0).fillna(0)
    means.columns=[f'profile_w{w}_h{h:02d}' for w,h in keys]
    total=means.sum(axis=1)
    return means.div(total.where(total>0),axis=0),total

def main(args):
    c=json.loads(Path(args.config).read_text());out=Path(c['output']);fig=Path(c['figures']);fig.mkdir(parents=True,exist_ok=True)
    p=pd.read_parquet(out/'zone_hour_panel.parquet');zones=sorted(p.zone_id.unique())
    fit=p.loc[p.window.eq('fit')];later=p.loc[p.window.eq('comparison')]
    X,total=profiles(fit,zones);eligible=X.notna().all(axis=1)
    volume=fit.groupby('zone_id').pickup_count.sum().reindex(zones,fill_value=0)
    X.assign(fit_pickups=volume,eligible=eligible,low_volume=volume.lt(c['low_volume_threshold'])).to_csv(out/'zone_profiles.csv',index_label='zone_id')
    scaler=StandardScaler();scaled=scaler.fit_transform(X.loc[eligible]);pca=PCA(n_components=c['pca_variance'],svd_solver='full');Z=pca.fit_transform(scaled)
    assert Z.shape[1]>=2,'Need two retained PCs for requested visualization'
    const=[X.columns[i] for i,v in enumerate(scaler.var_) if v==0]
    pd.DataFrame({'component':np.arange(1,len(pca.explained_variance_ratio_)+1),'explained_variance_ratio':pca.explained_variance_ratio_,'cumulative_variance':np.cumsum(pca.explained_variance_ratio_)}).to_csv(out/'pca_variance.csv',index=False)
    pd.DataFrame(pca.components_,columns=X.columns).to_csv(out/'pca_loadings.csv',index_label='component_zero_based')
    pd.DataFrame({'feature':X.columns,'mean':scaler.mean_,'scale':scaler.scale_,'variance':scaler.var_}).to_csv(out/'profile_scaler.csv',index=False)
    scores=[];models={}
    for k in c['k_values']:
        model=KMeans(n_clusters=k,n_init=c['n_init'],random_state=c['seed']).fit(Z);models[k]=model
        scores.append({'k':k,'silhouette':float(silhouette_score(Z,model.labels_)),'inertia':float(model.inertia_),'min_cluster_size':int(np.bincount(model.labels_).min()),'fit_zones':len(Z)})
    score = pd.DataFrame(scores)
    support = int(np.ceil(c['minimum_cluster_fraction'] * len(Z)))
    score['meets_support'] = score.min_cluster_size >= support
    supported = score.loc[score.meets_support]
    if supported.empty:
        raise ValueError('No candidate k meets the configured group support threshold')
    k = int(supported.sort_values(['silhouette', 'k'], ascending=[False, True]).iloc[0].k)
    model = models[k]
    labels = model.labels_
    score['selected'] = score.k.eq(k)
    score.to_csv(out/'k_selection.csv', index=False)

    # Fit-only sensitivity: refit all transforms after omitting sparse profiles.
    dense = X.loc[volume.ge(c['low_volume_threshold']) & eligible]
    dense_scaled = StandardScaler().fit_transform(dense)
    dense_pca = PCA(n_components=c['pca_variance'], svd_solver='full')
    dense_z = dense_pca.fit_transform(dense_scaled)
    same_zones = X.loc[eligible].index.isin(dense.index)
    sensitivity = []
    for candidate in c['k_values']:
        refit = KMeans(n_clusters=candidate, n_init=c['n_init'], random_state=c['seed']).fit(dense_z)
        sizes = np.bincount(refit.labels_)
        sensitivity.append({
            'k': candidate, 'fit_zones': len(dense), 'minimum_fit_pickups': c['low_volume_threshold'],
            'components': dense_z.shape[1], 'silhouette': silhouette_score(dense_z, refit.labels_),
            'min_cluster_size': sizes.min(), 'sorted_sizes': ','.join(map(str, sorted(sizes))),
            'ari_vs_all_fit_on_shared_zones': adjusted_rand_score(models[candidate].labels_[same_zones], refit.labels_)
        })
    pd.DataFrame(sensitivity).to_csv(out/'volume_sensitivity.csv', index=False)
    runs={seed:KMeans(n_clusters=k,n_init=c['n_init'],random_state=seed).fit_predict(Z) for seed in c['stability_seeds']}
    pd.DataFrame(runs,index=X.loc[eligible].index).to_csv(out/'seed_cluster_labels.csv',index_label='zone_id')
    stable=[{'seed_a':a,'seed_b':b,'ari':float(adjusted_rand_score(runs[a],runs[b]))} for a,b in itertools.combinations(c['stability_seeds'],2)]
    pd.DataFrame(stable).to_csv(out/'stability.csv',index=False)
    assign=pd.DataFrame({'zone_id':zones,'fit_pickups':volume.values,'eligible':eligible.values,'low_volume':volume.lt(c['low_volume_threshold']).values,'cluster':-1})
    assign.loc[eligible.values,'cluster']=labels;assign['status']=np.where(assign.eligible,'clustered','no fit-window activity')
    XL,TL=profiles(later,zones);overlap=eligible & XL.notna().all(axis=1)
    laterZ=pca.transform(scaler.transform(XL.loc[overlap]));laterlabels=model.predict(laterZ)
    assign['comparison_cluster']=pd.Series(index=assign.index,dtype=float)
    assign.loc[overlap.values,'comparison_cluster']=laterlabels
    assign.to_csv(out/'cluster_assignments.csv',index=False)
    temporal_ari=float(adjusted_rand_score(assign.loc[overlap.values,'cluster'],laterlabels))
    centroid=[];hour_profiles=[]
    for lab in range(k):
        ids=X.loc[eligible].index[labels==lab];center=X.loc[ids].mean().to_numpy().reshape(2,24);allhours=center.mean(axis=0);peak=int(allhours.argmax())
        period='overnight' if peak<6 else 'morning' if peak<12 else 'afternoon' if peak<17 else 'evening'
        representatives=assign[assign.zone_id.isin(ids)].sort_values('fit_pickups',ascending=False).zone_id.head(4).astype(str).tolist()
        centroid.append({'cluster':lab,'name':f'Cluster {lab}: {period} peak','zones':len(ids),'peak_hour':peak,'night_share':float(center[:,:6].sum()),'weekend_shape_share':float(center[1].sum()),'median_fit_pickups':float(volume.loc[ids].median()),'low_volume_zones':int(volume.loc[ids].lt(c['low_volume_threshold']).sum()),'representative_zone_ids':', '.join(representatives)})
        for w in range(2):
            for h in range(24):hour_profiles.append({'cluster':lab,'weekend':w,'hour':h,'mean_shape':float(center[w,h])})
    interp=pd.DataFrame(centroid);interp.to_csv(out/'cluster_interpretation.csv',index=False);hp=pd.DataFrame(hour_profiles);hp.to_csv(out/'cluster_hour_profiles.csv',index=False)
    pd.DataFrame({'zone_id':X.loc[eligible].index,'PC1':Z[:,0],'PC2':Z[:,1],'cluster':labels}).to_csv(out/'pca_coordinates.csv',index=False)
    # Persist learned numeric transforms as portable arrays; no pickle/untrusted executable state.
    np.savez(out/'unsupervised_transforms.npz',scaler_mean=scaler.mean_,scaler_scale=scaler.scale_,pca_mean=pca.mean_,pca_components=pca.components_,cluster_centers=model.cluster_centers_,eligible_zone_ids=X.loc[eligible].index.to_numpy())
    a=p[['zone_id','hour','pickup_count','lag_168h']].copy();a['lag_336h']=p.groupby('zone_id').pickup_count.shift(336)
    a['past_same_weekhour_mean']=a[['lag_168h','lag_336h']].mean(axis=1).where(a.lag_168h.notna()&a.lag_336h.notna())
    a['deviation_score']=(a.pickup_count-a.past_same_weekhour_mean)/np.sqrt(a.past_same_weekhour_mean+1)
    a['comparison_only']=a.hour.ge(c['fit_end_exclusive'])
    anomalies=a.dropna().sort_values('deviation_score',key=lambda x:x.abs(),ascending=False).head(20).copy()
    anomalies['interpretation']='unusual reported demand; may reflect reporting artifacts or real activity; no external event confirmation'
    anomalies.to_csv(out/'anomaly_candidates.csv',index=False)
    summary={'fit_window':'2024-01-01 <= pickup < 2024-01-22','comparison_window':'2024-01-22 <= pickup < 2024-02-01','eligible_zones':int(eligible.sum()),'zero_activity_fit_zones':int((~eligible).sum()),'low_volume_fit_zones':int(volume.lt(c['low_volume_threshold']).sum()),'low_volume_threshold_pickups':c['low_volume_threshold'],'constant_profile_features':const,'retained_components':Z.shape[1],'retained_variance':float(pca.explained_variance_ratio_.sum()),'pc1_variance':float(pca.explained_variance_ratio_[0]),'pc2_variance':float(pca.explained_variance_ratio_[1]),'minimum_cluster_zones':support,'selected_k':k,'selected_silhouette':float(score.set_index('k').loc[k,'silhouette']),'ari_seed_mean':float(pd.DataFrame(stable).ari.mean()),'ari_seed_min':float(pd.DataFrame(stable).ari.min()),'ari_seed_max':float(pd.DataFrame(stable).ari.max()),'ari_temporal_comparison':temporal_ari,'temporal_comparison_zones':int(overlap.sum()),'seed':c['seed'],'stability_seeds':c['stability_seeds'],'n_init':c['n_init'],'anomaly_count':len(anomalies),'interpretation':'Exploratory, retrospective zone activity shapes, not deployable forecasting labels; later window not used for k/scaler/PCA fitting.'}
    (out/'patterns_summary.json').write_text(json.dumps(summary,indent=2))
    plt.rcParams.update({'font.size':10})
    f, ax = plt.subplots(figsize=(7.2, 4.7))
    for group in range(k):
        mask = labels == group
        ax.scatter(Z[mask, 0], Z[mask, 1], color=f'C{group}', label=f'C{group}', s=22, alpha=.8)
    ax.set(xlabel=f'PC1 ({summary["pc1_variance"]:.1%})', ylabel=f'PC2 ({summary["pc2_variance"]:.1%})', title='Zone demand shapes, January 1-21')
    ax.legend(title='Cluster')
    f.tight_layout()
    f.savefig(fig/'pca_zones.png', dpi=170)
    plt.close(f)
    f, ax = plt.subplots(figsize=(6.8, 3.8))
    ax.plot(score.k, score.silhouette, 'o-', color='#737c84', label='All candidates')
    ax.scatter([k], [summary['selected_silhouette']], s=85, color='#00664f', label=f'Selected (minimum {support} zones)')
    ax.set(xlabel='Number of clusters', ylabel='Mean silhouette', xticks=c['k_values'])
    ax.legend()
    f.tight_layout()
    f.savefig(fig/'k_selection.png', dpi=170)
    plt.close(f)
    f,axes=plt.subplots(1,2,figsize=(10,3.7),sharey=True)
    for w,ax in enumerate(axes):
        for lab in range(k):
            v=hp[(hp.cluster==lab)&(hp.weekend==w)];ax.plot(v.hour,v.mean_shape,label=f'C{lab}')
        ax.set(xlabel='Hour',title='Weekend' if w else 'Weekday',xticks=[0,6,12,18,23]);ax.legend(fontsize=8)
    axes[0].set_ylabel('Mean normalized shape');f.tight_layout();f.savefig(fig/'cluster_profiles.png',dpi=170);plt.close(f)
    f,ax=plt.subplots(figsize=(7,3.7));ax.bar(np.arange(1,len(anomalies)+1),anomalies.deviation_score);ax.set(xticks=[1,5,10,15,20],xlabel='Candidate rank (absolute deviation)',ylabel='(count - past mean) / sqrt(mean+1)',title='Demand anomaly candidates (heuristic, not p-values)');f.tight_layout();f.savefig(fig/'anomaly_candidates.png',dpi=170);plt.close(f)
    print(json.dumps(summary,indent=2));print(interp.to_string(index=False))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--config',default='configs/phase2.json')
    with threadpool_limits(limits=1):main(parser.parse_args())
