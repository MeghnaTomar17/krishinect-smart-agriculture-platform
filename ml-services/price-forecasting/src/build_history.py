"""Build a compact historical-only research artifact from the frozen V1 source."""
import csv
import hashlib
import json
import math
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
KEY = ('State','District','Market','Commodity','Commodity_Code','Variety','Grade')
EXPECTED = {'approved_series.csv':'250966ed103f72aaf6400c34156c3eb9d3b6551ac9a4a4ca6a0e17bb456d1f52',
            'qualified_daily_2022_24.csv':'4893bfbc215f8c1a36f320b8b9cad050f13bf0692a45049395da707c61216ab4'}


def build(root=ROOT):
    source = root/'data/prepared/qualified_selection'
    for name, expected in EXPECTED.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Frozen source digest mismatch: {name}')
    with (source/'approved_series.csv').open(newline='', encoding='utf-8') as f:
        mapping = {tuple(r[k] for k in KEY): r for r in csv.DictReader(f)}
    if len(mapping) != 50 or any(r['unit'] != 'INR/quintal' for r in mapping.values()):
        raise ValueError('Unexpected approved series')
    daily = defaultdict(set)
    with (source/'qualified_daily_2022_24.csv').open(newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            key = tuple(r[k] for k in KEY)
            day = date.fromisoformat(r['Arrival_Date'])
            if day.year not in (2022,2023,2024) or key not in mapping:
                raise ValueError('Outside frozen historical scope')
            daily[(key,day)].add(tuple(float(r[k]) if r[k] else None for k in ('Min_Price','Modal_Price','Max_Price')))
    weeks = defaultdict(list)
    for (key,day), values in daily.items():
        if len(values)!=1:
            continue
        low, mid, high = next(iter(values))
        if all(v is not None and math.isfinite(v) for v in (low,mid,high)) and 0<=low<=mid<=high and mid>0:
            week = day+timedelta(days=(6-day.weekday())%7)
            if week<=date(2024,12,29):
                weeks[(mapping[key]['series_id'],week)].append(mid)
    histories = defaultdict(list)
    for (series,week), values in sorted(weeks.items()):
        if len(values)>=3:
            histories[series].append({'week':week.isoformat(),'price':median(values),'reporting_days':len(values)})
    series = []
    for row in sorted(mapping.values(), key=lambda r:r['series_id']):
        points = histories[row['series_id']]
        if not points:
            continue
        series.append({'series_id':row['series_id'], **{k.lower():row[k] for k in KEY}, 'points':points})
    payload = {'source_cutoff':'2024-12-29','series':series}
    out = root/'artifacts/history-v1.json'
    data = (json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
    out.parent.mkdir(exist_ok=True)
    if out.exists():
        if out.read_bytes()!=data:
            raise ValueError('Refusing to overwrite different history artifact')
    else:
        with out.open('xb') as f:
            f.write(data)
    print(f'{out}: {len(series)} series, {sum(len(s["points"]) for s in series)} weeks, SHA256 {hashlib.sha256(data).hexdigest()}')

if __name__=='__main__':
    build()
