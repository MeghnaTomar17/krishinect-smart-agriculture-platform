"""M05 final persistence qualification. Only run final scoring in owner Colab.
No estimator fitting, model choice, joblib deserialization or v1/v2 writes.
"""
import json
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
from residual_v2 import (V1_FEATURES, V1_SPLIT, V1_NOTEBOOK, POLICY, CANDIDATES,
                         digest, verify_v1, load_selection, check_baseline, folds,
                         score, seasonal, block_upper, acceptance, immutable_json)

VERSION = '3.0.0'
RUN_NAME = 'v3-final-persistence'
V1_SELECTION_SHA = '78c9429b1e33fed757e46b1825b3f64703bc8fa401c57e6fe0949167c4c6aafb'
V2_PACKAGE = 'd2a6796f13bcfb8d39e90350afe1ca57bc4ad2d035a1dbf3e0b2c452de7e3a00'
V2_NOTEBOOK = '055bbb1827a208211ec69e8b30ac1005d7bf856c4d6e9c59a71b7ac3074fa19c'
V2_HELPER = '1d36d2adda932c4d5e2a37f0f727ce5e3fee17ec50ad5b05e4a5b92b7bf1fe8d'
OWNER_V2 = {'persistence': {'mae': .491961, 'rmse': 1.062006, 'r2': .938734, 'bias': -.002368},
            'ridge': {'mae': .639478, 'rmse': 1.058557},
            'huber': {'mae': .482967, 'rmse': 1.066539, 'bias': -.228049},
            'shallow_rf': {'mae': .614528, 'rmse': 1.148584}}
KEY = ['origin', 'target_day', 'split']
FAMILIES = set(CANDIDATES)
SCOPE = 'Single Berambadi/Bechanahalli monitored site, Karnataka; next-day measured daily mean 50 cm volumetric water content (%) from origin-day measured daily mean at 50 cm.'
LIMITATIONS = ['Persistence is a deterministic, untrained baseline, not a trained ML model.',
               'No validated farm, crop, soil or other-site generalization.',
               'No irrigation-needed labels, water requirement, irrigation dose or agronomic threshold.',
               'No calibrated uncertainty or weather forecast inputs; rapid changes may not be captured.',
               'Observed sensor values subject to documented coverage and repair limitations; 2025 partial year.']


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read_json(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def verify_package(p):
    manifest = read_json(p / 'PACKAGE_MANIFEST.json')
    for name, spec in manifest['files'].items():
        f = (p / name).resolve()
        require(f.is_relative_to(p.resolve()) and f.is_file() and f.stat().st_size == spec['bytes'] and digest(f) == spec['sha256'], f'Package mismatch: {name}')
    return digest(p / 'PACKAGE_MANIFEST.json')


def close(actual, expected, path='metric'):
    """Strict numeric parity with tiny tolerance for CSV and environment differences."""
    if isinstance(expected, dict):
        require(isinstance(actual, dict) and set(actual) == set(expected), f'Keys differ: {path}')
        for k, v in expected.items(): close(actual[k], v, f'{path}.{k}')
    elif isinstance(expected, (float, int)) and not isinstance(expected, bool):
        require(isinstance(actual, (float, int)) and not isinstance(actual, bool) and math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-10), f'{path} differs')
    else:
        require(actual == expected, f'{path} differs')


def verify_owner_metrics(results):
    require(set(results) == {'persistence'} | FAMILIES, 'Unexpected validation families')
    for family, expected in OWNER_V2.items():
        for k, v in expected.items():
            require(abs(results[family]['overall'][k] - v) <= .00000051, f'Owner validation differs: {family}.{k}')


def verify_v2(root):
    """Reconcile actual CV, stored predictions, selected candidate and all digest links.
    Reads training/validation only; never fits models or deserializes candidate binaries.
    """
    v1 = verify_v1(root)
    require(v1['selection.json'] == V1_SELECTION_SHA, 'Original downloaded v1 selection differs')
    p = root / 'updates/v2'; package_hash = verify_package(p)
    require(package_hash == V2_PACKAGE, 'Immutable v2 package manifest changed')
    require(digest(p / 'notebooks/M05_Irrigation_EndToEnd.ipynb') == V2_NOTEBOOK and digest(p / 'src/residual_v2.py') == V2_HELPER, 'V2 source changed')
    frame = load_selection(p); train = frame.loc[frame.split.eq('train')]; val = frame.loc[frame.split.eq('validation')]
    base = check_baseline(val); cv_folds = folds(train)
    experiment = root / 'experiments/v2-residual'
    require(not any((experiment / n).exists() for n in ('final_started.json', 'final.json')), 'Unexpected v2 holdout marker')
    selection = read_json(experiment / 'selection.json'); identity = read_json(experiment / 'identity.json')
    expected_files = {'identity.json', 'cv.json', 'validation.json', 'validation_predictions.csv'} | {f'{n}.{ext}' for n in FAMILIES for ext in ('json', 'joblib')}
    require(set(selection['sha256']) == expected_files, 'Incomplete v2 artifact manifest')
    for n, h in selection['sha256'].items(): require(digest(experiment / n) == h, f'V2 artifact checksum mismatch: {n}')
    require(identity['version'] == 'v2-residual' and identity['v1'] == v1 and identity['package'] == package_hash and identity['helper'] == V2_HELPER and identity['policy'] == POLICY and identity['candidates'] == CANDIDATES, 'V2 identity mismatch')
    cv = read_json(experiment / 'cv.json')
    expected_folds = [{'train_n': len(f), 'val_n': len(v), 'train_end': str(f.target_day.max().date()), 'val_start': str(v.target_day.min().date()), 'val_end': str(v.target_day.max().date())} for f, v in cv_folds]
    require(cv['folds'] == expected_folds, 'CV chronology changed')
    baseline_cv = [score(v.target, v.SM_50cm) for _, v in cv_folds]
    require(len(cv['baseline']) == 3, 'Missing CV baseline')
    for a, b in zip(cv['baseline'], baseline_cv): close(a, b, 'CV baseline')
    expected_trials = [(family, params) for family, settings in CANDIDATES.items() for params in settings]
    require([(t['family'], t['params']) for t in cv['trials']] == expected_trials, 'CV search space changed')
    for t in cv['trials']:
        require(len(t['fold_scores']) == 3, 'Missing CV fold')
        for metrics, (_, valid) in zip(t['fold_scores'], cv_folds):
            require(metrics['n'] == len(valid) and all(math.isfinite(metrics[k]) for k in ('mae', 'rmse', 'bias')) and metrics['mae'] >= 0 and metrics['rmse'] + 1e-10 >= metrics['mae'], 'Invalid CV score')
        close(t['mean_mae'], float(np.mean([m['mae'] for m in t['fold_scores']])), 'CV mean MAE')
        close(t['mean_rmse'], float(np.mean([m['rmse'] for m in t['fold_scores']])), 'CV mean RMSE')
    champions = {family: min([t for t in cv['trials'] if t['family'] == family], key=lambda t: (t['mean_mae'], t['mean_rmse'])) for family in CANDIDATES}
    challenger = min(champions.values(), key=lambda t: (t['mean_mae'], t['mean_rmse'], t['family']))['family']
    require(challenger == cv['challenger'] == selection['cv_locked_challenger'] == 'shallow_rf', 'Unexpected CV challenger')
    for family, chosen in champions.items():
        marker = read_json(experiment / f'{family}.json')
        require(marker['params'] == chosen['params'] and marker['sha256'] == selection['sha256'][f'{family}.joblib'], f'Candidate marker mismatch: {family}')
    pred = pd.read_csv(experiment / 'validation_predictions.csv', parse_dates=KEY[:2])
    require(list(pred.columns) == ['origin', 'target_day', 'target', 'persistence', *CANDIDATES] and pred[KEY[:2]].equals(val[KEY[:2]].reset_index(drop=True)), 'Validation membership mismatch')
    np.testing.assert_allclose(pred.target, val.target, rtol=0, atol=1e-9)
    np.testing.assert_allclose(pred.persistence, val.SM_50cm, rtol=0, atol=1e-9)
    base_season = seasonal(val, val.SM_50cm)
    calculated = {'persistence': {'overall': base, 'seasonal': base_season}}
    for family in CANDIDATES:
        pvalues = pred[family].to_numpy()
        calculated[family] = {'overall': score(val.target, pvalues), 'seasonal': seasonal(val, pvalues), 'paired_block_upper': block_upper(val, pvalues)}
    close(read_json(experiment / 'validation.json'), calculated, 'Validation record metrics')
    close(selection['validation'], calculated, 'Selection metrics')
    verify_owner_metrics(calculated)
    r = calculated[challenger]
    gates = acceptance(base, r['overall'], base_season, r['seasonal'], r['paired_block_upper'])
    gates['training_cv_mae_improves'] = champions[challenger]['mean_mae'] < float(np.mean([s['mae'] for s in baseline_cv]))
    require(selection['gates'] == gates and sum(not v for v in gates.values()) == 5 and selection['winner'] == 'persistence' and selection['status'] == 'validation-only; trained model qualification gap' and selection['holdout'] == 'not accessed, not evaluated', 'Frozen acceptance decision differs')
    return {'v1': v1, 'v2_package_sha256': package_hash, 'v2_selection_sha256': digest(experiment / 'selection.json'),
            'v2_artifacts': selection['sha256'], 'cv_locked_challenger': challenger, 'gates': gates, 'validation': calculated, 'candidate': 'persistence'}


def preflight(root, package):
    package_hash = verify_package(package)
    lineage = verify_v2(root)
    prepared = root / 'data/prepared'; frozen = read_json(prepared / 'manifest.json')
    require(frozen['split_counts'] == {'train': 1118, 'validation': 651, 'test': 537}, 'Frozen count changed')
    for n, h in [('features.csv', V1_FEATURES), ('split_manifest.csv', V1_SPLIT)]:
        require(digest(prepared / n) == h, f'Frozen {n} changed')
    require(digest(root/'source_manifest.json') == frozen['source_manifest_sha256'] and digest(root/'src/moisture_data.py') == frozen['preprocessing_sha256'], 'Original preprocessing/source manifest changed')
    return {'candidate': 'persistence', 'candidate_type': 'deterministic_untrained_baseline', 'version': VERSION,
            'holdout_count': 537, 'holdout_period': '2024-2025 (through June)', 'package_sha256': package_hash,
            'frozen_manifest_sha256': digest(prepared / 'manifest.json'), 'frozen_features_sha256': V1_FEATURES,
            'frozen_split_sha256': V1_SPLIT, 'lineage': lineage, 'scope': SCOPE, 'limitations': LIMITATIONS}


def estimate(vwc):
    """Identity rule; accepts only finite, physically bounded real sensor values."""
    if isinstance(vwc, (bool, np.bool_)) or not isinstance(vwc, (float, int, np.floating, np.integer)) or not math.isfinite(vwc) or not 0 <= vwc <= 100:
        raise ValueError('Expected finite 50 cm origin-day mean VWC percent in [0, 100]')
    return float(vwc)


def evaluate_records(test):
    require(len(test) > 0 and test.split.eq('test').all(), 'Expected only held-out records')
    result = test[KEY + ['SM_50cm', 'target']].reset_index(drop=True).copy()
    result['prediction'] = [estimate(x) for x in result.SM_50cm]
    result['residual_pred_minus_observed'] = result.prediction - result.target
    result['absolute_error'] = result.residual_pred_minus_observed.abs()
    result['season'] = np.where(result.target_day.dt.month.isin([6, 7, 8, 9]), 'monsoon', 'non_monsoon')
    return result


def results_payload(records):
    metrics = score(records.target, records.prediction)
    seasonal_metrics = {k: score(g.target, g.prediction) for k, g in records.groupby('season')}
    years = {str(k): score(g.target, g.prediction) for k, g in records.groupby(records.target_day.dt.year)}
    r = records.residual_pred_minus_observed; a = records.absolute_error
    residual = {'definition': 'prediction minus observed, VWC percentage points', 'mean': float(r.mean()), 'std': float(r.std(ddof=0)),
                'median': float(r.median()), 'min': float(r.min()), 'max': float(r.max()), 'median_absolute_error': float(a.median()),
                'absolute_error_p90': float(a.quantile(.9)), 'absolute_error_p95': float(a.quantile(.95)),
                'underestimate_count': int((r < 0).sum()), 'overestimate_count': int((r > 0).sum()), 'exact_count': int((r == 0).sum())}
    return metrics, seasonal_metrics, years, residual


def read_holdout(root):
    """Only called AFTER exclusive final-start marker, never by preflight."""
    prepared = root / 'data/prepared'
    require(digest(prepared/'features.csv') == V1_FEATURES and digest(prepared/'split_manifest.csv') == V1_SPLIT, 'Holdout data checksum mismatch')
    frame = pd.read_csv(prepared/'features.csv', parse_dates=KEY[:2]); membership = pd.read_csv(prepared/'split_manifest.csv', parse_dates=KEY[:2])
    require(frame[KEY].equals(membership) and frame.split.value_counts().to_dict() == {'train':1118,'validation':651,'test':537}, 'Frozen membership changed')
    test = frame.loc[frame.split.eq('test')].reset_index(drop=True)
    require(len(test) == 537 and test.origin.is_unique and test.origin.is_monotonic_increasing and test.target_day.dt.year.between(2024,2025).all() and (test.target_day-test.origin).dt.days.eq(1).all() and test.target.between(0,100).all(), 'Held-out scope mismatch')
    return test


def verify_completed(out):
    done = read_json(out/'final.json')
    require(done['candidate'] == 'persistence' and done['metrics']['n'] == 537, 'Invalid completion marker')
    require(set(done['sha256']) == {'selection_freeze.json','final_started.json','metrics.json','seasonal_metrics.csv','yearly_metrics.csv','residual_analysis.json','test_predictions.csv','evaluation.png','residuals.png','export.json','reference_predictions.json','metadata.json','MODEL_CARD.md','artifact_manifest.json'}, 'Incomplete final manifest')
    for name, h in done['sha256'].items(): require(digest(out/name) == h, f'Final artifact mismatch: {name}')
    return done


def evaluate(root, package, freeze):
    """One-shot Colab only, after verified lineage and sealed candidate. No tuning."""
    import sys
    require('google.colab' in sys.modules, 'Owner-side Colab only')
    current = preflight(root, package); require(current == freeze, 'Preflight changed')
    out = root/'experiments'/RUN_NAME; out.mkdir(parents=True, exist_ok=True)
    if (out/'final.json').exists():
        require(read_json(out/'selection_freeze.json') == freeze, 'Frozen final candidate changed')
        return verify_completed(out)
    require(not (out/'final_started.json').exists(), 'Interrupted final scoring: preserve evidence and review; no automatic rerun')
    require(not any(p.name != 'selection_freeze.json' for p in out.iterdir()), 'Unexpected partial output in final directory')
    immutable_json(out/'selection_freeze.json', freeze)
    # Exclusive marker created before any holdout parsing or scoring. Never delete or bypass.
    with (out/'final_started.json').open('x', encoding='utf-8') as f:
        json.dump({'candidate': 'persistence', 'selection_sha256': digest(out/'selection_freeze.json')}, f, indent=2)
    records = evaluate_records(read_holdout(root)); metrics, seasons, years, residual = results_payload(records)
    records.to_csv(out/'test_predictions.csv', index=False)
    immutable_json(out/'metrics.json', metrics); immutable_json(out/'residual_analysis.json', residual)
    pd.DataFrame.from_dict(seasons, orient='index').rename_axis('season').to_csv(out/'seasonal_metrics.csv')
    pd.DataFrame.from_dict(years, orient='index').rename_axis('year').to_csv(out/'yearly_metrics.csv')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1,2,figsize=(12,4)); axes[0].scatter(records.target,records.prediction,s=10,alpha=.6)
    lo,hi = min(records.target.min(),records.prediction.min()),max(records.target.max(),records.prediction.max()); axes[0].plot([lo,hi],[lo,hi],'--',color='gray'); axes[0].set(xlabel='Observed VWC (%)',ylabel='Predicted VWC (%)')
    axes[1].scatter(records.target_day, records.target,s=7,label='Observed'); axes[1].scatter(records.target_day, records.prediction,s=7,label='Persistence'); axes[1].legend(); axes[1].set(ylabel='50 cm VWC (%)'); fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(out/'evaluation.png',dpi=130); plt.close(fig)
    fig,axes = plt.subplots(1,2,figsize=(12,4)); axes[0].hist(records.residual_pred_minus_observed,bins=30); axes[0].axvline(0,color='gray'); axes[0].set(xlabel='Prediction minus observed (pp)',ylabel='Count'); axes[1].scatter(records.target_day,records.residual_pred_minus_observed,s=7); axes[1].axhline(0,color='gray'); axes[1].set(ylabel='Residual (pp)'); fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(out/'residuals.png',dpi=130); plt.close(fig)
    export = {'schema_version':1,'candidate':'persistence','model_version':VERSION,'type':'deterministic_untrained_baseline','formula':'prediction = origin_day_vwc_50cm_percent','input':{'name':'origin_day_vwc_50cm_percent','min':0,'max':100,'unit':'VWC percent','meaning':'observed origin-day mean at 50 cm, >=72 valid 15-minute slots, site scope only'},'output':'estimated_next_day_vwc_50cm_percent','scope':SCOPE,'limitations':LIMITATIONS,'calibrated_interval':None}
    immutable_json(out/'export.json', export)
    probes = [{'origin_day_vwc_50cm_percent':float(row.SM_50cm),'estimated_next_day_vwc_50cm_percent':float(row.prediction),'origin':str(row.origin.date())} for row in records.iloc[:12].itertuples()]
    require(all(estimate(p['origin_day_vwc_50cm_percent']) == p['estimated_next_day_vwc_50cm_percent'] for p in probes), 'Export parity failed')
    immutable_json(out/'reference_predictions.json', {'candidate':'persistence','probes':probes})
    metadata = {'candidate':'persistence','version':VERSION,'trained_ml':False,'qualification':'held-out evaluation completed; standalone service verification pending','metrics':metrics,'seasonal':seasons,'yearly':years,'residual':residual,'validation':freeze['lineage']['validation']['persistence'],'selection_sha256':digest(out/'selection_freeze.json'),'source':'https://doi.org/10.5281/zenodo.22115379','attribution':'CC BY 4.0; retain publisher attribution and processing disclosures','scope':SCOPE,'limitations':LIMITATIONS,'holdout_start':str(records.target_day.min().date()),'holdout_end':str(records.target_day.max().date())}
    immutable_json(out/'metadata.json',metadata)
    (out/'MODEL_CARD.md').write_text('# M05 deterministic persistence candidate\n\n'+SCOPE+'\n\n## Held-out metrics\n\n'+json.dumps(metrics,indent=2)+'\n\n## Limitations\n\n'+'\n'.join('- '+s for s in LIMITATIONS)+'\n\nSource: https://doi.org/10.5281/zenodo.22115379 (CC BY 4.0). See project attribution.\n',encoding='utf-8')
    immutable_json(out/'artifact_manifest.json',{'version':VERSION,'candidate':'persistence','sha256':{n:digest(out/n) for n in ('export.json','reference_predictions.json','metadata.json','MODEL_CARD.md','selection_freeze.json')}})
    files = ['selection_freeze.json','final_started.json','metrics.json','seasonal_metrics.csv','yearly_metrics.csv','residual_analysis.json','test_predictions.csv','evaluation.png','residuals.png','export.json','reference_predictions.json','metadata.json','MODEL_CARD.md','artifact_manifest.json']
    return immutable_json(out/'final.json',{'candidate':'persistence','metrics':metrics,'sha256':{n:digest(out/n) for n in files}})
