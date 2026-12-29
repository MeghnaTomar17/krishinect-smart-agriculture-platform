"""M05 v2 residual comparison, selection-only. No holdout or final export API."""
import hashlib
import json
import os
import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import HuberRegressor, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from moisture_data import FEATURES

V1_NOTEBOOK = 'd32a34238cc6581b0f2d74c0cde6a84d565f7752955d05b5bb6447808c479465'
V1_FEATURES = '7242891176f1e699cd048f77909e1516b416a5127b17dd3af6d22b184d6f061e'
V1_SPLIT = '7b7e92f2c6cd5dd750b4f8a5a3ac753723c11c3943d5831565f624f95a10d4ac'
V1_BASE = {'mae': .491961, 'rmse': 1.062006, 'r2': .938734}
POLICY = {'minimum_mae_improvement': .05, 'rmse_ratio_max': 1., 'bias_tolerance_pp': .05,
          'season_mae_ratio_max': 1.05, 'min_season_n': 30, 'block_days': 14,
          'bootstrap_reps': 2000, 'seed': 42, 'cv_years': [2018, 2020, 2021]}
CANDIDATES = {'ridge': [{'alpha': a} for a in [1., 10., 100.]],
              'huber': [{'epsilon': e, 'alpha': .01} for e in [1.35, 1.75]],
              'shallow_rf': [{'max_depth': d} for d in [2, 4]]}


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def load_selection(package):
    p = package / 'selection_data'
    manifest = json.loads((p / 'manifest.json').read_text())
    if manifest['v1_features_sha256'] != V1_FEATURES or manifest['v1_split_sha256'] != V1_SPLIT:
        raise ValueError('Unexpected v1 freeze')
    for name, expected in manifest['sha256'].items():
        if digest(p / name) != expected:
            raise ValueError(f'Selection input changed: {name}')
    keys = ['origin', 'target_day', 'split']
    df = pd.read_csv(p / 'features.csv', parse_dates=keys[:2])
    membership = pd.read_csv(p / 'split_manifest.csv', parse_dates=keys[:2])
    if (list(df.columns) != keys + FEATURES + ['target'] or not df[keys].equals(membership)
            or df.split.value_counts().to_dict() != {'train': 1118, 'validation': 651}
            or not df.origin.is_unique or not df.origin.is_monotonic_increasing
            or not (df.target_day - df.origin).dt.days.eq(1).all()
            or not df.loc[df.split.eq('train'), 'target_day'].dt.year.between(2016, 2021).all()
            or not df.loc[df.split.eq('validation'), 'target_day'].dt.year.between(2022, 2023).all()
            or not np.isfinite(df[FEATURES + ['target']]).all().all()):
        raise ValueError('Invalid selection rows or chronology')
    return df


def score(y, pred):
    y, pred = np.asarray(y, dtype=float), np.asarray(pred, dtype=float)
    error = pred - y
    if not len(y) or not np.isfinite(error).all():
        raise ValueError('Empty or nonfinite prediction')
    ss = np.sum((y - y.mean()) ** 2)
    return {'n': len(y), 'mae': float(np.mean(abs(error))), 'rmse': float(np.sqrt(np.mean(error ** 2))),
            'bias': float(error.mean()), 'r2': float(1 - np.sum(error ** 2) / ss) if ss else None}


def check_baseline(val):
    actual = score(val.target, val.SM_50cm)
    for k, expected in V1_BASE.items():
        if abs(actual[k] - expected) > .00000051:
            raise ValueError(f'V1 baseline parity mismatch: {k}')
    return actual


def verify_v1(root):
    """Read only v1 identity/selection; reject any final evaluation already started."""
    v1 = root / 'experiments/v1'
    if any((v1 / n).exists() for n in ('final_started.json', 'final.json')):
        raise ValueError('Holdout already started; v2 protocol not applicable')
    ident = json.loads((v1 / 'identity.json').read_text())
    sel = json.loads((v1 / 'selection.json').read_text())
    if (ident['notebook_source'] != V1_NOTEBOOK
            or digest(root / 'notebooks/M05_Irrigation_EndToEnd.ipynb') != V1_NOTEBOOK
            or ident['frozen_manifest'] != digest(root / 'data/prepared/manifest.json')
            or sel['split_sha256'] != digest(v1 / 'split_manifest.csv')
            or sel['winner'] != 'persistence'
            or any(abs(sel['validation']['persistence'][k] - v) > .00000051 for k, v in V1_BASE.items())):
        raise ValueError('V1 frozen selection/identity mismatch')
    frozen = json.loads((root / 'data/prepared/manifest.json').read_text())
    if frozen['sha256'] != {'features.csv': V1_FEATURES, 'split_manifest.csv': V1_SPLIT}:
        raise ValueError('V1 frozen data manifest mismatch')
    return {n: digest(v1 / n) for n in ('identity.json', 'selection.json', 'split_manifest.csv')}


def folds(train):
    if not train.split.eq('train').all() or not train.target_day.dt.year.between(2016, 2021).all():
        raise ValueError('CV may only use original training rows')
    result = []
    for year in POLICY['cv_years']:
        valid = train.loc[train.target_day.dt.year.eq(year)]
        fit = train.loc[train.target_day.lt(valid.origin.min()) & train.target_day.dt.year.lt(year)]
        if len(valid) < 50 or len(fit) < 100 or fit.target_day.max() >= valid.origin.min():
            raise ValueError('Insufficient or overlapping fold')
        result.append((fit, valid))
    return result


def residual_target(frame):
    return frame.target - frame.SM_50cm


def predict(model, frame):
    return np.asarray(frame.SM_50cm) + model.predict(frame[FEATURES])


def estimator(family, params):
    if family == 'ridge':
        return make_pipeline(StandardScaler(), Ridge(**params))
    if family == 'huber':
        return make_pipeline(StandardScaler(), HuberRegressor(max_iter=1000, **params))
    if family == 'shallow_rf':
        return RandomForestRegressor(n_estimators=60, min_samples_leaf=20, n_jobs=2, random_state=42, **params)
    raise ValueError(family)


def seasonal(frame, pred):
    data = frame.assign(prediction=np.asarray(pred), season=np.where(frame.target_day.dt.month.isin([6, 7, 8, 9]), 'monsoon', 'non_monsoon'))
    return {str(k): score(g.target, g.prediction) for k, g in data.groupby('season')}


def block_upper(val, pred):
    # Paired calendar blocks preserve short-range dependence; no IID-row confidence claim.
    delta = abs(np.asarray(pred) - val.target.to_numpy()) - abs(val.SM_50cm.to_numpy() - val.target.to_numpy())
    blocks = ((val.target_day - val.target_day.min()).dt.days // POLICY['block_days']).to_numpy()
    parts = [delta[blocks == b] for b in np.unique(blocks)]
    rng = np.random.default_rng(POLICY['seed'])
    sampled = [np.concatenate([parts[j] for j in rng.integers(0, len(parts), len(parts))]).mean() for _ in range(POLICY['bootstrap_reps'])]
    return float(np.quantile(sampled, .975))


def acceptance(base, challenger, base_season, challenger_season, upper):
    return {'mae_improvement_at_least_5pct': challenger['mae'] <= base['mae'] * (1 - POLICY['minimum_mae_improvement']),
            'rmse_no_worse': challenger['rmse'] <= base['rmse'],
            'bias_guard': abs(challenger['bias']) <= abs(base['bias']) + POLICY['bias_tolerance_pp'],
            'season_guard': all(base_season[s]['n'] >= POLICY['min_season_n'] and challenger_season[s]['n'] == base_season[s]['n'] and challenger_season[s]['mae'] <= base_season[s]['mae'] * POLICY['season_mae_ratio_max'] for s in ('monsoon', 'non_monsoon')),
            'paired_block_upper_below_zero': upper < 0}


def immutable_json(path, obj):
    obj = json.loads(json.dumps(obj))
    if path.exists():
        if json.loads(path.read_text()) != obj:
            raise ValueError(f'Immutable run evidence differs: {path.name}')
    else:
        tmp = path.with_suffix('.tmp'); tmp.write_text(json.dumps(obj, indent=2) + '\n'); os.replace(tmp, path)
    return obj


def run(root, package, df):
    """Called only by owner in Colab; no test data loaded or evaluated."""
    import importlib.metadata as md
    v1_identity = verify_v1(root)
    train = df.loc[df.split.eq('train')]; val = df.loc[df.split.eq('validation')]
    if len(train) != 1118 or len(val) != 651 or len(df) != len(train) + len(val):
        raise ValueError('Selection only')
    base = check_baseline(val); cv = folds(train)
    out = root / 'experiments/v2-residual'; out.mkdir(parents=True, exist_ok=True)
    identity = {'version': 'v2-residual', 'v1': v1_identity, 'package': digest(package / 'PACKAGE_MANIFEST.json'),
                'helper': digest(package / 'src/residual_v2.py'), 'policy': POLICY, 'candidates': CANDIDATES,
                'python': platform.python_version(), 'deps': {k: md.version(k) for k in ['numpy', 'pandas', 'scikit-learn', 'joblib']}}
    immutable_json(out / 'identity.json', identity)
    if (out / 'selection.json').exists():
        saved = json.loads((out / 'selection.json').read_text())
        for n, h in saved['sha256'].items():
            if digest(out / n) != h: raise ValueError(f'Frozen v2 artifact changed: {n}')
        return saved
    baseline_cv = [score(v.target, v.SM_50cm) for _, v in cv]
    tuning = []
    champions = {}
    for family, settings in CANDIDATES.items():
        trials = []
        for params in settings:
            fold_scores = []
            for fit, valid in cv:
                model = estimator(family, params).fit(fit[FEATURES], residual_target(fit))
                fold_scores.append(score(valid.target, predict(model, valid)))
            # Equal fold weighting avoids dominance by the longest year.
            trial = {'family': family, 'params': params, 'fold_scores': fold_scores,
                     'mean_mae': float(np.mean([s['mae'] for s in fold_scores])),
                     'mean_rmse': float(np.mean([s['rmse'] for s in fold_scores]))}
            trials.append(trial)
        tuning.extend(trials); champions[family] = min(trials, key=lambda t: (t['mean_mae'], t['mean_rmse']))
    challenger = min(champions.values(), key=lambda t: (t['mean_mae'], t['mean_rmse'], t['family']))['family']
    immutable_json(out / 'cv.json', {'folds': [{'train_n': len(f), 'val_n': len(v), 'train_end': str(f.target_day.max().date()), 'val_start': str(v.target_day.min().date()), 'val_end': str(v.target_day.max().date())} for f, v in cv], 'baseline': baseline_cv, 'trials': tuning, 'challenger': challenger})
    baseline_season = seasonal(val, val.SM_50cm)
    results = {'persistence': {'overall': base, 'seasonal': baseline_season}}
    artifacts = ['identity.json', 'cv.json']; pred_table = val[['origin', 'target_day', 'target']].assign(persistence=val.SM_50cm)
    for family, trial in champions.items():
        model_path = out / f'{family}.joblib'; marker = out / f'{family}.json'
        if marker.exists():
            saved = json.loads(marker.read_text())
            if digest(model_path) != saved['sha256'] or saved['params'] != trial['params']: raise ValueError('Candidate integrity mismatch')
            model = joblib.load(model_path)
        else:
            if model_path.exists(): raise ValueError('Interrupted uncommitted candidate; review before resuming')
            model = estimator(family, trial['params']).fit(train[FEATURES], residual_target(train))
            tmp = model_path.with_suffix('.tmp'); joblib.dump(model, tmp, compress=3); os.replace(tmp, model_path)
            immutable_json(marker, {'params': trial['params'], 'sha256': digest(model_path)})
        pred = predict(model, val); pred_table[family] = pred
        results[family] = {'overall': score(val.target, pred), 'seasonal': seasonal(val, pred), 'paired_block_upper': block_upper(val, pred)}
        artifacts += [model_path.name, marker.name]
    # Other families are descriptive only; the CV-locked challenger alone may qualify.
    r = results[challenger]; gates = acceptance(base, r['overall'], baseline_season, r['seasonal'], r['paired_block_upper'])
    gates['training_cv_mae_improves'] = champions[challenger]['mean_mae'] < float(np.mean([s['mae'] for s in baseline_cv]))
    winner = challenger if all(gates.values()) else 'persistence'
    immutable_json(out / 'validation.json', results); artifacts.append('validation.json')
    csv = out / 'validation_predictions.csv'; content = pred_table.to_csv(index=False)
    if csv.exists() and csv.read_text() != content: raise ValueError('Validation predictions changed')
    if not csv.exists():
        tmp = csv.with_suffix('.tmp'); tmp.write_text(content); os.replace(tmp, csv)
    artifacts.append(csv.name)
    return immutable_json(out / 'selection.json', {'winner': winner, 'cv_locked_challenger': challenger, 'gates': gates, 'validation': results,
                          'status': 'validation-only; trained model qualification gap' if winner == 'persistence' else 'validation-only; residual challenger provisionally qualifies',
                          'holdout': 'not accessed, not evaluated', 'sha256': {n: digest(out / n) for n in artifacts}})
