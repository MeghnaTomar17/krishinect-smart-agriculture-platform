"""Build the v2 update from immutable v1 files; no holdout values in the payload."""
import csv
import hashlib
import json
import shutil
from pathlib import Path
from residual_v2 import V1_FEATURES, V1_SPLIT, V1_NOTEBOOK, load_selection, check_baseline, folds

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def build(dest):
    dest = Path(dest).resolve()
    if dest.exists():
        raise FileExistsError(dest)
    # Integrity hashes touch only bytes; no holdout targets are parsed, scored or copied.
    frozen = ROOT / 'data/prepared'
    for name, sha in [('features.csv', V1_FEATURES), ('split_manifest.csv', V1_SPLIT)]:
        if digest(frozen / name) != sha:
            raise ValueError(f'Original v1 freeze changed: {name}')
    payload = ['notebooks/M05_Irrigation_EndToEnd.ipynb', 'src/residual_v2.py', 'src/moisture_data.py',
               'src/prepare_residual_v2.py', 'tests/test_residual_v2.py', 'reports/RESIDUAL_V2_PROTOCOL.md',
               'ATTRIBUTION_AND_LICENSE.md', 'requirements-colab.txt', 'verify_package.py']
    for name in payload:
        p = dest / name; p.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(ROOT / name, p)
    data = dest / 'selection_data'; data.mkdir()
    for name in ('features.csv', 'split_manifest.csv'):
        with (frozen / name).open(newline='', encoding='utf-8') as src, (data / name).open('w', newline='', encoding='utf-8') as dst:
            reader = csv.reader(src); header = next(reader); split = header.index('split')
            writer = csv.writer(dst, lineterminator='\n'); writer.writerow(header)
            for row in reader:
                if row[split] in ('train', 'validation'):
                    writer.writerow(row)
    manifest = {'v1_features_sha256': V1_FEATURES, 'v1_split_sha256': V1_SPLIT, 'v1_notebook_sha256': V1_NOTEBOOK,
                'sha256': {n: digest(data / n) for n in ('features.csv', 'split_manifest.csv')}}
    (data / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    frame = load_selection(dest); print(check_baseline(frame.loc[frame.split.eq('validation')]))
    print('CV fold counts', [(len(f), len(v)) for f, v in folds(frame.loc[frame.split.eq('train')])])
    payload += ['selection_data/features.csv', 'selection_data/split_manifest.csv', 'selection_data/manifest.json']
    files = {n: {'bytes': (dest / n).stat().st_size, 'sha256': digest(dest / n)} for n in payload}
    (dest / 'PACKAGE_MANIFEST.json').write_text(json.dumps({'status': 'M05 v2 residual selection only; no holdout rows', 'files': files}, indent=2) + '\n', encoding='utf-8')
    print('Package payloads', len(files), 'bytes', sum(p.stat().st_size for p in dest.rglob('*') if p.is_file()))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(); parser.add_argument('destination'); build(parser.parse_args().destination)
