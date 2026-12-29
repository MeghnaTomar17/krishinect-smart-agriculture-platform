"""Streaming annual metadata/quality audit and bounded offline cohort extract.
No source-rights approval, no training, and no unit inference occur here.
Run with pyarrow installed, pandas/NumPy not required.
"""
import csv, json, hashlib
from pathlib import Path
import pyarrow.compute as pc
import pyarrow.parquet as pq

KEY=['State','District','Market','Commodity','Commodity_Code','Variety','Grade']
COLS=KEY+['Arrival_Date','Min_Price','Max_Price','Modal_Price']
ROOT=Path(__file__).resolve().parents[1]

def run(root=ROOT):
    manifest=json.loads((root/'source_manifest.json').read_text(encoding='utf-8-sig')); raw=root/'data/raw'/manifest['source']
    dest=root/'data/prepared'; dest.mkdir(parents=True,exist_ok=True); result=[]
    cohort_path=dest/'maharashtra_wheat_audit.csv'; tmp=cohort_path.with_suffix('.tmp')
    with tmp.open('w',newline='',encoding='utf-8') as fp:
        out=csv.DictWriter(fp,fieldnames=COLS);out.writeheader()
        for name,spec in manifest['files'].items():
            path=raw/name
            with path.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
            assert path.stat().st_size==spec['bytes'] and digest==spec['sha256'],name
            spec['local_sha256']=digest
            pf=pq.ParquetFile(path); assert set(COLS)==set(pf.schema_arrow.names),name
            stats={'file':name,'rows':pf.metadata.num_rows,'sha256':digest,'missing':dict.fromkeys(COLS,0),'invalid_price_rows':0,'cohort_rows':0,'schema':str(pf.schema_arrow)}
            lo=hi=None; states=set(); commodities=set(); dates=set()
            for b in pf.iter_batches(batch_size=100000,columns=COLS):
                a={c:b.column(c) for c in COLS}
                for c in COLS: stats['missing'][c]+=a[c].null_count
                states.update(pc.unique(a['State']).to_pylist()); commodities.update(pc.unique(a['Commodity']).to_pylist()); dates.update(pc.unique(a['Arrival_Date']).to_pylist())
                minimum,maximum=pc.min_max(a['Arrival_Date']).as_py().values(); lo=minimum if lo is None else min(lo,minimum); hi=maximum if hi is None else max(hi,maximum)
                valid=pc.and_kleene(pc.and_kleene(pc.is_finite(a['Min_Price']),pc.is_finite(a['Max_Price'])),pc.is_finite(a['Modal_Price']))
                for condition in [pc.greater(a['Modal_Price'],0),pc.greater_equal(a['Min_Price'],0),pc.less_equal(a['Min_Price'],a['Modal_Price']),pc.less_equal(a['Modal_Price'],a['Max_Price'])]: valid=pc.and_kleene(valid,condition)
                stats['invalid_price_rows']+=pc.sum(pc.cast(pc.invert(pc.fill_null(valid,False)),'int64')).as_py()
                mask=pc.and_kleene(pc.equal(a['State'],'Maharashtra'),pc.equal(a['Commodity'],'Wheat')); selected=b.filter(mask);stats['cohort_rows']+=selected.num_rows;out.writerows(selected.to_pylist())
            year=int(name[-12:-8]); assert lo.year==hi.year==year and stats['missing']['Arrival_Date']==0
            stats.update(start=str(lo),end=str(hi),distinct_report_dates=len(dates),states=len(states),commodities=len(commodities)); result.append(stats);print(name,stats['rows'],lo,hi,'cohort',stats['cohort_rows'],flush=True)
    tmp.replace(cohort_path)
    (root/'source_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    (root/'reports').mkdir(exist_ok=True); (root/'reports/annual_source_audit.json').write_text(json.dumps({'annual':result,'cohort':'Maharashtra Wheat, diagnostic only; no unit/rights certification','total_rows':sum(a['rows'] for a in result)},indent=2)+'\n',encoding='utf-8')
    return result

if __name__=='__main__': run()
