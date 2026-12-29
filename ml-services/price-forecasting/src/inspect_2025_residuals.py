"""Bounded December and frozen Maharashtra wheat source investigation only.
Never called by selection, training, or forecast evaluation.
"""
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path

import pyarrow.parquet as pq
from reconcile_2025_source import (ROOT, KEY, COLS, ORIGINAL_SHA, MIRROR_SHA,
                                  canonical, compare, count_month, digest)

def count_wheat(path):
    table=pq.read_table(path,columns=COLS,filters=[('State','=','Maharashtra'),('Commodity','=','Wheat')])
    result=Counter()
    for batch in table.to_batches(max_chunksize=32768):
        result.update(zip(*(list(map(canonical,batch.column(n).to_pylist())) for n in COLS)))
    return result

def rows_for_key(counter,key):
    return [dict(zip(COLS,row)) | {'multiplicity':n} for row,n in sorted(counter.items(),key=lambda item:repr(item[0])) if row[:len(KEY)]==key]

def december_details(a,b):
    exact=a&b; left=a-exact; right=b-exact
    # The complete national audit has zero normalized December pairs.
    summary=compare(a,b)
    if summary['zero_bound_normalized_pairs']:
        raise ValueError('December normalization exists; review investigation protocol')
    ak={r[:len(KEY)] for r in a}; bk={r[:len(KEY)] for r in b}
    bydate=defaultdict(Counter)
    for name,records in [('original',a),('mirror',b),('exact',exact),('original_residual',left),('mirror_residual',right)]:
        for r,n in records.items():bydate[r[7]][name]+=n
    for name,residual,other,kset in [('original',left,b,bk),('mirror',right,a,ak)]:
        for r,n in residual.items():
            category='absent_key_day' if r[:len(KEY)] not in kset else 'exact_duplicate_excess' if r in other else 'same_key_different_record'
            bydate[r[7]][name+'_'+category]+=n
    keychanges=sorted({r[:len(KEY)] for r in left if r not in b and r[:len(KEY)] in bk}|{r[:len(KEY)] for r in right if r not in a and r[:len(KEY)] in ak},key=repr)
    changes=[{'key':dict(zip(KEY,k)),'original_records':rows_for_key(a,k),'mirror_records':rows_for_key(b,k),
              'original_unmatched':rows_for_key(left,k),'mirror_unmatched':rows_for_key(right,k)} for k in keychanges]
    absent_original=[dict(zip(COLS,r))|{'multiplicity':n} for r,n in left.items() if r[:len(KEY)] not in bk]
    # Mirror-only reporting-day records summarized by verified date and exact state/commodity.
    mirror_absent=Counter()
    for r,n in right.items():
        if r[:len(KEY)] not in ak:mirror_absent[(r[7],r[0],r[3])]+=n
    return {'summary':summary,'daily':{d:dict(v) for d,v in sorted(bydate.items())},
            'same_key_day_details':changes,'original_absent_key_day_records':absent_original,
            'mirror_absent_key_day_by_date_state_commodity':[{'date':d,'state':s,'commodity':c,'records':n} for (d,s,c),n in sorted(mirror_absent.items(),key=lambda item:repr(item[0]))]}

def run(root=ROOT):
    raw=root/'data/raw'; a=raw/'source-review-20261227/kaggle_v134_2025.download'; b=raw/'hf-62ad5b4/mandi_daily_2025.parquet'
    if digest(a)!=ORIGINAL_SHA or digest(b)!=MIRROR_SHA:raise ValueError('Source SHA mismatch')
    complete=root/'reports/source_reconciliation_2025.json'
    prior=json.loads(complete.read_text()); dec=december_details(count_month(a,12,True),count_month(b,12,False))
    expected=prior['months'][-1]
    if any(dec['summary'][k]!=v for k,v in expected.items() if k!='month'):
        raise ValueError('December evidence does not match completed national report')
    print('December residuals verified',json.dumps({d:v for d,v in dec['daily'].items() if v.get('original_residual') or v.get('mirror_residual')},indent=2),flush=True)
    print('Same-key details',json.dumps(dec['same_key_day_details'],indent=2),flush=True)
    print('Original absent-key rows',json.dumps(dec['original_absent_key_day_records'],indent=2),flush=True)
    mapping=root/'data/prepared/qualified_selection/approved_series.csv'
    with mapping.open(encoding='utf-8',newline='') as f:
        rows=list(csv.DictReader(f))
    keys={tuple(int(r[k]) if k=='Commodity_Code' else r[k] for k in KEY[:-1]) for r in rows}
    if len(keys)!=50 or any(r['unit']!='INR/quintal' for r in rows):raise ValueError('Unexpected approved mapping')
    wheat_a=count_wheat(a); wheat_b=count_wheat(b)
    ca=Counter({r:n for r,n in wheat_a.items() if r[:len(KEY)-1] in keys}); cb=Counter({r:n for r,n in wheat_b.items() if r[:len(KEY)-1] in keys})
    cohort={'approved_series':len(keys),'mapping_sha256':digest(mapping),'all_maharashtra_wheat':compare(wheat_a,wheat_b),'approved_v1':compare(ca,cb)}
    print('Fixed wheat cohort',json.dumps(cohort,indent=2),flush=True)
    result={'status':'source investigation only; not holdout qualification, no model inference or changes to selection','national_report_sha256':digest(complete),'original_sha256':ORIGINAL_SHA,'mirror_sha256':MIRROR_SHA,'december':dec,'wheat':cohort}
    out=root/'reports/source_reconciliation_2025_details.json'; content=json.dumps(result,indent=2,allow_nan=False)+'\n'
    if out.exists() and out.read_text()!=content:raise ValueError('Existing detailed evidence differs')
    if not out.exists():out.write_text(content,encoding='utf-8')

if __name__=='__main__':run()
