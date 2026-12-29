"""M04 regional APY data audit, strictly historical features and frozen splits."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

KEY = ["state", "district", "crop", "season"]
CATEGORICAL = KEY
NUMERIC = ["year", "historical_median", "historical_last", "historical_count", "years_since_last"]
FEATURES = CATEGORICAL + NUMERIC
TARGET = "yield_t_ha"
# Only crops for which DES normal estimates explicitly use tonnes, not bales/nuts.
CROPS = {"rice", "wheat", "maize", "jowar", "bajra", "groundnut", "gram",
         "arhar/tur", "soyabean", "sunflower", "rapeseed &mustard",
         "sugarcane"}
SEASONS = {"kharif", "rabi", "summer", "autumn", "winter", "zaid"}
ALIASES = {
    "state": ("state_name", "state", "state_raw"),
    "district": ("district_name", "district", "district_raw"),
    "crop": ("crop", "crop_name"), "season": ("season",),
    "year": ("crop_year", "year"), "area": ("area", "area_"),
    "production": ("production", "production_"),
}
UNIT_SOURCE = "https://desagri.gov.in/wp-content/uploads/2022/07/Agricultural-Statistics-at-a-Glance-2021.pdf#page=67"
SOURCE = "https://yashveeeeeeer.github.io/india-geodata/datasets/economy-district-crops/"
ARCHIVE_SHA256 = "33995c5f77bb756d07f704a979b849953baaf4afcc21653431c644a510a13166"
CSV_SHA256 = "b2cc1ed1830fa88a4473ed48177732dd61dbe7a1b41c906a16fc6a44e12f9a60"
LICENSE = "https://opendatacommons.org/licenses/by/1-0/"
# Conservative gross anomaly quarantine, not agronomic maximums or tuned thresholds.
MAX_YIELD = {c: (200.0 if c == "sugarcane" else 20.0 if c in
                {"rice", "wheat", "maize", "jowar", "bajra"} else 10.0) for c in CROPS}


def sha256(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def atomic_write(path, writer):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    os.close(fd)
    tmp = Path(name)
    try:
        writer(tmp)
        with tmp.open("r+b") as fh:
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def write_json(path, value):
    atomic_write(path, lambda p: p.write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8"))


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_csv(path, frame):
    atomic_write(path, lambda p: frame.to_csv(p, index=False, lineterminator="\n", float_format="%.17g"))


def clean_text(series):
    return series.astype("string").str.strip().str.replace(r"\s+", " ", regex=True).str.casefold()


def parse_year(value):
    if pd.isna(value):
        return np.nan
    text = str(value).strip()
    match = re.fullmatch(r"(\d{4})(?:\.0|[-/](\d{2}|\d{4}))?", text)
    if not match:
        return np.nan
    year = int(match[1])
    if match[2] and int(match[2]) != ((year + 1) % 100 if len(match[2]) == 2 else year + 1):
        return np.nan
    return year if 1900 <= year <= 2026 else np.nan


def load_source(path):
    path = Path(path)
    if path.suffix.lower() != ".csv":
        raise ValueError("Use original official CSV; no automatic alternative source mapping")
    if path.stat().st_size == 0 or path.stat().st_size > 250_000_000:
        raise ValueError("Empty or unexpectedly large source")
    frame = pd.read_csv(path, dtype="string", encoding="utf-8-sig", low_memory=False)
    frame.columns = [re.sub(r"\s+", "_", str(c).strip().casefold()) for c in frame.columns]
    if frame.columns.duplicated().any():
        raise ValueError("Duplicate normalized columns")
    renamed = {}
    for field, candidates in ALIASES.items():
        matches = [c for c in candidates if c in frame]
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one source field for {field}; got {matches}")
        renamed[matches[0]] = field
    frame = frame.rename(columns=renamed)
    return frame


def audit_clean(path):
    raw = load_source(path)
    required = {"state_code", "district_code", "crop_code", "area_unit", "production_unit", "yield_unit", "yield"}
    if not required <= set(raw):
        raise ValueError(f"Missing source metadata: {sorted(required-set(raw))}")
    # Stable codes are checked before name-based identity can be used. No boundary harmonization assumed.
    if (raw.groupby(["state", "district"])["district_code"].nunique() > 1).any():
        raise ValueError("District names ambiguous within a state")
    if (raw.groupby("district_code")["state_code"].nunique() > 1).any():
        raise ValueError("District codes cross states")
    data = raw[KEY + ["year", "area", "production"]].copy()
    for col in KEY:
        data[col] = clean_text(data[col])
    data["year"] = data["year"].map(parse_year)
    for col in ["area", "production"]:
        data[col] = pd.to_numeric(data[col], errors="coerce").astype(float)
    audit = {"source_sha256": sha256(path), "source_bytes": Path(path).stat().st_size,
             "raw_rows": len(raw), "raw_columns": list(raw.columns),
             "missing_per_required_field": {c: int(data[c].isna().sum()) for c in data},
             "raw_crop_counts": {str(k): int(v) for k, v in data["crop"].value_counts().items()},
             "raw_season_counts": {str(k): int(v) for k, v in data["season"].value_counts().items()},
             "exclusions": {}, "unit_source": UNIT_SOURCE}
    def exclude(name, mask):
        nonlocal data
        mask = mask.fillna(True)
        audit["exclusions"][name] = int(mask.sum())
        data = data.loc[~mask].copy()
    exclude("missing_or_empty_key", data[KEY].isna().any(axis=1) | data[KEY].eq("").any(axis=1))
    exclude("invalid_year_or_numeric", data[["year", "area", "production"]].isna().any(axis=1)
            | ~np.isfinite(data[["year", "area", "production"]]).all(axis=1))
    # Exact, documented mass-unit crops only; no implicit conversion of bales or nuts.
    exclude("unapproved_crop_units", ~data["crop"].isin(CROPS))
    exclude("unsupported_or_aggregate_season", ~data["season"].isin(SEASONS))
    area_unit = clean_text(raw.loc[data.index, "area_unit"])
    prod_unit = clean_text(raw.loc[data.index, "production_unit"])
    yield_unit = clean_text(raw.loc[data.index, "yield_unit"])
    exclude("explicit_unit_mismatch", ~area_unit.eq("hectare") | ~prod_unit.eq("tonnes")
            | ~yield_unit.eq("tonnes/hectare"))
    exclude("nonpositive_area_or_negative_production", (data["area"] <= 0) | (data["production"] < 0))
    data["year"] = data["year"].astype(int)
    # Identical normalized observations collapse; inconsistent duplicate groups are quarantined.
    exclude("exact_duplicate", data.duplicated(KEY + ["year", "area", "production"]))
    exclude("conflicting_key_year", data.duplicated(KEY + ["year"], keep=False))
    data[TARGET] = data["production"] / data["area"]
    exclude("nonfinite_target", ~np.isfinite(data[TARGET]))
    reported = pd.to_numeric(raw.loc[data.index, "yield"], errors="coerce")
    exclude("reported_ratio_disagreement", reported.isna() | ((data[TARGET] - reported).abs() > 0.000501))
    # Gross anomalous records quarantined without rescaling or inventing labels.
    high = data[TARGET] > data["crop"].map(MAX_YIELD)
    audit["quarantined_high_yield_rows"] = data.loc[high, KEY+["year","area","production",TARGET]].to_dict("records")
    exclude("gross_yield_anomaly", high)
    data = data.sort_values(KEY + ["year"]).reset_index(drop=True)
    if data.empty:
        raise ValueError("No eligible records after conservative cleaning")
    # Flag (do not silently clip or remove) implausible unit/measurement candidates.
    suspicious = data[TARGET] > data["crop"].map(MAX_YIELD)
    audit.update({"clean_rows": len(data), "suspicious_high_yield_rows": int(suspicious.sum()),
                  "year_min": int(data.year.min()), "year_max": int(data.year.max()),
                  "states": int(data.state.nunique()), "districts": int(data[["state","district"]].drop_duplicates().shape[0]),
                  "crops": sorted(data.crop.unique().tolist()), "seasons": sorted(data.season.unique().tolist()),
                  "suspicious_examples": data.loc[suspicious, KEY+["year", TARGET]].head(30).to_dict("records")})
    audit["zero_production_rows_retained"] = int(data.production.eq(0).sum())
    audit["quality_screen_limits_t_ha"] = MAX_YIELD
    return data, audit


def freeze_splits(data, validation_years=3, test_years=3):
    years = sorted(data.year.unique())
    n = validation_years + test_years
    if len(years) < n + 4:
        raise ValueError("Insufficient chronological coverage")
    if validation_years < 1 or test_years < 1:
        raise ValueError("Both holdouts required")
    train_end = int(years[-n-1])
    val_end = int(years[-test_years-1])
    out = data.copy()
    out["split"] = np.where(out.year <= train_end, "train",
                            np.where(out.year <= val_end, "validation", "test"))
    # Hash identity, not row position. Year groups never cross split boundaries.
    out["row_id"] = out.apply(lambda r: hashlib.sha256(json.dumps(
        [r[k] for k in KEY] + [int(r.year)], ensure_ascii=False).encode()).hexdigest(), axis=1)
    if out.row_id.duplicated().any():
        raise ValueError("Nonunique group-year identity")
    return out, {"train_end": train_end, "validation_end": val_end, "test_end": int(years[-1]),
                 "counts": {k: int(v) for k, v in out.split.value_counts().items()}}


def build_features(split, min_history=3):
    """All holdout features see ONLY the training-period snapshot. Training rows
    use only years strictly earlier than their own (never same-year targets)."""
    train = split.loc[split.split.eq("train")].copy()
    histories = {}
    records = []
    for key, group in train.groupby(KEY, sort=True):
        group = group.sort_values("year")
        past = []
        for _, row in group.iterrows():
            if len(past) >= min_history:
                records.append(_feature(row, past))
            past.append((int(row["year"]), float(row[TARGET])))
        if len(past) >= min_history:
            histories[tuple(key)] = past
    for _, row in split.loc[~split.split.eq("train")].iterrows():
        past = histories.get(tuple(row[k] for k in KEY))
        if past:
            records.append(_feature(row, past))
    result = pd.DataFrame(records)
    if result.empty or set(result.split) != {"train","validation","test"}:
        raise ValueError("Insufficient supported history in a split")
    for label in ["train","validation","test"]:
        if not (result.loc[result.split.eq(label), "historical_count"] >= min_history).all():
            raise AssertionError("Insufficient history")
    return result, histories


def _feature(row, past):
    if max(y for y, _ in past) >= int(row["year"]):
        raise AssertionError("Prediction-period or future target leakage")
    out = {k: row[k] for k in KEY}
    out.update({"year": int(row["year"]), "historical_median": float(np.median([v for _, v in past])),
                "historical_last": past[-1][1], "historical_count": len(past),
                "years_since_last": int(row["year"]) - past[-1][0]})
    for col in ["row_id", "split", TARGET]:
        if col in row:
            out[col] = row[col]
    return out


def prediction_row(history, request, train_end, max_year):
    if set(request) != set(KEY + ["year"]):
        raise ValueError("Unsupported input fields; only crop/state/district/season/year")
    key = tuple(re.sub(r"\s+", " ", str(request[k]).strip()).casefold() for k in KEY)
    if type(request["year"]) is not int or not train_end < request["year"] <= max_year:
        raise ValueError("Prediction year outside validated horizon")
    if key not in history:
        raise ValueError("Unsupported crop-region-season history")
    row = dict(zip(KEY,key))
    row["year"] = request["year"]
    return pd.DataFrame([_feature(row, history[key])])[FEATURES]
