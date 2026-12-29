"""Compare pinned upstream Kaggle records to existing Maharashtra wheat audit.
No download, no full-corpus profiling, no model fitting or held-out evaluation.
Uses original Kaggle v134 Parquet for source-lineage evidence only.
"""
import collections, csv, hashlib, json, math
from pathlib import Path
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT=Path(__file__).resolve().parents[1]
KEY=['State','District','Market','Commodity','Commodity_Code','Variety','Grade']
DATE='Arrival_Date'; PRICES=['Min_Price','Max_Price','Modal_Price']; COLS=KEY+[DATE]+PRICES
YEARS=(2022,2023,2024,2025)

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def norm_price(v):
    if v is None or v=='': return None
    v=float(v); return v if math.isfinite(v) else None

def record(v):
    return tuple(str(v[k]) for k in KEY+[DATE])+tuple(norm_price(v[k]) for k in PRICES)

def normalize_zero_bound(v):
    # Evidence only: compare documented mirror zero-to-null transformation.
    return v[:-3]+tuple(None if x==0 else x for x in v[-3:-1])+(v[-1],)

def run(root=ROOT):
    evidence=root/'data/raw/source-review-20261227'; prep=root/'data/prepared'
    meta=json.loads((evidence/'kaggle_metadata.json').read_text(encoding='utf-8')); assert meta['ref']=='khandelwalmanas/daily-commodity-prices-india' and meta['currentVersionNumber']==134
    specs={d['name']:d['totalBytes'] for d in json.loads((evidence/'kaggle_files_page3.json').read_text())['datasetFiles']}
    eligible={r['series_id'] for r in csv.DictReader((prep/'provisional_eligible.csv').open(encoding='utf-8'))}
    qualified_keys={tuple(r[k] for k in KEY) for r in csv.DictReader((prep/'provisional_series.csv').open(encoding='utf-8')) if r['series_id'] in eligible}; assert len(qualified_keys)==50
    mirror=collections.defaultdict(collections.Counter)
    with (prep/'maharashtra_wheat_audit.csv').open(encoding='utf-8',newline='') as f:
        for item in csv.DictReader(f):
            k=record(item); year=int(k[len(KEY)][:4]);
            if year in YEARS: mirror[year][k]+=1
    output=[]
    for year in YEARS:
        path=evidence/f'kaggle_v134_{year}.download'
        if not path.is_file(): output.append({'year':year,'status':'upstream file unavailable','mirror_cohort_rows':sum(mirror[year].values()),'mirror_eligible_rows':sum(v for k,v in mirror[year].items() if k[:len(KEY)] in qualified_keys)}); continue
        assert path.stat().st_size==specs[f'parquet/{year}.parquet']; pf=pq.ParquetFile(path); assert set(pf.schema_arrow.names)==set(COLS)
        orig=collections.Counter()
        for batch in pf.iter_batches(columns=COLS,batch_size=100000):
            mask=pc.and_kleene(pc.equal(batch.column('State'),'Maharashtra'),pc.equal(batch.column('Commodity'),'Wheat'))
            orig.update(record(v) for v in batch.filter(mask).to_pylist())
        other=mirror[year]; common=orig&other; a=orig-other;b=other-orig
        normalized_orig=collections.Counter()
        for k,v in a.items(): normalized_orig[normalize_zero_bound(k)]+=v
        normalized_mirror=b
        eo=collections.Counter({k:v for k,v in orig.items() if k[:len(KEY)] in qualified_keys}); em=collections.Counter({k:v for k,v in other.items() if k[:len(KEY)] in qualified_keys})
        # Representative exact comparisons across date/market/variety - actual values, never fabricated.
        example=[]
        for market,variety in [('Nagpur','Other'),('Nagpur','Sharbati'),('Akola','Other'),('Pune','Sharbati')]:
            matches=sorted(k for k in common if k[2]==market and k[5]==variety and k[:len(KEY)] in qualified_keys)
            if matches: example.append(dict(zip(COLS,matches[len(matches)//2])))
        output.append({'year':year,'status':'compared','upstream_sha256':digest(path),'upstream_bytes':path.stat().st_size,'upstream_total_rows':pf.metadata.num_rows,'upstream_cohort_rows':sum(orig.values()),'mirror_cohort_rows':sum(other.values()),'exact_matches':sum(common.values()),'upstream_only':sum(a.values()),'mirror_only':sum(b.values()),'remaining_after_directional_zero_bound_normalization':sum((normalized_orig-normalized_mirror).values())+sum((normalized_mirror-normalized_orig).values()),'eligible_upstream_rows':sum(eo.values()),'eligible_mirror_rows':sum(em.values()),'eligible_exact_matches':sum((eo&em).values()),'eligible_upstream_only':sum((eo-em).values()),'eligible_mirror_only':sum((em-eo).values()),'representative_exact_records':example,'mismatch_examples_upstream':[dict(zip(COLS,k)) for k in sorted(a,key=str)[:5]],'mismatch_examples_mirror':[dict(zip(COLS,k)) for k in sorted(b,key=str)[:5]]})
    report={'status':'source lineage comparison; not official direct row parity or training qualification','original':'Kaggle khandelwalmanas/daily-commodity-prices-india v134','metadata_sha256':digest(evidence/'kaggle_metadata.json'),'declared_license':meta['licenseName'],'declared_license_text':'GODL-India in original dataset description','declared_units':'INR per quintal (min, max, modal)','mirror_cohort_sha256':digest(prep/'maharashtra_wheat_audit.csv'),'years':output}
    (root/'reports/source_parity.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,indent=2));return report

if __name__=='__main__':run()
