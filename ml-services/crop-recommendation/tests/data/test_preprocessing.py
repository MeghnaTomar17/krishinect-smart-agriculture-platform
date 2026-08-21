from pathlib import Path

import numpy as np
import pandas as pd

from crop_recommendation.config import PROJECT_ROOT
from crop_recommendation.data.preprocessing import (
    create_scaled_preprocessor,
    create_splits,
    encode_targets,
)


RAW_DATASET_PATH = PROJECT_ROOT.parents[1] / "datasets" / "raw" / "crop_recommendation.csv"


def test_stratified_splits_are_disjoint_and_reproducible() -> None:
    frame = pd.read_csv(RAW_DATASET_PATH)
    splits = create_splits(frame)
    repeated_splits = create_splits(frame)

    assert (len(splits.X_train), len(splits.X_validation), len(splits.X_test)) == (1540, 330, 330)
    assert not set(splits.X_train.index) & set(splits.X_validation.index)
    assert not set(splits.X_train.index) & set(splits.X_test.index)
    assert not set(splits.X_validation.index) & set(splits.X_test.index)
    assert splits.X_train.index.equals(repeated_splits.X_train.index)
    assert (splits.y_train.value_counts() == 70).all()
    assert (splits.y_validation.value_counts() == 15).all()
    assert (splits.y_test.value_counts() == 15).all()


def test_scaler_and_label_encoder_fit_training_data_only() -> None:
    frame = pd.read_csv(RAW_DATASET_PATH)
    splits = create_splits(frame)
    preprocessor = create_scaled_preprocessor()
    scaled_train = preprocessor.fit_transform(splits.X_train)
    encoded_targets = encode_targets(splits)

    scaler = preprocessor.named_steps["standard_scaler"]
    assert np.allclose(scaler.mean_, splits.X_train.mean().to_numpy())
    assert np.allclose(scaled_train.mean(axis=0), 0)
    assert np.allclose(scaled_train.std(axis=0), 1)
    assert len(encoded_targets.encoder.classes_) == 22
