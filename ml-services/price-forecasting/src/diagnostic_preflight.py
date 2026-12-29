"""Offline, unqualified source-native membership only. Never authorize modelling.
The bounded cohort was chosen before inspecting validation/holdout data.
"""
import hashlib, json
from pathlib import Path
import pandas as pd
from forecast_data import KEY, DATE, PRICE, prepare, HORIZONS, FEATURES

ROOT=Path(__file__).resolve().parents[1]

def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def run(root=ROOT):
    prepared=root/'data/prepared'; src=prepared/'maharashtra_wheat_audit.csv'
    rows=pd.read_csv(src,dtype={k:str for k in KEY},keep_default_na=False,na_values={'Min_Price':[''],'Max_Price':[''],'Modal_Price':['']})
    rows[DATE]=pd.to_datetime(rows[DATE],errors='raise')
    for c in KEY: rows[c]=rows[c].replace('',pd.NA)
    history=rows.loc[rows[DATE].dt.year.le(2023)]
    mapping=history[KEY].dropna().drop_duplicates().sort_values(KEY).reset_index(drop=True)
    mapping['series_id']=mapping[KEY].apply(lambda r:hashlib.sha256(json.dumps(list(r),ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),axis=1)
    mapping['unit']='UNVERIFIED_SOURCE_NATIVE'
    assert mapping.series_id.is_unique
    history_all=rows.loc[rows[DATE].dt.year.le(2025)]
    exact=history_all.duplicated(KEY+[DATE,'Min_Price','Max_Price',PRICE]).sum(); unique=history_all.drop_duplicates(KEY+[DATE,'Min_Price','Max_Price',PRICE]); conflicts=unique.duplicated(KEY+[DATE],keep=False).sum()
    frame,eligible,audit=prepare(history_all,mapping,diagnostic_only=True)
    membership=['series_id','origin','target_week','horizon','split']
    files={'provisional_series.csv':mapping,'provisional_eligible.csv':eligible,'provisional_split_manifest.csv':frame[membership]}
    for name,data in files.items():
        path=prepared/name; content=data.to_csv(index=False,lineterminator='\n',float_format='%.10f').encode()
        if path.exists(): assert path.read_bytes()==content, 'Existing provisional membership changed: '+name
        else: path.write_bytes(content)
    counts=[{'horizon':int(h),'split':split,'rows':int(len(g)),'series':int(g.series_id.nunique())} for (h,split),g in frame.groupby(['horizon','split'])]
    report={'status':'UNQUALIFIED - provisional membership only; unit, rights and aggregation not approved, no training or holdout metrics','scope':'Maharashtra Wheat, exact reported state/district/market/commodity/code/variety/grade; no alias merging','cohort_rows':len(rows),'cohort_2022_25_rows':len(history_all),'cohort_distinct_exact_series':len(rows[KEY].drop_duplicates()),'cohort_missing_keys':int(rows[KEY].isna().any(axis=1).sum()),'cohort_exact_duplicate_rows_2022_25':int(exact),'cohort_conflicting_rows_2022_25_after_exact_dedup':int(conflicts),'training_period_series':len(mapping),'training_eligible_series':len(eligible),'counts':counts,'audit_after_training_series_filter':audit,'source_manifest_sha256':digest(root/'source_manifest.json'),'preprocessing_sha256':digest(root/'src/forecast_data.py'),'cohort_sha256':digest(src),'sha256':{f:digest(prepared/f) for f in files}}
    (root/'reports/provisional_preflight.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,indent=2));return report

if __name__=='__main__':run()
