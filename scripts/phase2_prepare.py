"""Reproducible January panel, past-only features and source anomaly candidates."""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from phase2_verify_data import verify

def features(panel):
    p=panel.sort_values(['zone_id','hour']).copy()
    p['hour_of_day']=p.hour.dt.hour;p['weekday']=p.hour.dt.dayofweek
    p['weekend']=(p.weekday>=5).astype('int8');p['month']=p.hour.dt.month
    for name,period in [('hour_of_day',24),('weekday',7)]:
        p[name+'_sin']=np.sin(2*np.pi*p[name]/period);p[name+'_cos']=np.cos(2*np.pi*p[name]/period)
    g=p.groupby('zone_id',sort=False)['pickup_count']
    for lag in [1,24,168]:
        p[f'lag_{lag}h']=g.shift(lag);p[f'missing_lag_{lag}h']=p[f'lag_{lag}h'].isna().astype('int8')
    for window in [24,168]:
        for stat in ['mean','std']:
            p[f'past_{window}h_{stat}']=g.transform(lambda s:getattr(s.shift(1).rolling(window,min_periods=window),stat)())
        p[f'missing_past_{window}h']=p[f'past_{window}h_mean'].isna().astype('int8')
    p['past_zone_mean']=g.transform(lambda s:s.shift(1).expanding(min_periods=1).mean())
    p['missing_past_zone_mean']=p.past_zone_mean.isna().astype('int8')
    return p

def main(args):
    c=json.loads(Path(args.config).read_text());out=Path(c['output']);out.mkdir(parents=True,exist_ok=True)
    provenance=verify(args.input);(out/'data_provenance.json').write_text(json.dumps(provenance,indent=2))
    d=pd.read_parquet(args.input, columns=['tpep_pickup_datetime','tpep_dropoff_datetime','PULocationID','fare_amount','trip_distance'])
    jan=d.tpep_pickup_datetime.ge(c['start'])&d.tpep_pickup_datetime.lt(c['end_exclusive'])
    zone=d.PULocationID.between(c['zone_min'],c['zone_max']);pop=d.loc[jan&zone]
    counts=pop.groupby([pop.PULocationID,pop.tpep_pickup_datetime.dt.floor('h')]).size()
    hours=pd.date_range(c['start'],c['end_exclusive'],freq='h',inclusive='left')
    idx=pd.MultiIndex.from_product([range(c['zone_min'],c['zone_max']+1),hours],names=['zone_id','hour'])
    panel=counts.reindex(idx,fill_value=0).rename('pickup_count').reset_index()
    panel=features(panel)
    # Diagnostic coverage flags use the retrospective file, not operational predictors.
    panel['zero_recorded_pickups']=panel.pickup_count.eq(0)
    panel['city_hour_has_records']=panel.hour.map(panel.groupby('hour').pickup_count.sum()).gt(0)
    panel['zone_has_any_january_record']=panel.zone_id.map(panel.groupby('zone_id').pickup_count.sum()).gt(0)
    panel['reporting_completeness']='unverified'
    panel['window']=np.where(panel.hour.lt(c['fit_end_exclusive']),'fit','comparison')
    panel.to_parquet(out/'zone_hour_panel.parquet',index=False)
    rows=[]
    def inv(name,definition,unit,missing,availability,role,rationale):
        rows.append(dict(feature=name,definition=definition,units=unit,missing_policy=missing,availability=availability,role=role,rationale=rationale))
    inv('zone_id','Selected TLC pickup ID 1-263','categorical ID','none','known before target hour','key','Spatial identity; not an ordinal numeric predictor')
    inv('hour','Target interval start tau, target is [tau,tau+1h)','NYC local timestamp','none','calendar known','key','One complete zone-hour grid')
    inv('pickup_count','Submitted pickup rows in this zone-hour','records','absent cells recorded as zero, not proof of true zero','after target hour ends and vendor reports arrive','target','Future-hour demand defined in PROJECT_CARD')
    for name, definition, units, rationale in [
        ('hour_of_day','Local clock hour 0-23','hour','Daily peak timing'),
        ('weekday','Monday=0 through Sunday=6','day index','Weekly activity schedule'),
        ('weekend','Saturday or Sunday','binary','Different weekend demand shape'),
        ('month','Calendar month 1-12','month index','Constant in January; excluded from fitting')]:
        inv(name, definition, units, 'none', 'known before target hour', 'calendar', rationale)
    for name, period in [('hour_of_day',24), ('weekday',7)]:
        for function in ('sin','cos'):
            inv(f'{name}_{function}', f'{function}(2*pi*{name}/{period})', 'unitless', 'none',
                'known before target hour', 'calendar', 'Continuous circular distance across cycle boundary')
    for lag in [1,24,168]:
        inv(f'lag_{lag}h',f'Zone count at tau-{lag}h','records','NaN before history exists; separate flag','after earlier hour completes; reporting delay unobserved','operational candidate','Past demand without future fare/dropoff fields')
        inv(f'missing_lag_{lag}h','Availability indicator for named lag','binary','none','same as lag','operational candidate','Do not equate unavailable history to zero')
    for w in [24,168]:
        for stat in ['mean','std']:
            inv(f'past_{w}h_{stat}',f'{stat} of counts in [tau-{w}h,tau); std uses ddof=1','records','NaN until full window; no blind imputation','past only, shifted before rolling','operational candidate','Recent level/variation')
        inv(f'missing_past_{w}h','Insufficient full rolling history','binary','none','past only','operational candidate','Explicit warm-up')
    inv('past_zone_mean','Expanding mean of earlier counts within zone','records','first hour NaN; flag','past only','operational candidate','Historical spatial demand level')
    inv('missing_past_zone_mean','No earlier zone-hour in file','binary','none','past only','operational candidate','Warm-up indicator')
    for name in ['zero_recorded_pickups','city_hour_has_records','zone_has_any_january_record','reporting_completeness','window']:
        inv(name,'Diagnostic panel coverage/scope flag','flag/label','none','some depend on full file; not operational inputs','retrospective diagnostic only','Recorded zero differs from verified absence of demand')
    for day_type in (0, 1):
        for hour in range(24):
            inv(f'profile_w{day_type}_h{hour:02d}', f'Mean count at hour {hour}, weekend indicator {day_type}, divided by sum of 48 hourly means',
                'proportion', 'undefined for zero fit activity', 'after fit window ends', 'descriptive clustering only',
                'Compares shape across zones with different pickup volumes')
    for name in ('lag_336h', 'past_same_weekhour_mean', 'deviation_score'):
        definition = {'lag_336h':'Count two weeks earlier', 'past_same_weekhour_mean':'Mean of 1- and 2-week lags',
                      'deviation_score':'(observed - past reference) / sqrt(reference + 1)'}[name]
        inv(name, definition, 'score' if name == 'deviation_score' else 'records', 'both lags required for scoring',
            'after target hour for score; reference uses completed hours', 'anomaly diagnostic', 'Highlights unusual recorded demand')
    pd.DataFrame(rows).to_csv(out/'feature_inventory.csv',index=False)
    duration=(d.tpep_dropoff_datetime-d.tpep_pickup_datetime).dt.total_seconds()/60
    valid=duration.gt(0)&np.isfinite(duration)&d.trip_distance.ge(0)&np.isfinite(d.trip_distance)
    speed=(d.trip_distance/(duration/60)).where(valid).replace([np.inf,-np.inf],np.nan)
    rules={'pickup_outside_january':~jan,'nonpositive_duration':duration.le(0),'speed_gt_80mph':speed.gt(80),'negative_fare':d.fare_amount.lt(0),'fare_gt_200':d.fare_amount.gt(200)}
    candidates=[];quality=[]
    for rule,mask in rules.items():
        quality.append({'rule':rule,'count':int(mask.sum()),'population':'all raw source rows','interpretation':'candidate; not proof of error or actual event'})
        # Publish grouped examples without individual timestamps, fares or row identifiers.
        if rule == 'pickup_outside_january':
            groups = d.loc[mask, 'tpep_pickup_datetime'].dt.strftime('%Y-%m')
            dimension = 'pickup month'
        elif rule in ('nonpositive_duration', 'speed_gt_80mph'):
            groups = pd.cut(duration[mask], [-np.inf, -1, 0, 1, 5, 30, np.inf]).astype(str)
            dimension = 'duration range (minutes)'
        else:
            groups = pd.cut(d.loc[mask, 'fare_amount'], [-np.inf, -100, -10, 0, 200, 500, np.inf]).astype(str)
            dimension = 'fare range (USD)'
        for band, number in groups.value_counts().items():
            candidates.append({'rule':rule, 'grouping':dimension, 'band':band, 'source_rows':int(number)})
    pd.DataFrame(candidates).to_csv(out/'trip_anomaly_candidates.csv',index=False)
    pd.DataFrame(quality).to_csv(out/'trip_anomaly_summary.csv',index=False)
    audit=dict(provenance,panel_rows=len(panel),unique_keys=int(panel[['zone_id','hour']].drop_duplicates().shape[0]),panel_sum=int(panel.pickup_count.sum()),zero_recorded_cells=int(panel.zero_recorded_pickups.sum()),zones_without_records=int((panel.groupby('zone_id').pickup_count.sum()==0).sum()),city_hours_without_records=int((panel.groupby('hour').pickup_count.sum()==0).sum()),missing_policy='No mean-imputation. Lags and rolling warm-up retained as NaN with flags.',time_interpretation='Naive NYC local January timestamps; no January DST transition; vendor delay unavailable.')
    (out/'population_audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--config',default='configs/phase2.json');main(p.parse_args())
