"""Deterministic, inference-time-safe fertilizer feature engineering."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


class FertilizerFeatureEngineer(BaseEstimator, TransformerMixin):
    """Append justified nutrient and pH features without using target metadata.

    This transformer is deliberately stateless. It expects the nine candidate
    predictive fields, keeps them unchanged, and appends six deterministic
    features. Zero nutrient denominators yield a finite ratio of 0.0 rather
    than an infinite value, which lets upstream validation flag unusual input
    without failing an inference request.
    """

    required_columns = (
        "District_Name",
        "Soil_color",
        "Crop",
        "Nitrogen",
        "Phosphorus",
        "Potassium",
        "pH",
        "Rainfall",
        "Temperature",
    )
    engineered_columns = (
        "NPK_total",
        "N_to_P",
        "N_to_K",
        "P_to_K",
        "Dominant_Nutrient",
        "pH_category",
    )

    def fit(self, X: pd.DataFrame, y: object = None) -> "FertilizerFeatureEngineer":
        self._validate_input(X)
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        self._validate_input(X)
        transformed = X.loc[:, self.required_columns].copy()

        nutrients = transformed[["Nitrogen", "Phosphorus", "Potassium"]].apply(
            pd.to_numeric, errors="coerce"
        )
        nitrogen, phosphorus, potassium = (
            nutrients["Nitrogen"],
            nutrients["Phosphorus"],
            nutrients["Potassium"],
        )

        transformed["NPK_total"] = nitrogen + phosphorus + potassium
        transformed["N_to_P"] = self._safe_ratio(nitrogen, phosphorus)
        transformed["N_to_K"] = self._safe_ratio(nitrogen, potassium)
        transformed["P_to_K"] = self._safe_ratio(phosphorus, potassium)

        # idxmax breaks ties consistently in N, P, K order; the original
        # nutrient values remain available so no information is discarded.
        transformed["Dominant_Nutrient"] = nutrients.idxmax(axis=1).map(
            {"Nitrogen": "N", "Phosphorus": "P", "Potassium": "K"}
        ).fillna("Unknown")

        ph = pd.to_numeric(transformed["pH"], errors="coerce")
        transformed["pH_category"] = pd.cut(
            ph,
            bins=[-np.inf, 6.5, 7.5, np.inf],
            labels=["Acidic", "Neutral-ish", "Alkaline"],
            right=False,
        ).astype("string").fillna("Unknown")

        return transformed.loc[:, list(self.required_columns + self.engineered_columns)]

    def get_feature_names_out(self, input_features: object = None) -> np.ndarray:
        return np.asarray(self.required_columns + self.engineered_columns, dtype=object)

    @staticmethod
    def _safe_ratio(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
        result = np.divide(
            numerator.to_numpy(dtype=float),
            denominator.to_numpy(dtype=float),
            out=np.zeros(len(numerator), dtype=float),
            where=denominator.to_numpy(dtype=float) != 0,
        )
        return pd.Series(result, index=numerator.index, dtype=float)

    @classmethod
    def _validate_input(cls, X: pd.DataFrame) -> None:
        if not isinstance(X, pd.DataFrame):
            raise TypeError("FertilizerFeatureEngineer requires a pandas DataFrame.")
        missing = set(cls.required_columns) - set(X.columns)
        if missing:
            raise ValueError(f"Missing required feature columns: {sorted(missing)}")
        numeric_columns = ["Nitrogen", "Phosphorus", "Potassium", "pH", "Rainfall", "Temperature"]
        numeric = X.loc[:, numeric_columns].apply(pd.to_numeric, errors="coerce")
        if numeric.isna().any().any() or not np.isfinite(numeric).all().all():
            raise ValueError("Numeric feature values must be finite and parseable at inference time.")
