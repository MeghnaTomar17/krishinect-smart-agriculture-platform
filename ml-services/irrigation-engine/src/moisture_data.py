"""Measured next-day moisture feature generation. No fitted preprocessing or interpolation."""
import pandas as pd
import numpy as np
FEATURES=['SM_5cm','SM_50cm','rain','lag50','lag5','mean50_7','sin_doy','cos_doy']

def prepare(raw, years=range(2016,2026)):
    parts=[]
    for y in years:
        d=pd.read_csv(raw/f'{y}_V1.csv',usecols=['timestamp','SM_5cm','SM_50cm','Precipitation'])
        d['timestamp']=pd.to_datetime(d.timestamp,errors='raise')
        assert d.timestamp.dt.year.eq(y).all() and not d.timestamp.duplicated().any()
        assert (d.timestamp.dt.minute%15==0).all() and (d.timestamp.dt.second==0).all()
        parts.append(d)
    d=pd.concat(parts,ignore_index=True).sort_values('timestamp')
    assert not d.timestamp.duplicated().any()
    for c in ['SM_5cm','SM_50cm']:
        d[c]=pd.to_numeric(d[c],errors='coerce').where(lambda x:x.between(0,100))
    d['Precipitation']=pd.to_numeric(d.Precipitation,errors='coerce').where(lambda x:np.isfinite(x)&x.ge(0))
    d['day']=d.timestamp.dt.normalize()
    g=d.groupby('day')
    daily=g[['SM_5cm','SM_50cm']].mean(); counts=g[['SM_5cm','SM_50cm']].count()
    # 75% of 96 slots at each depth; precipitation requires a complete day.
    daily=daily.where(counts>=72); daily['rain']=g.Precipitation.sum(min_count=96)
    daily=daily.asfreq('D'); daily['lag50']=daily.SM_50cm.shift(1); daily['lag5']=daily.SM_5cm.shift(1)
    daily['mean50_7']=daily.SM_50cm.rolling(7,min_periods=5).mean()
    daily['sin_doy']=np.sin(2*np.pi*daily.index.dayofyear/365.25); daily['cos_doy']=np.cos(2*np.pi*daily.index.dayofyear/365.25)
    daily['target']=daily.SM_50cm.shift(-1); daily['target_day']=daily.index+pd.Timedelta(days=1)
    frame=daily.dropna(subset=FEATURES+['target']).reset_index(); frame=frame.rename(columns={'day':'origin'})
    frame['split']=np.select([frame.target_day.dt.year<=2021,frame.target_day.dt.year<=2023],['train','validation'],default='test')
    # Exclude across-boundary origins from earlier split; target day dictates split.
    frame=frame.loc[frame.origin.dt.year.map(lambda y:'train' if y<=2021 else 'validation' if y<=2023 else 'test').eq(frame.split)]
    return frame
