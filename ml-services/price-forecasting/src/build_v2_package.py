"""Build a selection-only Colab package only after real-data preflight succeeds."""
import argparse,json,shutil,sys,tempfile
from pathlib import Path
from expanded_data import ROOT
from qualified_preflight import digest,immutable
from train_v2 import preflight
DEFAULT=Path(r'D:\workspace\krishinect-m06-expanded-v2-ready')
PAYLOADS=[
 'README_V2.md','ATTRIBUTION_AND_LICENSE.md','requirements-v2-colab.txt','source_manifest.json','verify_package.py',
 'notebooks/M06_Mandi_Price_Forecast_EndToEnd_V2.ipynb',
 'reports/V2_PROTOCOL.md','reports/V1_ARCHIVE_VERIFICATION.json','reports/SOURCE_QUALIFICATION_REVIEW.md','reports/source_parity.json',
 'src/forecast_data.py','src/qualified_preflight.py','src/expanded_data.py','src/train_v2.py','src/qualify_holdout_v2.py',
 'tests/test_forecast_data.py','tests/test_expanded_v2.py','data/prepared/qualified_selection/manifest.json',
 *['data/prepared/expanded_v2/'+n for n in ('approved_series.csv','daily.csv','features.csv','split_manifest.csv','eligible_series.csv','weekly.csv','source_review.json','manifest.json')]]

def build(dest=DEFAULT,root=ROOT):
    assert not sys.flags.optimize
    if dest.exists():raise FileExistsError('Package destination already exists; preserve it, use a fresh reviewed destination')
    _,_,_,inventory=preflight(root) # real data, not synthetic or V1 substitute
    source=root/'data/prepared/expanded_v2'; assert json.loads((source/'manifest.json').read_text())['status']=='2022-24 selection only; 2025 not accessed or qualified'
    assert all((root/n).is_file() for n in PAYLOADS)
    stage=Path(tempfile.mkdtemp(prefix='m06-v2-package-pending-',dir=dest.parent))
    for name in PAYLOADS:
        p=stage/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/name,p)
    (stage/'PREFLIGHT.json').write_text(json.dumps({'status':'real selection preflight; no training or holdout','fold_inventory':inventory},indent=2)+'\n',encoding='utf-8')
    names=PAYLOADS+['PREFLIGHT.json']; manifest={'status':'M06 V2 2022-24 verified selection transfer; 2025 holdout forbidden','files':{name:{'bytes':(stage/name).stat().st_size,'sha256':digest(stage/name)} for name in sorted(names)}}
    (stage/'PACKAGE_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    for n,s in manifest['files'].items():assert digest(stage/n)==s['sha256'] and (stage/n).stat().st_size==s['bytes']
    # Whole copied dataset independently reconstructs features and CV inventory.
    _,_,_,copied=preflight(stage);assert copied==inventory
    stage.rename(dest);print('Verified',len(names),'payloads; bytes including manifest',sum(p.stat().st_size for p in dest.rglob('*') if p.is_file()),'at',dest)
    return manifest
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--dest',type=Path,default=DEFAULT);args=parser.parse_args();build(args.dest)
