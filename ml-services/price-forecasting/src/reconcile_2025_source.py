"""Read-only national 2025 multiset source comparison, independent of model selection.
No feature/target generation, price examples, model fitting or forecast scoring.
"""
import calendar
from collections import Counter
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import sys

import pyarrow.parquet as pq

ROOT=Path(__file__).resolve().parents[1]
KEY=('State','District','Market','Commodity','Commodity_Code','Variety','Grade','Arrival_Date')
COLS=list(KEY)+['Min_Price','Max_Price','Modal_Price']
ORIGINAL_SHA='6a5f576d9ffad08bfee6f541bcde6c8d6f7f0df366b124a223bcf49abed37374'
MIRROR_SHA='65a848dfc4be3f84a911e5375abfa5d67481cf547c6a9ae382932d9166bb5e93'

def digest(path):
    with path.open('rb') as fh:
        return hashlib.file_digest(fh,'sha256').hexdigest()

def canonical(value):
    if isinstance(value,str):
        return sys.intern(value)
    if isinstance(value,date):
        return sys.intern(value.isoformat())
    if isinstance(value,float) and math.isnan(value):
        return ('NaN',)  # not equivalent to Arrow null
    return value

def count_month(path,month,original):
    lo=date(2025,month,1); hi=date(2025,month,calendar.monthrange(2025,month)[1])
    if original: lo,hi=lo.isoformat(),hi.isoformat()
    table=pq.read_table(path,columns=COLS,filters=[('Arrival_Date','>=',lo),('Arrival_Date','<=',hi)])
    records=Counter()
    for batch in table.to_batches(max_chunksize=32768):
        values=[list(map(canonical,batch.column(n).to_pylist())) for n in COLS]
        records.update(zip(*values))
    if sum(records.values())!=table.num_rows:
        raise ValueError('Record accounting failure')
    return records

def normalize_bound(record):
    return record[:-3]+tuple(None if v==0 else v for v in record[-3:-1])+(record[-1],)

def compare(original,mirror):
    common=original & mirror
    left=original-common; right=mirror-common
    # Only *directional* original zero-bound -> mirror null is the predeclared normalization.
    normalized=Counter()
    for row,n in left.items(): normalized[normalize_bound(row)]+=n
    paired=normalized & right
    # Recover original residuals in the original representation; do not mislabel a
    # normalized zero bound as an exact duplicate if it failed to find a pair.
    available=paired.copy(); residual_original=Counter()
    for row,n in sorted(left.items(),key=lambda item:repr(item[0])):
        key=normalize_bound(row)
        matched=min(n,available[key]); available[key]-=matched
        if n>matched: residual_original[row]=n-matched
    if any(available.values()): raise ValueError('Unallocated normalized pair')
    residual_mirror=right-paired
    original_keys={row[:len(KEY)] for row in original}; mirror_keys={row[:len(KEY)] for row in mirror}
    def reasons(rows,other_keys,other):
        result=Counter()
        for row,n in rows.items():
            if row[:len(KEY)] not in other_keys: result['key_day_absent_from_other']+=n
            elif row in other: result['excess_duplicate_of_existing_exact_record']+=n
            else: result['same_key_day_different_record_or_multiplicity']+=n
        return dict(result)
    dates=Counter()
    for row,n in residual_original.items(): dates[row[7]]-=n
    for row,n in residual_mirror.items(): dates[row[7]]+=n
    return {'original_rows':sum(original.values()),'mirror_rows':sum(mirror.values()),
            'original_duplicate_excess':sum(original.values())-len(original),
            'mirror_duplicate_excess':sum(mirror.values())-len(mirror),
            'exact_matches':sum(common.values()),'original_only_exact':sum(left.values()),
            'mirror_only_exact':sum(right.values()),'zero_bound_normalized_pairs':sum(paired.values()),
            'original_residual':sum(residual_original.values()),'mirror_residual':sum(residual_mirror.values()),
            'original_residual_reasons':reasons(residual_original,mirror_keys,mirror),
            'mirror_residual_reasons':reasons(residual_mirror,original_keys,original),
            'residual_net_by_date':dict(sorted((k,v) for k,v in dates.items() if v))}

def run(root=ROOT):
    if not __debug__: raise RuntimeError('Do not disable integrity checks')
    raw=root/'data/raw'
    upstream=raw/'source-review-20261227/kaggle_v134_2025.download'
    mirror=raw/'hf-62ad5b4/mandi_daily_2025.parquet'
    specs=((upstream,65758648,ORIGINAL_SHA,5819482),(mirror,71858358,MIRROR_SHA,5827604))
    inventory=[]
    for path,size,sha,rows in specs:
        pf=pq.ParquetFile(path)
        if path.stat().st_size!=size or digest(path)!=sha or pf.metadata.num_rows!=rows or set(pf.schema_arrow.names)!=set(COLS):
            raise ValueError(f'Source identity mismatch: {path.name}')
        inventory.append({'filename':path.name,'bytes':size,'sha256':sha,'rows':rows,'schema':str(pf.schema_arrow.remove_metadata())})
    months=[]; totals=Counter(); date_net=Counter(); reasons_a=Counter(); reasons_b=Counter()
    for month in range(1,13):
        a=count_month(upstream,month,True); b=count_month(mirror,month,False)
        report=compare(a,b); report['month']=month
        months.append(report)
        for key,v in report.items():
            if type(v) is int and key!='month': totals[key]+=v
        date_net.update(report['residual_net_by_date']); reasons_a.update(report['original_residual_reasons']); reasons_b.update(report['mirror_residual_reasons'])
        print(month,report['original_rows'],report['mirror_rows'],report['exact_matches'],report['zero_bound_normalized_pairs'],report['original_residual'],report['mirror_residual'],flush=True)
        del a,b
    if totals['original_rows']!=specs[0][3] or totals['mirror_rows']!=specs[1][3]:
        raise ValueError('Month partition did not account for every source record')
    if totals['mirror_rows']-totals['original_rows']!=totals['mirror_residual']-totals['original_residual']:
        raise ValueError('Residual accounting failed')
    evidence={'status':'national source reconciliation only; not cohort selection or holdout qualification','inventory':inventory,'totals':dict(totals),'original_residual_reasons':dict(reasons_a),'mirror_residual_reasons':dict(reasons_b),'residual_net_by_date':dict(sorted((k,v) for k,v in date_net.items() if v)),'months':months}
    out=root/'reports/source_reconciliation_2025.json'
    data=json.dumps(evidence,indent=2)+'\n'
    if out.exists() and out.read_text()!=data: raise ValueError('Existing evidence differs; preserve it')
    if not out.exists(): out.write_text(data,encoding='utf-8')
    print(json.dumps({k:v for k,v in evidence.items() if k!='months'},indent=2),flush=True)
    return evidence

if __name__=='__main__': run()
