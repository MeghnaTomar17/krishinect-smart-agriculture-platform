"""Leakage-safe splitting, target encoding, and feature preprocessing helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split


DEFAULT_FEATURE_COLUMNS = ("N", "P", "K", "temperature", "humidity", "ph", "rainfall")
DEFAULT_TARGET_COLUMN = "label"
DEFAULT_RANDOM_STATE = 42


@dataclass(frozen=True)
class DatasetSplits:
    """Feature and target splits retaining original row indices for verification."""

    X_train: pd.DataFrame
    X_validation: pd.DataFrame
    X_test: pd.DataFrame
    y_train: pd.Series
    y_validation: pd.Series
    y_test: pd.Series


@dataclass(frozen=True)
class EncodedTargets:
    """Training-fitted label encoder and encoded targets for all splits."""

    encoder: LabelEncoder
    y_train: object
    y_validation: object
    y_test: object


def create_splits(
    frame: pd.DataFrame,
    feature_columns: Sequence[str] = DEFAULT_FEATURE_COLUMNS,
    target_column: str = DEFAULT_TARGET_COLUMN,
    random_state: int = DEFAULT_RANDOM_STATE,
) -> DatasetSplits:
    """Create deterministic 70/15/15 stratified splits without modifying ``frame``."""

    required_columns = [*feature_columns, target_column]
    missing_columns = set(required_columns).difference(frame.columns)
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing_columns)}")

    X = frame.loc[:, feature_columns].copy()
    y = frame.loc[:, target_column].copy()
    X_train, X_temporary, y_train, y_temporary = train_test_split(
        X,
        y,
        test_size=0.30,
        stratify=y,
        random_state=random_state,
    )
    X_validation, X_test, y_validation, y_test = train_test_split(
        X_temporary,
        y_temporary,
        test_size=0.50,
        stratify=y_temporary,
        random_state=random_state,
    )
    return DatasetSplits(X_train, X_validation, X_test, y_train, y_validation, y_test)


def create_scaled_preprocessor() -> Pipeline:
    """Return a StandardScaler pipeline to be fit only on training features."""

    return Pipeline([("standard_scaler", StandardScaler())])


def create_unscaled_preprocessor() -> Pipeline:
    """Return an explicit identity pipeline for future scale-insensitive models."""

    return Pipeline([("identity", FunctionTransformer(validate=False))])


def encode_targets(splits: DatasetSplits) -> EncodedTargets:
    """Fit label encoding on training labels only and transform held-out labels."""

    known_classes = set(splits.y_train)
    unseen_classes = set(splits.y_validation).union(splits.y_test).difference(known_classes)
    if unseen_classes:
        raise ValueError(f"Validation/test labels absent from training data: {sorted(unseen_classes)}")

    encoder = LabelEncoder()
    y_train = encoder.fit_transform(splits.y_train)
    return EncodedTargets(
        encoder=encoder,
        y_train=y_train,
        y_validation=encoder.transform(splits.y_validation),
        y_test=encoder.transform(splits.y_test),
    )
