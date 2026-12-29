"""Bounded model comparison; immutable validation selection and verified export."""
from __future__ import annotations

import importlib.metadata as md
import json
import platform
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from m04_data import (CATEGORICAL, FEATURES, KEY, NUMERIC, TARGET, atomic_write,
                      prediction_row, read_json, sha256, write_csv, write_json)

SEED = 42
CANDIDATES = ["historical_median", "ridge", "random_forest", "extra_trees", "xgboost", "catboost"]


class HistoricalMedian(RegressorMixin, BaseEstimator):
    def fit(self, X, y):
        self.n_features_in_ = X.shape[1]
        return self

    def predict(self, X):
        return X["historical_median"].to_numpy(dtype=float)


def model_specs(threads=2, gpu=False, candidates=CANDIDATES):
    if threads not in range(1, 9):
        raise ValueError("Choose 1-8 CPU threads")
    configs = {
        "historical_median": {},
        "ridge": {"alpha": 10.0, "solver": "lsqr"},
        "random_forest": {"n_estimators": 80, "max_depth": 14, "min_samples_leaf": 5,
                          "max_features": 0.7, "n_jobs": threads, "random_state": SEED},
        "extra_trees": {"n_estimators": 100, "max_depth": 16, "min_samples_leaf": 4,
                        "max_features": 0.7, "n_jobs": threads, "random_state": SEED},
        "xgboost": {"n_estimators": 250, "max_depth": 5, "learning_rate": 0.05,
                    "subsample": 0.85, "colsample_bytree": 0.8, "tree_method": "hist",
                    "device": "cuda" if gpu else "cpu", "n_jobs": threads, "random_state": SEED},
        "catboost": {"iterations": 250, "depth": 6, "learning_rate": 0.05,
                     "loss_function": "RMSE", "task_type": "GPU" if gpu else "CPU",
                     "thread_count": threads, "random_seed": SEED, "verbose": False,
                     "allow_writing_files": False},
    }
    if not candidates or "historical_median" not in candidates or len(set(candidates)) != len(candidates):
        raise ValueError("Baseline and unique candidate list required")
    return {c: configs[c] for c in candidates}


def make_model(name, params):
    if name == "historical_median":
        return HistoricalMedian()
    if name == "ridge":
        reg = Ridge(**params)
    elif name == "random_forest":
        reg = RandomForestRegressor(**params)
    elif name == "extra_trees":
        reg = ExtraTreesRegressor(**params)
    elif name == "xgboost":
        from xgboost import XGBRegressor
        reg = XGBRegressor(**params)
    elif name == "catboost":
        from catboost import CatBoostRegressor
        # Native categories avoid huge dense one-hot matrices; column names stable.
        return CatBoostRegressor(**params, cat_features=CATEGORICAL)
    else:
        raise ValueError(name)
    prep = ColumnTransformer([
        ("cats", OneHotEncoder(handle_unknown="ignore", dtype=np.float32), CATEGORICAL),
        ("nums", StandardScaler(), NUMERIC)], sparse_threshold=1.0)
    return Pipeline([("preprocessing", prep), ("regressor", reg)])


def pred(model, X):
    values = np.asarray(model.predict(X), dtype=float)
    if values.shape != (len(X),) or not np.isfinite(values).all():
        raise ValueError("Invalid model predictions")
    # Yield cannot be negative; apply same deterministic rule for validation/test/serving.
    return np.maximum(values, 0)


def metrics(y, p):
    y, p = np.asarray(y, dtype=float), np.asarray(p, dtype=float)
    if len(y) == 0 or not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError("Invalid evaluation vectors")
    return {"count": len(y), "mae": float(mean_absolute_error(y,p)),
            "rmse": float(np.sqrt(mean_squared_error(y,p))),
            "r2": float(r2_score(y,p)) if len(y)>1 and np.ptp(y)>0 else None,
            "bias": float(np.mean(p-y))}


def versions():
    result = {"python": platform.python_version()}
    for package in ["numpy","pandas","scikit-learn","joblib","xgboost","catboost","matplotlib"]:
        try:
            result[package] = md.version(package)
        except md.PackageNotFoundError:
            result[package] = None
    return result


def bind_run(run, identity):
    run = Path(run)
    run.mkdir(parents=True, exist_ok=True)
    path = run / "run_identity.json"
    if path.exists():
        if read_json(path) != identity:
            raise ValueError("Run identity changed; select a new run ID (do not overwrite)")
    else:
        if any(run.iterdir()):
            raise ValueError("Unbound nonempty run directory")
        write_json(path, identity)
    return run


def dump_model(path, model):
    atomic_write(path, lambda p: joblib.dump(model, p, compress=3))


def verified_load(path, digest):
    # Only load trusted locally generated artifacts; a checksum is not authentication.
    if sha256(path) != digest:
        raise ValueError("Artifact checksum mismatch")
    return joblib.load(path)


def train_candidates(run, features, specs):
    run = Path(run)
    if set(features.split.unique()) != {"train", "validation"}:
        raise ValueError("Candidate selection requires only train and validation rows")
    train = features.loc[features.split.eq("train")]
    val = features.loc[features.split.eq("validation")]
    results = []
    freeze = run / "selection.json"
    for name, params in specs.items():
        base = run / "candidates" / name
        model_path, marker = base / "model.joblib", base / "completed.json"
        if marker.exists():
            record = read_json(marker)
            if record["params"] != params or record["name"] != name:
                raise ValueError("Candidate configuration mismatch")
            if sha256(model_path) != record["sha256"]:
                raise ValueError("Completed model checksum mismatch")
            results.append(record)
            continue
        if freeze.exists():
            raise ValueError("Selection frozen; cannot train missing candidate")
        model = make_model(name, params)
        start = time.perf_counter()
        model.fit(train[FEATURES], train[TARGET])
        elapsed = time.perf_counter()-start
        p = pred(model, val[FEATURES])
        score = metrics(val[TARGET],p)
        probe = val[FEATURES].iloc[:1]
        pred(model,probe)
        times = []
        for _ in range(10):
            t = time.perf_counter()
            pred(model,probe)
            times.append((time.perf_counter()-t)*1000)
        dump_model(model_path, model)
        digest = sha256(model_path)
        restored = verified_load(model_path,digest)
        np.testing.assert_allclose(pred(restored,probe),pred(model,probe),rtol=1e-5,atol=1e-7)
        record = {"name":name,"params":params,"validation":score,"fit_seconds":elapsed,
                  "median_single_inference_ms":float(np.median(times)),
                  "bytes":model_path.stat().st_size,"sha256":digest}
        write_json(marker,record)  # completed marker published only after verified artifact
        results.append(record)
        del restored, model
    write_json(run/"validation_comparison.json",results)
    return results


def freeze_selection(run, results):
    # Validation MAE primary, then RMSE, then size and fixed deterministic order.
    winner = min(results, key=lambda r:(r["validation"]["mae"],r["validation"]["rmse"],
                                       r["bytes"],CANDIDATES.index(r["name"])))
    frozen={"criterion":"validation MAE, RMSE, artifact bytes, fixed candidate order",
            "winner":winner,"all_candidates":results}
    path=Path(run)/"selection.json"
    if path.exists():
        if read_json(path) != frozen:
            raise ValueError("Frozen model selection mismatch")
    else:
        write_json(path,frozen)
    return frozen


def grouped_errors(test, predicted):
    scored=test[KEY+["year", "row_id",TARGET]].copy()
    scored["prediction_t_ha"]=predicted
    scored["error_t_ha"]=predicted-scored[TARGET]
    groups=[]
    for col in ["crop","state","season","year"]:
        for key,g in scored.groupby(col,sort=True):
            groups.append({"group_type":col,"group":str(key),**metrics(g[TARGET],g.prediction_t_ha)})
    return scored,pd.DataFrame(groups)


def finalize(run, features, history, split_info, audit):
    run=Path(run)
    selection=read_json(run/"selection.json")
    winner=selection["winner"]
    model=verified_load(run/"candidates"/winner["name"]/"model.joblib",winner["sha256"])
    test=features.loc[features.split.eq("test")]
    # Holdout is evaluated only after selection. Completed report is returned unchanged.
    marker=run/"final_completed.json"
    if marker.exists():
        done=read_json(marker)
        if done["selection_sha256"] != sha256(run/"selection.json"):
            raise ValueError("Final report selection changed")
        for name,digest in done["sha256"].items():
            if sha256(run/name)!=digest:
                raise ValueError("Final export integrity failure")
        return read_json(run/"test_metrics.json")
    p=pred(model,test[FEATURES])
    score=metrics(test[TARGET],p)
    scored,grouped=grouped_errors(test,p)
    write_csv(run/"test_predictions.csv",scored)
    write_csv(run/"grouped_test_errors.csv",grouped)
    write_json(run/"test_metrics.json",score)
    supported=pd.DataFrame([dict(zip(KEY,k)) | {"historical_years":len(v),"latest_year":v[-1][0]}
                            for k,v in sorted(history.items())])
    write_csv(run/"supported_coverage.csv",supported)
    artifact=run/"export"/"yield_pipeline.joblib"
    bundle={"model":model,"history":history,"train_end":split_info["train_end"],
            "max_year":split_info["test_end"],"features":FEATURES,"version":"1.0.0-candidate"}
    dump_model(artifact,bundle)
    digest=sha256(artifact)
    restored=verified_load(artifact,digest)
    req={k:test.iloc[0][k] for k in KEY}|{"year":int(test.iloc[0].year)}
    row=prediction_row(restored["history"],req,restored["train_end"],restored["max_year"])
    np.testing.assert_allclose(pred(restored["model"],row),p[:1],rtol=1e-5,atol=1e-7)
    metadata={"version":bundle["version"],"selected":winner,"test":score,"dataset_sha256":audit["source_sha256"],
              "split":split_info,"features":FEATURES,"request_fields":KEY+["year"],
              "output_unit":"tonnes/hectare","scope":"district-level historical statistical estimate",
              "interval":None,"supported_combinations":len(supported),"artifact_sha256":digest,
              "environment":versions(),"limitations":["No individual-farm prediction","Historical district boundaries may change",
              "Frozen training-history snapshot; no realized prediction-period weather or area",
              "Historical publication dates and revision vintages unavailable; real-time feature availability unverified",
              "No calibrated prediction interval; no unsupported territory or crop extrapolation",
              "Only years within evaluated historical horizon; future-year qualification requires new validation"]}
    write_json(run/"export"/"model_metadata.json",metadata)
    write_json(run/"export"/"feature_schema.json",{"input":KEY+["year"],"internal_features":FEATURES,
                "unit":"t/ha","supported_coverage":"../supported_coverage.csv","reject_unknown":True})
    plots(run, scored, grouped, model, features)
    card=f"""# M04 regional yield candidate

Dataset SHA-256: {audit['source_sha256']}
Selected: {winner['name']} using validation only.
Validation: {winner['validation']}
Held-out: {score}
Scope: district/crop/season statistical estimate in tonnes/hectare; never an individual farm claim.
Training history is frozen at {split_info['train_end']}; evaluated horizon ends {split_info['test_end']}.
Historical publication dates and revision vintages are unavailable; no real-time forecast claim.
No calibrated interval or future-year extrapolation. See provenance/audit, support and grouped-error files.
"""
    atomic_write(run/"MODEL_CARD.md",lambda q:q.write_text(card,encoding="utf-8"))
    names=["test_metrics.json","test_predictions.csv","grouped_test_errors.csv","supported_coverage.csv",
           "export/yield_pipeline.joblib","export/model_metadata.json","export/feature_schema.json","MODEL_CARD.md",
           "plots/heldout_errors.png","plots/feature_importance.csv","plots/feature_importance.png"]
    checks={n:sha256(run/n) for n in names}
    write_json(run/"export"/"manifest.json",{"sha256":{n.removeprefix("export/"):v for n,v in checks.items() if n.startswith("export/")}})
    checks["export/manifest.json"]=sha256(run/"export"/"manifest.json")
    write_json(marker,{"selection_sha256":sha256(run/"selection.json"),"sha256":checks})
    return score


def plots(run, scored, grouped, model, features):
    import matplotlib.pyplot as plt
    from sklearn.inspection import permutation_importance
    plot=run/"plots"
    plot.mkdir(exist_ok=True)
    fig,axes=plt.subplots(1,2,figsize=(12,5))
    sample=scored.sample(min(len(scored),5000),random_state=SEED)
    axes[0].scatter(sample[TARGET],sample.prediction_t_ha,s=5,alpha=.3)
    lim=max(sample[TARGET].max(),sample.prediction_t_ha.max())
    axes[0].plot([0,lim],[0,lim],color="black")
    axes[0].set(xlabel="Observed t/ha",ylabel="Predicted t/ha",title="Frozen holdout")
    axes[1].hist(scored.error_t_ha,bins=40)
    axes[1].set(xlabel="Prediction minus observed (t/ha)",title="Held-out residuals")
    fig.tight_layout()
    atomic_write(plot/"heldout_errors.png",lambda p:fig.savefig(p,format="png",dpi=140))
    plt.close(fig)
    # Explain on validation only, never tune on test. MAE change from permuting each input.
    v=features.loc[features.split.eq("validation")].sample(
        min(2000,int(features.split.eq("validation").sum())),random_state=SEED)
    def scorer(est,X,y):
        return -mean_absolute_error(y,pred(est,X))
    imp=permutation_importance(model,v[FEATURES],v[TARGET],scoring=scorer,n_repeats=3,random_state=SEED,n_jobs=1)
    frame=pd.DataFrame({"feature":FEATURES,"mean_mae_increase":imp.importances_mean,
                        "std":imp.importances_std}).sort_values("mean_mae_increase")
    write_csv(plot/"feature_importance.csv",frame)
    fig,ax=plt.subplots(figsize=(8,5))
    ax.barh(frame.feature,frame.mean_mae_increase)
    ax.set_xlabel("Validation MAE increase after permutation (not causal)")
    fig.tight_layout()
    atomic_write(plot/"feature_importance.png",lambda p:fig.savefig(p,format="png",dpi=140))
    plt.close(fig)
