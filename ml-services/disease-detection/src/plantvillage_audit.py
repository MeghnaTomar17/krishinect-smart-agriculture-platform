"""Read-only inventory and duplicate utilities for PlantVillage color images."""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

from PIL import Image, UnidentifiedImageError
import numpy as np


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}

_DCT_SIZE = 32
_DCT_BASIS = np.cos(
    np.pi * (2 * np.arange(_DCT_SIZE)[:, None] + 1) * np.arange(_DCT_SIZE)[None, :] / (2 * _DCT_SIZE)
)
_DCT_BASIS[:, 0] *= 1 / np.sqrt(2)
_DCT_BASIS *= np.sqrt(2 / _DCT_SIZE)


def _phash64(image: Image.Image) -> str:
    """Compute a standard 64-bit DCT perceptual hash using NumPy and Pillow."""
    pixels = np.asarray(
        image.convert("L").resize((_DCT_SIZE, _DCT_SIZE), Image.Resampling.LANCZOS), dtype=np.float64
    )
    coefficients = _DCT_BASIS.T @ pixels @ _DCT_BASIS
    low_frequency = coefficients[:8, :8]
    bits = low_frequency > np.median(low_frequency)
    return np.packbits(bits.reshape(-1), bitorder="big").tobytes().hex()


def parse_class_label(label: str | None) -> tuple[str | None, str | None, str]:
    """Return crop, disease text, and condition without rewriting source labels."""
    if not label or "___" not in label:
        return None, None, "unknown"
    crop, disease = label.split("___", 1)
    condition = "healthy" if "healthy" in disease.casefold() else "diseased"
    return crop, disease, condition


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def scan_dataset(root: Path, source: str) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Stream through a class-folder tree and report every file and unexpected entry."""
    root = Path(root).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Dataset directory does not exist: {root}")

    records: list[dict[str, Any]] = []
    unexpected: list[dict[str, str]] = []
    for entry in sorted(root.iterdir(), key=lambda item: item.name.casefold()):
        if not entry.is_dir():
            unexpected.append({"relative_path": entry.relative_to(root).as_posix(), "entry_type": "file_at_dataset_root"})

    for class_dir in sorted((p for p in root.iterdir() if p.is_dir()), key=lambda item: item.name.casefold()):
        if "___" not in class_dir.name:
            unexpected.append({"relative_path": class_dir.relative_to(root).as_posix(), "entry_type": "unrecognized_class_directory"})
        for path in sorted(class_dir.rglob("*"), key=lambda item: item.as_posix().casefold()):
            relative = path.relative_to(root).as_posix()
            if path.is_dir():
                kind = "empty_directory" if not any(path.iterdir()) else "nested_directory"
                unexpected.append({"relative_path": relative, "entry_type": kind})
                continue
            if path.suffix.casefold() not in IMAGE_EXTENSIONS:
                unexpected.append({"relative_path": relative, "entry_type": "non_image_file"})
                continue

            crop, disease, condition = parse_class_label(class_dir.name)
            row: dict[str, Any] = {
                "relative_image_path": relative,
                "dataset_source": source,
                "original_class_label": class_dir.name,
                "crop_name": crop,
                "disease_name": disease,
                "health_status": condition,
                "file_extension": path.suffix.casefold(),
                "file_size_bytes": path.stat().st_size,
                "image_width": None,
                "image_height": None,
                "aspect_ratio": None,
                "image_mode": None,
                "channel_count": None,
                "readability_status": "unreadable",
                "readability_error": None,
                "sha256": sha256_file(path),
                "phash_64": None,
            }
            try:
                with Image.open(path) as image:
                    image.load()
                    row["image_width"], row["image_height"] = image.size
                    row["aspect_ratio"] = image.width / image.height if image.height else None
                    row["image_mode"] = image.mode
                    row["channel_count"] = len(image.getbands())
                    row["phash_64"] = _phash64(image)
                    row["readability_status"] = "readable"
            except (UnidentifiedImageError, OSError, ValueError, SyntaxError) as error:
                row["readability_error"] = f"{type(error).__name__}: {error}"
            records.append(row)
    return records, unexpected


def summarize_classes(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    counts = Counter(row["original_class_label"] for row in records)
    totals: dict[str, Counter[str]] = defaultdict(Counter)
    for row in records:
        totals[row["original_class_label"]][row["health_status"]] += 1
    return [
        {
            "original_class_label": label,
            "crop_name": parse_class_label(label)[0],
            "disease_name": parse_class_label(label)[1],
            "health_status": parse_class_label(label)[2],
            "image_count": counts[label],
            "healthy_count": totals[label]["healthy"],
            "diseased_count": totals[label]["diseased"],
        }
        for label in sorted(counts, key=str.casefold)
    ]


def _hamming(left: int, right: int) -> int:
    return (left ^ right).bit_count()


class _BKNode:
    __slots__ = ("value", "children")

    def __init__(self, value: int) -> None:
        self.value = value
        self.children: dict[int, _BKNode] = {}


class _BKTree:
    """BK-tree supports radius searches without all-pairs image comparison."""

    def __init__(self) -> None:
        self.root: _BKNode | None = None

    def add(self, value: int) -> None:
        if self.root is None:
            self.root = _BKNode(value)
            return
        node = self.root
        while True:
            distance = _hamming(value, node.value)
            if distance == 0:
                return
            child = node.children.get(distance)
            if child is None:
                node.children[distance] = _BKNode(value)
                return
            node = child

    def search(self, value: int, radius: int) -> list[tuple[int, int]]:
        if self.root is None:
            return []
        matches: list[tuple[int, int]] = []
        stack = [self.root]
        while stack:
            node = stack.pop()
            distance = _hamming(value, node.value)
            if distance <= radius:
                matches.append((node.value, distance))
            low, high = distance - radius, distance + radius
            stack.extend(child for edge, child in node.children.items() if low <= edge <= high)
        return matches


def find_duplicate_groups(
    records: Iterable[dict[str, Any]], phash_radius: int = 4
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Group exact SHA-256 duplicates and nearby pHashes, without image-pair O(n²) scans."""
    rows = list(records)
    exact: dict[str, list[dict[str, Any]]] = defaultdict(list)
    perceptual: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("sha256"):
            exact[row["sha256"]].append(row)
        if row.get("phash_64"):
            perceptual[int(row["phash_64"], 16)].append(row)

    exact_groups = []
    for digest, members in exact.items():
        if len(members) < 2:
            continue
        labels = sorted({str(row["original_class_label"]) for row in members})
        exact_groups.append(
            {
                "sha256": digest,
                "image_count": len(members),
                "class_labels": labels,
                "cross_class_conflict": len(labels) > 1,
                "paths": [row["relative_image_path"] for row in members],
            }
        )

    identical_hash_groups = []
    for value, members in perceptual.items():
        if len(members) < 2:
            continue
        labels = sorted({str(row["original_class_label"]) for row in members})
        identical_hash_groups.append(
            {
                "phash_64": f"{value:016x}",
                "image_count": len(members),
                "distinct_sha256_count": len({row["sha256"] for row in members}),
                "class_labels": labels,
                "cross_class_candidate": len(labels) > 1,
                "paths": [row["relative_image_path"] for row in members],
            }
        )

    tree = _BKTree()
    approximate: list[dict[str, Any]] = []
    for value in sorted(perceptual):
        for other, distance in tree.search(value, phash_radius):
            pair = (other, value) if other < value else (value, other)
            left, right = perceptual[pair[0]], perceptual[pair[1]]
            left_labels = sorted({str(row["original_class_label"]) for row in left})
            right_labels = sorted({str(row["original_class_label"]) for row in right})
            approximate.append(
                {
                    "left_phash": f"{pair[0]:016x}",
                    "right_phash": f"{pair[1]:016x}",
                    "hamming_distance": distance,
                    "left_image_count": len(left),
                    "right_image_count": len(right),
                    "left_class_labels": left_labels,
                    "right_class_labels": right_labels,
                    "cross_class_candidate": bool(set(left_labels) - set(right_labels) or set(right_labels) - set(left_labels)),
                    "left_sample_paths": [row["relative_image_path"] for row in left[:5]],
                    "right_sample_paths": [row["relative_image_path"] for row in right[:5]],
                }
            )
        tree.add(value)
    approximate.sort(key=lambda row: (row["hamming_distance"], row["left_phash"], row["right_phash"]))
    return exact_groups, identical_hash_groups, approximate


def duplicate_summary(
    exact_groups: list[dict[str, Any]],
    identical_hash_groups: list[dict[str, Any]],
    approximate_pairs: list[dict[str, Any]],
) -> dict[str, int]:
    return {
        "exact_duplicate_groups": len(exact_groups),
        "exact_duplicate_images_in_groups": sum(group["image_count"] for group in exact_groups),
        "exact_cross_class_conflict_groups": sum(group["cross_class_conflict"] for group in exact_groups),
        "identical_phash_groups": len(identical_hash_groups),
        "identical_phash_cross_class_candidate_groups": sum(group["cross_class_candidate"] for group in identical_hash_groups),
        "perceptual_candidate_hash_pairs": len(approximate_pairs),
        "perceptual_cross_class_candidate_hash_pairs": sum(pair["cross_class_candidate"] for pair in approximate_pairs),
    }


def pick_deterministic_by_class(records: list[dict[str, Any]], seed: int, limit: int = 1) -> dict[str, list[dict[str, Any]]]:
    """Select stable per-class samples using a seed and lexically sorted paths."""
    import random

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        if row["readability_status"] == "readable":
            grouped[row["original_class_label"]].append(row)
    selected: dict[str, list[dict[str, Any]]] = {}
    for class_index, label in enumerate(sorted(grouped, key=str.casefold)):
        candidates = sorted(grouped[label], key=lambda row: row["relative_image_path"])
        random.Random(seed + class_index).shuffle(candidates)
        selected[label] = candidates[:limit]
    return selected


def safe_relative_paths(records: Iterable[dict[str, Any]]) -> list[str]:
    return [str(row["relative_image_path"]) for row in records]
