"""Pure, bounded weekly feature preparation; never infer price units."""
import numpy as np
import pandas as pd

KEY = ['State','District','Market','Commodity','Commodity_Code','Variety','Grade']
DATE = 'Arrival_Date'
PRICE = 'Modal_Price'
FEATURES = ['last','lag2','lag4','lag52','mean4','mean12','sin_week','cos_week']
HORIZONS = (1, 2, 4)


def prepare(rows, mapping, min_train_weeks=60, min_coverage=.75, *, diagnostic_only=False):
    """mapping is an independently approved exact KEY-to-series/unit table.

    Weekly median of observed daily modal prices, not transaction-weighted.
    All inputs use data no later than previous completed Sunday (one-week lag).
    No interpolation, and exact calendar joins rather than row-order shifts.
    """
    assert not mapping.duplicated(KEY).any() and mapping.series_id.is_unique
    assert mapping.unit.notna().all() and mapping.unit.nunique() == 1
    if not diagnostic_only and mapping.unit.str.startswith('UNVERIFIED').any():
        raise ValueError('Unverified price unit; diagnostic membership only')
    assert not mapping[KEY].isna().any().any()
    rows = rows.dropna(subset=KEY+[DATE]).copy()
    rows[DATE] = pd.to_datetime(rows[DATE], errors='raise').dt.normalize()
    rows = rows.merge(mapping[KEY+['series_id','unit']], on=KEY, how='inner', validate='many_to_one')
    rows = rows.drop_duplicates(KEY+[DATE,'Min_Price','Max_Price',PRICE])
    conflict = rows.duplicated(KEY+[DATE], keep=False)
    valid = np.isfinite(rows[['Min_Price','Max_Price',PRICE]]).all(axis=1) & rows[PRICE].gt(0) & rows.Min_Price.ge(0) & rows.Min_Price.le(rows[PRICE]) & rows[PRICE].le(rows.Max_Price)
    rows = rows.loc[~conflict & valid].copy()
    rows['week'] = rows[DATE].dt.to_period('W-SUN').dt.end_time.dt.normalize()
    weekly = rows.groupby(['series_id','week'])[PRICE].agg(['median','count']).reset_index()
    # At least 3 reporting days per weekly target/feature; no fabricated prices.
    weekly.loc[weekly['count']<3,'median'] = np.nan
    parts=[]; eligible=[]
    for series, data in weekly.groupby('series_id',sort=True):
        s=data.set_index('week')['median'].reindex(pd.date_range('2022-01-02','2025-12-28',freq='W-SUN'))
        train=s.loc[:'2023-12-31']; count=int(train.count())
        scale=float(train.diff().abs().mean())
        if count<min_train_weeks or count/len(train)<min_coverage or not np.isfinite(scale) or scale<=0: continue
        eligible.append({'series_id':series,'training_weeks':count,'training_coverage':count/len(train),'mase_scale':scale})
        past=s.shift(1); base=pd.DataFrame({'last':past,'lag2':s.shift(2),'lag4':s.shift(4),'lag52':s.shift(52),'mean4':past.rolling(4,min_periods=4).mean(),'mean12':past.rolling(12,min_periods=10).mean(),'ses':past.ewm(alpha=.3,adjust=False,ignore_na=True).mean()})
        base['sin_week']=np.sin(2*np.pi*base.index.isocalendar().week.astype(float)/52.18); base['cos_week']=np.cos(2*np.pi*base.index.isocalendar().week.astype(float)/52.18)
        for h in HORIZONS:
            a=base.assign(target=s.shift(-h),seasonal=s.shift(52-h),series_id=series,horizon=h,mase_scale=scale).dropna(subset=FEATURES+['ses','seasonal','target'])
            a['origin']=a.index; a['target_week']=a.index+pd.to_timedelta(7*h,unit='D')
            a['split']=np.select([a.target_week.dt.year<=2023,a.target_week.dt.year==2024],['train','validation'],default='test')
            origin_split=np.select([a.origin.dt.year<=2023,a.origin.dt.year==2024],['train','validation'],default='test')
            parts.append(a.loc[a.split.eq(origin_split)].reset_index(drop=True))
    if not parts: raise ValueError('No training-eligible series; review cadence and measured source')
    frame=pd.concat(parts,ignore_index=True).sort_values(['horizon','series_id','origin']).reset_index(drop=True)
    assert not frame.duplicated(['series_id','origin','horizon']).any()
    assert (frame.target_week-frame.origin).dt.days.eq(frame.horizon*7).all()
    return frame,pd.DataFrame(eligible),{'contradictory_rows':int(conflict.sum()),'invalid_rows':int((~valid).sum())}


def metrics(data, predictions):
    error=np.asarray(predictions)-data.target.to_numpy()
    assert len(error)==len(data) and np.isfinite(error).all()
    return {'n':len(error),'mae':float(np.abs(error).mean()),'rmse':float(np.sqrt(np.square(error).mean())), 'mase':float((np.abs(error)/data.mase_scale.to_numpy()).mean()),'bias':float(error.mean())}
