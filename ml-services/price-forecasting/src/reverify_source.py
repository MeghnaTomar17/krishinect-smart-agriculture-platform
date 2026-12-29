"""Read-only streaming re-audit. The bounded wheat cohort alone is retained in memory."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import pyarrow.compute as pc
import pyarrow.parquet as pq
from audit_source import COLS, KEY, ROOT


def run(root=ROOT):
    manifest=json.loads((root/'source_manifest.json').read_text(encoding='utf-8-sig'))
    prior=json.loads((root/'reports/annual_source_audit.json').read_text())
    raw=root/'data/raw'/manifest['source']
    result=[]
    records=Counter()
    groups=defaultdict(set)
    for name,spec in manifest['files'].items():
        path=raw/name
        with path.open('rb') as f:
            digest=hashlib.file_digest(f,'sha256').hexdigest()
        if path.stat().st_size!=spec['bytes'] or digest!=spec['sha256']:
            raise ValueError(f'Source mismatch: {name}')
        pf=pq.ParquetFile(path)
        if set(pf.schema_arrow.names)!=set(COLS):
            raise ValueError(f'Schema mismatch: {name}')
        stats={'file':name,'rows':pf.metadata.num_rows,'bytes':path.stat().st_size,'sha256':digest,'schema':str(pf.schema_arrow),'missing':dict.fromkeys(COLS,0),'invalid_price_rows':0,'cohort_rows':0}
        dates=set(); states=set(); commodities=set()
        for batch in pf.iter_batches(batch_size=100000, columns=COLS):
            a={c:batch.column(c) for c in COLS}
            for c in COLS: stats['missing'][c]+=a[c].null_count
            dates.update(pc.unique(a['Arrival_Date']).to_pylist())
            states.update(pc.unique(a['State']).to_pylist())
            commodities.update(pc.unique(a['Commodity']).to_pylist())
            valid=pc.and_kleene(pc.and_kleene(pc.is_finite(a['Min_Price']),pc.is_finite(a['Max_Price'])),pc.is_finite(a['Modal_Price']))
            for condition in (pc.greater(a['Modal_Price'],0),pc.greater_equal(a['Min_Price'],0),pc.less_equal(a['Min_Price'],a['Modal_Price']),pc.less_equal(a['Modal_Price'],a['Max_Price'])):
                valid=pc.and_kleene(valid,condition)
            stats['invalid_price_rows']+=pc.sum(pc.cast(pc.invert(pc.fill_null(valid,False)),'int64')).as_py()
            # No 2025/26 prices enter any feature or selection. Quality counts only.
            selected=batch.filter(pc.and_kleene(pc.equal(a['State'],'Maharashtra'),pc.equal(a['Commodity'],'Wheat')))
            stats['cohort_rows']+=selected.num_rows
            for row in selected.to_pylist():
                key=tuple(row[k] for k in KEY)
                day=row['Arrival_Date']
                prices=tuple(row[k] for k in ('Min_Price','Max_Price','Modal_Price'))
                records[key+(day,)+prices]+=1
                groups[key+(day,)].add(prices)
        if None in dates: raise ValueError('Missing date')
        stats.update(start=str(min(dates)),end=str(max(dates)),distinct_report_dates=len(dates),states=len(states),commodities=len(commodities))
        old=next(r for r in prior['annual'] if r['file']==name)
        for k,v in stats.items():
            if k in old and v!=old[k]: raise ValueError(f'Prior audit mismatch {name}: {k}')
        result.append(stats)
        print(name,stats['rows'],stats['start'],stats['end'],flush=True)
    summary={'annual':result,'total_rows':sum(r['rows'] for r in result),'cohort_rows':sum(records.values()),'cohort_series':len({k[:len(KEY)] for k in groups}),'exact_duplicate_excess':sum(n-1 for n in records.values()),'conflicting_series_days':sum(len(v)>1 for v in groups.values()),'duplicate_scope':'Maharashtra wheat only; full corpus equality established by pinned hash, not global duplicate scan','metadata_files':{n:{'bytes':(raw/n).stat().st_size,'sha256':hashlib.sha256((raw/n).read_bytes()).hexdigest()} for n in ('LICENSE','README.md','record.json')}}
    out=root/'reports/source_reverification.json'
    data=json.dumps(summary,indent=2)+'\n'
    if out.exists() and out.read_text()!=data: raise ValueError('Existing reverification differs')
    if not out.exists(): out.write_text(data,encoding='utf-8')
    print({k:v for k,v in summary.items() if k!='annual'},flush=True)

if __name__=='__main__': run()
