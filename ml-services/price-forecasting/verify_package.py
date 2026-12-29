"""Verify every file declared by a transfer package manifest; no writes."""
import hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'PACKAGE_MANIFEST.json').read_text(encoding='utf-8'))
for name,spec in manifest['files'].items():
    p=(ROOT/name).resolve(); assert p.is_relative_to(ROOT) and p.is_file(),name
    with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    assert p.stat().st_size==spec['bytes'] and digest==spec['sha256'],name
print(manifest['status'],len(manifest['files']),'verified payloads')
