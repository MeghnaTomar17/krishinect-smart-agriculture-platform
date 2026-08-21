"""Read-only structural validation for crop recommendation raw datasets."""

from __future__ import annotations

import csv
import hashlib
import math
import statistics
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


EXPECTED_FEATURE_COLUMNS = ("N", "P", "K", "temperature", "humidity", "ph", "rainfall")
EXPECTED_COLUMNS = (*EXPECTED_FEATURE_COLUMNS, "label")


@dataclass(frozen=True)
class NumericSummary:
    count: int
    minimum: float | None
    maximum: float | None
    mean: float | None
    median: float | None
    standard_deviation: float | None


@dataclass(frozen=True)
class DatasetValidation:
    file_path: Path
    sha256: str
    size_bytes: int
    columns: tuple[str, ...]
    row_count: int
    missing_values: dict[str, int]
    duplicate_rows: int
    invalid_numeric_values: dict[str, tuple[str, ...]]
    infinite_values: dict[str, int]
    summaries: dict[str, NumericSummary]
    class_counts: Counter[str]

    @property
    def schema_matches(self) -> bool:
        return self.columns == EXPECTED_COLUMNS


def _sha256(file_path: Path) -> str:
    digest = hashlib.sha256()
    with file_path.open("rb") as dataset_file:
        for block in iter(lambda: dataset_file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _numeric_summary(values: list[float]) -> NumericSummary:
    finite_values = [value for value in values if math.isfinite(value)]
    if not finite_values:
        return NumericSummary(len(values), None, None, None, None, None)
    return NumericSummary(
        count=len(finite_values),
        minimum=min(finite_values),
        maximum=max(finite_values),
        mean=statistics.mean(finite_values),
        median=statistics.median(finite_values),
        standard_deviation=statistics.stdev(finite_values) if len(finite_values) > 1 else 0.0,
    )


def validate_csv(file_path: Path) -> DatasetValidation:
    """Inspect a CSV dataset without modifying its contents."""

    with file_path.open("r", encoding="utf-8-sig", newline="") as dataset_file:
        reader = csv.DictReader(dataset_file)
        columns = tuple(reader.fieldnames or ())
        rows = list(reader)

    missing_values = {column: 0 for column in columns}
    numeric_values = {column: [] for column in EXPECTED_FEATURE_COLUMNS if column in columns}
    invalid_values = {column: [] for column in numeric_values}
    infinite_values = {column: 0 for column in numeric_values}

    for row in rows:
        for column in columns:
            if row.get(column) is None or row[column].strip() == "":
                missing_values[column] += 1
        for column, values in numeric_values.items():
            raw_value = row.get(column, "")
            try:
                value = float(raw_value)
            except (TypeError, ValueError):
                invalid_values[column].append(str(raw_value))
                continue
            values.append(value)
            if not math.isfinite(value):
                infinite_values[column] += 1

    duplicates = len(rows) - len({tuple(row.get(column) for column in columns) for row in rows})
    class_counts = Counter(row["label"] for row in rows) if "label" in columns else Counter()

    return DatasetValidation(
        file_path=file_path,
        sha256=_sha256(file_path),
        size_bytes=file_path.stat().st_size,
        columns=columns,
        row_count=len(rows),
        missing_values=missing_values,
        duplicate_rows=duplicates,
        invalid_numeric_values={key: tuple(value) for key, value in invalid_values.items()},
        infinite_values=infinite_values,
        summaries={column: _numeric_summary(values) for column, values in numeric_values.items()},
        class_counts=class_counts,
    )
