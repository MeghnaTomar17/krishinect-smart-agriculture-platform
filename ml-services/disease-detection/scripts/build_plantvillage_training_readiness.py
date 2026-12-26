"""Verify the Stage 3C baseline and build Stage 3D review artifacts."""

from __future__ import annotations

import csv
import json
import math
import re
import statistics
import sys
import textwrap
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE / "src"))
from plantvillage_audit import IMAGE_EXTENSIONS, sha256_file
from training_readiness import (
    eligibility_manifest,
    exact_duplicate_manifest,
    expand_hash_pairs,
    filename_leaf_group_manifest,
    filename_identifier_summary,
    same_hash_groups,
)


RAW = MODULE / "data/raw/plantvillage/raw/color"
INVENTORY = MODULE / "data/metadata/plantvillage_image_inventory.csv"
HASH_PAIRS = MODULE / "data/metadata/plantvillage_perceptual_candidates.csv"
EXISTING_EXACT = MODULE / "data/metadata/plantvillage_exact_duplicate_groups.csv"
SHEETS = MODULE / "reports/plantvillage_candidate_contact_sheets"
MAX_WORKERS = 8
PAGE_PAIR_COUNT = 10


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def verify_current_files(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare current files and streamed SHA-256 values to Stage 3C inventory."""
    expected = {str(row["relative_image_path"]): row for row in records}
    present: dict[str, Path] = {}
    for path in RAW.rglob("*"):
        if path.is_file() and path.suffix.casefold() in IMAGE_EXTENSIONS:
            present[path.relative_to(RAW).as_posix()] = path

    expected_paths, present_paths = set(expected), set(present)
    missing = sorted(expected_paths - present_paths)
    added = sorted(present_paths - expected_paths)
    size_mismatches: list[str] = []
    hash_mismatches: list[str] = []
    checked = 0
    to_hash: list[tuple[str, Path, str]] = []
    for rel in sorted(expected_paths & present_paths):
        expected_bytes = int(float(expected[rel]["file_size_bytes"]))
        if present[rel].stat().st_size != expected_bytes:
            size_mismatches.append(rel)
        else:
            to_hash.append((rel, present[rel], str(expected[rel]["sha256"])))

    print(f"Integrity check: {len(to_hash):,} files queued for streaming SHA-256 verification.", flush=True)
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        future_to_item = {pool.submit(sha256_file, path): (rel, baseline) for rel, path, baseline in to_hash}
        for future in as_completed(future_to_item):
            rel, baseline = future_to_item[future]
            if future.result() != baseline:
                hash_mismatches.append(rel)
            checked += 1
            if checked % 5000 == 0 or checked == len(to_hash):
                print(f"Integrity check: {checked:,}/{len(to_hash):,} hashes verified.", flush=True)

    return {
        "verification_date": date.today().isoformat(),
        "baseline_inventory": "data/metadata/plantvillage_image_inventory.csv",
        "baseline_hash_algorithm": "SHA-256, streamed per file during Stage 3C inventory",
        "baseline_provenance": "Pre-existing local Stage 3C inventory associated with the pinned PlantVillage Git snapshot; inventory is not a signed or immutable external attestation.",
        "verification_scope": "Current supported image paths, file sizes, and SHA-256 values compared with Stage 3C inventory.",
        "baseline_images": len(expected),
        "current_supported_images": len(present),
        "matched_file_count": checked,
        "missing_file_count": len(missing),
        "added_file_count": len(added),
        "size_mismatch_count": len(size_mismatches),
        "sha256_mismatch_count": len(hash_mismatches),
        "missing_path_examples": missing[:10],
        "added_path_examples": added[:10],
        "size_mismatch_examples": size_mismatches[:10],
        "sha256_mismatch_examples": sorted(hash_mismatches)[:10],
        "current_matches_recorded_baseline": not (missing or added or size_mismatches or hash_mismatches),
        "audit_code_mutation_status": "The Stage 3C and Stage 3D audit code paths read raw files and write reports/manifests outside data/raw; they contain no raw-image edit or delete operation.",
        "historical_immutability_status": "Cannot be established retrospectively from a local unsigned inventory. A match shows current files equal the recorded Stage 3C SHA-256 values, not that no change-and-reversion occurred between checks.",
        "cryptographic_integrity_status": "Current bytes were compared cryptographically with the local per-file SHA-256 baseline; baseline authenticity is limited as stated above.",
    }


def verify_exact_groups(exact_rows: list[dict[str, Any]], prior_groups: list[dict[str, str]]) -> dict[str, Any]:
    import ast

    expected_by_path: dict[str, tuple[str, str]] = {}
    for row in exact_rows:
        expected_by_path[str(row["relative_image_path"])] = (
            str(row["sha256"]), str(row["exact_duplicate_group_id"])
        )
    previous: dict[str, str] = {}
    for group in prior_groups:
        paths = ast.literal_eval(group["paths"])
        for path in paths:
            previous[str(path)] = str(group["sha256"])
    current_digests = {path: digest for path, (digest, _) in expected_by_path.items()}
    same_members = current_digests == previous
    return {
        "prior_stage3c_groups": len(prior_groups),
        "stage3d_groups_from_inventory_sha256": len({row["exact_duplicate_group_id"] for row in exact_rows}),
        "stage3d_member_rows": len(exact_rows),
        "membership_matches_stage3c_duplicate_csv": same_members,
        "cross_class_exact_conflict_groups": sum(
            len(set(str(row["class_labels_in_group"]).split(";"))) > 1
            for row in exact_rows
            if row["is_representative"]
        ),
    }


def global_similarity(left_path: Path, right_path: Path) -> tuple[float, float]:
    """Compute global grayscale SSIM and MAE as triage scores, not adjudication."""
    with Image.open(left_path) as image:
        left = np.asarray(image.convert("L"), dtype=np.float64)
    with Image.open(right_path) as image:
        right = np.asarray(image.convert("L"), dtype=np.float64)
    if left.shape != right.shape:
        right = np.asarray(
            Image.fromarray(right.astype(np.uint8)).resize((left.shape[1], left.shape[0]), Image.Resampling.LANCZOS),
            dtype=np.float64,
        )
    mean_left, mean_right = float(left.mean()), float(right.mean())
    variance_left, variance_right = float(left.var()), float(right.var())
    covariance = float(((left - mean_left) * (right - mean_right)).mean())
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ssim = ((2 * mean_left * mean_right + c1) * (2 * covariance + c2)) / (
        (mean_left**2 + mean_right**2 + c1) * (variance_left + variance_right + c2)
    )
    mae = float(np.abs(left - right).mean())
    return float(ssim), mae


def font(size: int) -> ImageFont.ImageFont:
    for face in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(face, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def text_lines(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, max_chars: int, f: ImageFont.ImageFont, fill: str = "#222222") -> int:
    y = xy[1]
    for line in textwrap.wrap(str(text), width=max_chars, break_long_words=True, break_on_hyphens=False) or [""]:
        draw.text((xy[0], y), line, fill=fill, font=f)
        y += 15
    return y


def make_contact_sheets(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    SHEETS.mkdir(parents=True, exist_ok=True)
    for previous in SHEETS.glob("cross_class_*.png"):
        previous.unlink()
    page_capacity, page_width, row_height = PAGE_PAIR_COUNT, 1320, 180
    small, regular, heading = font(11), font(12), font(15)
    page_map: dict[str, tuple[str, int]] = {}
    page_count = math.ceil(len(candidates) / page_capacity)
    for start in range(0, len(candidates), page_capacity):
        page_no = start // page_capacity + 1
        subset = candidates[start : start + page_capacity]
        page = Image.new("RGB", (page_width, 46 + len(subset) * row_height), "white")
        draw = ImageDraw.Draw(page)
        draw.text((14, 12), f"PlantVillage cross-class pHash candidates — page {page_no}/{page_count}", fill="#183b2b", font=heading)
        for offset, row in enumerate(subset):
            y = 42 + offset * row_height
            draw.rectangle((8, y, page_width - 8, y + row_height - 4), outline="#9a9a9a", width=1)
            draw.text((15, y + 5), f"{row['candidate_id']} | {row['pair_class_relation']} | Hamming distance {row['hamming_distance']} | global SSIM {row['global_grayscale_ssim']:.3f} | grayscale MAE {row['grayscale_mae_0_255']:.1f}", fill="#183b2b", font=regular)
            for side, x in (("left", 18), ("right", 670)):
                image_path = RAW / str(row[f"{side}_relative_path"])
                with Image.open(image_path) as original:
                    thumb = original.convert("RGB")
                    thumb.thumbnail((132, 132), Image.Resampling.LANCZOS)
                    page.paste(thumb, (x, y + 29))
                text_x = x + 142
                cy = y + 33
                cy = text_lines(draw, (text_x, cy), f"Class: {row[f'{side}_class_label']}", 72, small)
                cy = text_lines(draw, (text_x, cy), f"Path: {row[f'{side}_relative_path']}", 72, small)
                text_lines(draw, (text_x, cy), f"Crop: {row[f'{side}_crop']} | Disease: {row[f'{side}_disease_label']}", 72, small)
            page_map[str(row["candidate_id"])] = (f"plantvillage_candidate_contact_sheets/cross_class_{page_no:03d}.png", offset + 1)
        page.save(SHEETS / f"cross_class_{page_no:03d}.png", optimize=True)
    return {"directory": "reports/plantvillage_candidate_contact_sheets", "page_count": page_count, "pairs_per_page": page_capacity, "page_map": page_map}


def main() -> None:
    if not RAW.is_dir() or not INVENTORY.is_file() or not HASH_PAIRS.is_file():
        raise FileNotFoundError("Stage 3C raw tree, image inventory, or pHash candidate CSV is missing.")
    records = read_csv(INVENTORY)
    hashes = read_csv(HASH_PAIRS)
    prior_exact = read_csv(EXISTING_EXACT)
    for row in records:
        row["file_size_bytes"] = int(float(row["file_size_bytes"]))
        row["image_width"] = int(float(row["image_width"])) if row["image_width"] else None
        row["image_height"] = int(float(row["image_height"])) if row["image_height"] else None
    integrity = verify_current_files(records)
    integrity_path = MODULE / "reports/plantvillage_integrity_verification.json"
    integrity_path.parent.mkdir(parents=True, exist_ok=True)
    integrity_path.write_text(json.dumps(integrity, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    exact_rows = exact_duplicate_manifest(records)
    exact_check = verify_exact_groups(exact_rows, prior_exact)
    if not exact_check["membership_matches_stage3c_duplicate_csv"]:
        raise RuntimeError("Stage 3D exact duplicate membership does not match Stage 3C SHA-256 group CSV.")

    all_candidates = expand_hash_pairs(records, hashes)
    identical_groups = same_hash_groups(records)
    all_path_by_rel = {str(row["relative_image_path"]): row for row in records}
    cross_candidates = [row for row in all_candidates if row["pair_class_relation"] == "cross_class"]
    for row in cross_candidates:
        ssim, mae = global_similarity(RAW / row["left_relative_path"], RAW / row["right_relative_path"])
        row["global_grayscale_ssim"] = ssim
        row["grayscale_mae_0_255"] = mae
    contact = make_contact_sheets(cross_candidates)
    for row in cross_candidates:
        page, row_on_page = contact["page_map"][str(row["candidate_id"])]
        row["contact_sheet"] = page
        row["contact_sheet_row"] = row_on_page

    within_candidates = [row for row in all_candidates if row["pair_class_relation"] == "within_class"]
    for row in within_candidates:
        row["finding_status"] = "automated_candidate"
        row["human_review_status"] = "not_reviewed"

    leaf_groups = filename_leaf_group_manifest(records)
    eligibility = eligibility_manifest(records, exact_rows, all_candidates, identical_groups, leaf_groups)
    exact_check["cross_class_exact_conflict_groups"] = sum(
        bool(row["cross_class_conflict"]) for row in exact_rows if row["is_representative"]
    )
    class_totals: dict[str, Counter[str]] = defaultdict(Counter)
    class_crop: dict[str, str] = {}
    for row in eligibility:
        label = str(row["original_class_label"])
        class_crop[label] = str(row["crop_label"])
        class_totals[label][str(row["training_eligibility_status"])] += 1
    class_rows = []
    for label in sorted(class_totals, key=str.casefold):
        counts = class_totals[label]
        raw_count = sum(counts.values())
        redundant = counts["redundant_exact_duplicate"]
        class_rows.append(
            {
                "original_class_label": label,
                "crop_label": class_crop[label],
                "raw_inventory_count": raw_count,
                "redundant_exact_duplicate_copies": redundant,
                "count_after_exact_duplicate_exclusion": raw_count - redundant,
                "unresolved_perceptual_review_count": counts["unresolved_review"],
                "currently_eligible_count": counts["eligible"],
            }
        )

    sha_to_paths: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        sha_to_paths[str(row["sha256"])].append(row)
    duplicated = {digest: members for digest, members in sha_to_paths.items() if len(members) > 1}
    per_class_pairs = Counter()
    crop_relation = Counter()
    distance_histogram = Counter()
    candidate_images_cross: set[str] = set()
    for row in cross_candidates:
        pair_classes = " <> ".join(sorted((str(row["left_class_label"]), str(row["right_class_label"]))))
        per_class_pairs[pair_classes] += 1
        crop_relation["same_crop" if row["same_crop_species"] else "different_crop"] += 1
        distance_histogram[str(row["hamming_distance"])] += 1
        candidate_images_cross.update((str(row["left_relative_path"]), str(row["right_relative_path"])))
    all_candidate_images = {
        path
        for row in all_candidates
        for path in (str(row["left_relative_path"]), str(row["right_relative_path"]))
    }
    all_distance_histogram = Counter(str(row["hamming_distance"]) for row in all_candidates)
    ssim_values = [float(row["global_grayscale_ssim"]) for row in cross_candidates]
    mae_values = [float(row["grayscale_mae_0_255"]) for row in cross_candidates]

    uuid_summary = filename_identifier_summary(records)
    outputs = MODULE / "reports"
    write_csv(outputs / "plantvillage_duplicate_group_manifest.csv", exact_rows)
    write_csv(outputs / "plantvillage_perceptual_review_manifest.csv", cross_candidates)
    write_csv(outputs / "plantvillage_within_class_similarity_manifest.csv", within_candidates)
    write_csv(outputs / "plantvillage_identical_phash_group_manifest.csv", identical_groups)
    write_csv(outputs / "plantvillage_filename_leaf_group_manifest.csv", leaf_groups)
    write_csv(outputs / "plantvillage_training_class_availability.csv", class_rows)
    write_csv(MODULE / "data/metadata/plantvillage_training_eligibility.csv", eligibility)

    integrity_path.write_text(json.dumps(integrity, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    class_pair_rows = [{"class_pair": key, "candidate_image_pair_count": value} for key, value in sorted(per_class_pairs.items(), key=lambda item: (-item[1], item[0]))]
    summary = {
        "audit_date": date.today().isoformat(),
        "dataset_id": "plantvillage_color",
        "source_revision": "7f7ecc7e1eaca78107e3affe7cb5abd9427e139a",
        "source_tree_object_raw_color": "6985a76f66926faf50eeae1299ccc50bc01a0a4a",
        "raw_image_changes_by_stage3d_operations": 0,
        "integrity_verification": integrity,
        "integrity_statement": "Current files match the recorded Stage 3C local per-file SHA-256 inventory if current_matches_recorded_baseline is true. This does not prove historical immutability or authenticate the local baseline independently.",
        "original_inventory_count": len(records),
        "original_class_count": len(class_totals),
        "original_crop_count": len({str(row.get("crop_name")) for row in records}),
        "raw_label_changes": 0,
        "exact_duplicate_review": exact_check,
        "exact_duplicate_representatives": len(duplicated),
        "exact_duplicate_redundant_copies": len(exact_rows) - len(duplicated),
        "exact_duplicate_group_rows": len(exact_rows),
        "training_eligibility_status_counts": dict(Counter(str(row["training_eligibility_status"]) for row in eligibility)),
        "image_pair_candidate_unit": "Each row is one unique pair of original relative image paths, expanded across memberships of two distinct pHash buckets.",
        "hash_bucket_pair_count_all_classes": len(hashes),
        "hash_bucket_pair_count_cross_class": len({row["hash_pair_id"] for row in cross_candidates}),
        "expanded_unique_image_pair_count_all_classes": len(all_candidates),
        "expanded_unique_image_pair_count_cross_class": len(cross_candidates),
        "expanded_unique_image_pair_count_within_class": len(within_candidates),
        "pHash_algorithm": "64-bit DCT perceptual hash: grayscale, 32x32 Lanczos, 2D orthonormal DCT, top-left 8x8 coefficients thresholded at median; Hamming radius <=4.",
        "cross_class_distance_distribution_image_pairs": dict(sorted(distance_histogram.items(), key=lambda kv: int(kv[0]))),
        "all_candidate_distance_distribution_image_pairs": dict(sorted(all_distance_histogram.items(), key=lambda kv: int(kv[0]))),
        "cross_class_same_vs_different_crop_image_pairs": dict(crop_relation),
        "cross_class_candidate_unique_images": len(candidate_images_cross),
        "all_candidate_unique_images": len(all_candidate_images),
        "cross_class_affected_class_pairs": class_pair_rows,
        "additional_similarity_metrics": {
            "metric": "global grayscale SSIM and mean absolute pixel error on existing same-size images; screening scores only, not adjudication.",
            "global_grayscale_ssim_min_median_max": [min(ssim_values), statistics.median(ssim_values), max(ssim_values)] if ssim_values else [],
            "grayscale_mae_0_255_min_median_max": [min(mae_values), statistics.median(mae_values), max(mae_values)] if mae_values else [],
        },
        "filename_identifier_analysis": uuid_summary,
        "filename_leaf_group_review": {
            "repeated_explicit_leaf_group_count": len({str(row["filename_leaf_group_id"]) for row in leaf_groups}),
            "images_in_repeated_explicit_leaf_groups": len(leaf_groups),
            "multi_day_group_count": len({str(row["filename_leaf_group_id"]) for row in leaf_groups if row["group_has_multiple_days"]}),
            "all_groups_human_review_pending": True,
            "manifest": "reports/plantvillage_filename_leaf_group_manifest.csv",
        },
        "same_leaf_grouping_conclusion": "A subset of Tomato filenames carries a source-series token plus explicit Leaf number and Day value. Repeated (class, series, leaf) keys support provisional likely-related groups; review the 52 groups (including longitudinal captures) and confirm naming semantics with the source before treating them as authenticated specimen IDs. UUID prefixes are per-file identifiers. Repeated non-Leaf suffixes are heavily reused across classes and are not safe specimen keys. Perceptual-hash links remain unadjudicated candidates.",
        "identical_phash_group_count": len(identical_groups),
        "human_review": {
            "cross_class_image_pairs_not_reviewed": len(cross_candidates),
            "within_class_image_pairs_not_reviewed": len(within_candidates),
            "automated_candidates_are_not_confirmed_duplicates": True,
            "contact_sheet_page_count": contact["page_count"],
            "contact_sheet_pairs_per_page": contact["pairs_per_page"],
        },
        "class_imbalance": {
            "majority_to_minority_ratio_before_duplicate_exclusion": max(int(r["raw_inventory_count"]) for r in class_rows) / min(int(r["raw_inventory_count"]) for r in class_rows),
            "smallest_class_raw_count": min(int(r["raw_inventory_count"]) for r in class_rows),
            "largest_class_raw_count": max(int(r["raw_inventory_count"]) for r in class_rows),
            "classes_retained": len(class_rows),
            "recommendations": [
                "Start with an unweighted cross-entropy baseline and report macro-F1, balanced accuracy, and per-class recall alongside accuracy.",
                "Compare class-weighted cross-entropy in a separate controlled experiment; do not combine it with weighted sampling in the first comparison.",
                "Try weighted sampling as a separate run only if minority recall remains poor; inspect overfitting and calibration.",
                "Use targeted, label-preserving augmentation only after split assignment and review; avoid synthetic copies across splits.",
            ],
        },
        "splitting_strategy_recommendation": "After owner approval and human review, keep exact duplicate groups and any confirmed specimen/leaf groups entirely within one partition; use a stratified group-aware train/validation/test split, report macro-F1, balanced accuracy, and per-class recall, and keep any field-image evaluation set separate. No splits were created.",
        "training_approval": "pending owner approval; unresolved candidate review and licensing conditions remain.",
        "prohibited_operations_performed": [],
    }
    (outputs / "plantvillage_training_readiness.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    counts = summary["training_eligibility_status_counts"]
    imbalance = summary["class_imbalance"]
    pair_lines = "\n".join(f"| {row['class_pair']} | {row['candidate_image_pair_count']} |" for row in class_pair_rows[:20]) or "| None | 0 |"
    class_lines = "\n".join(
        f"| {r['original_class_label']} | {r['raw_inventory_count']} | {r['redundant_exact_duplicate_copies']} | {r['count_after_exact_duplicate_exclusion']} | {r['unresolved_perceptual_review_count']} | {r['currently_eligible_count']} |"
        for r in class_rows
    )
    report = f'''# PlantVillage Training Readiness — Stage 3D

**Audit date:** {summary['audit_date']}{chr(92)}
**Source:** pinned original color tree at commit `{summary['source_revision']}`; tree `{summary['source_tree_object_raw_color']}`.{chr(92)}
**Decision:** readiness manifest prepared; training approval remains pending owner approval and manual candidate review.

## Integrity verification

- Compared all **{integrity['matched_file_count']:,}** current files against per-file SHA-256 and byte-size values in the existing Stage 3C image inventory.
- Missing: {integrity['missing_file_count']}; added: {integrity['added_file_count']}; size mismatches: {integrity['size_mismatch_count']}; SHA-256 mismatches: {integrity['sha256_mismatch_count']}.
- Current tree matches recorded baseline: **{integrity['current_matches_recorded_baseline']}**.
- The audit code has no raw image modification or deletion operation. The SHA-256 baseline is a local Stage 3C inventory, not a signed attestation; this verifies current bytes against that local record. It cannot prove historical immutability or rule out an intervening change followed by restoration.
- Raw files changed by Stage 3D operations: 0; all Stage 3D outputs are in reports/ or data/metadata/.

## Exact duplicates

The Stage 3D SHA-256 grouping reproduced all **{exact_check['stage3d_groups_from_inventory_sha256']} groups / {len(exact_rows)} members** from the Stage 3C exact-duplicate CSV. Each group contains two byte-identical images. There are **{exact_check['cross_class_exact_conflict_groups']} cross-class conflicts**. A deterministic representative is the case-folded lexical first relative path; the other 21 images are marked `redundant_exact_duplicate`. No source files were removed. See `plantvillage_duplicate_group_manifest.csv`.

## Perceptual similarity candidates

The Stage 3C “310 cross-class candidates” counted **hash-bucket pairs**, not unique image pairs. Expanding each bucket membership yields **{summary['expanded_unique_image_pair_count_cross_class']} unique cross-class image pairs**, from {summary['hash_bucket_pair_count_cross_class']} cross-class hash-bucket pairs. Across all classes there are {summary['hash_bucket_pair_count_all_classes']} hash-bucket pairs, expanding to {summary['expanded_unique_image_pair_count_all_classes']} unique image pairs ({summary['expanded_unique_image_pair_count_within_class']} within-class pairs). Each review-manifest row is one pair of relative image paths; pair IDs are deterministic.

The 64-bit pHash is computed from grayscale 32×32 Lanczos images using a 2D DCT; the top-left 8×8 coefficients are thresholded at their median. Candidates use Hamming distance ≤4. Cross-class distances by expanded image pair: `{json.dumps(summary['cross_class_distance_distribution_image_pairs'])}`. By crop: `{json.dumps(summary['cross_class_same_vs_different_crop_image_pairs'])}`. The review manifest records both class labels, crop/disease labels, paths, pHash values, distance, and additional global grayscale SSIM/MAE scores. Those scores prioritize visual review only.

Affected class pairs (top 20 by candidate count):

| Class pair | Candidate image pairs |
|---|---:|
{pair_lines}

All {len(cross_candidates)} cross-class pairs remain **automated candidates, not confirmed duplicates, same-leaf matches, or label errors**. Human review is outstanding. Paginated contact sheets are under `plantvillage_candidate_contact_sheets/` ({contact['page_count']} pages, ten pairs per page). Within-class pair candidates are listed separately in `plantvillage_within_class_similarity_manifest.csv`; no automatic same-leaf conclusion is made.

## Same-leaf grouping feasibility

Filename analysis: {uuid_summary['uuid_shaped_filename_prefixes']:,} UUID-shaped file prefixes are unique. Another {uuid_summary['filenames_without_uuid_separator']:,} legacy names are in `{json.dumps(uuid_summary['filenames_without_uuid_separator_by_class'])}` and use a different naming scheme. The file suffix tokens contain repeated values, but {uuid_summary['repeated_suffix_values_crossing_classes']:,} repeated suffix values occur across multiple class labels, so they are not globally reliable specimen IDs.

There are {uuid_summary['leaf_token_filename_count']:,} filenames with an explicit `Leaf` token, organized into {uuid_summary['unique_class_series_leaf_keys']:,} `(class, series, leaf)` keys. **{summary['filename_leaf_group_review']['repeated_explicit_leaf_group_count']} repeated keys cover {summary['filename_leaf_group_review']['images_in_repeated_explicit_leaf_groups']} images; {summary['filename_leaf_group_review']['multi_day_group_count']} groups include multiple Day values.** These 52 groups are strong filename-based related-image candidates, especially across days, and remain pending source confirmation / human review. See `plantvillage_filename_leaf_group_manifest.csv`. Keep each confirmed group intact in any later split. Dataset documentation describes controlled detached-leaf images and multiple views/sections, so image-level random splitting may leak leaf identity. Similarity links alone are not confirmed same-leaf groups.

## Proposed training eligibility

The manifest status policy is conservative: non-representative byte-identical copies are `redundant_exact_duplicate`; all images in an identical-pHash group, a radius-4 pair, or a repeated explicit `(class, series, Leaf)` filename group are `unresolved_review` until candidate/source adjudication; other images are `eligible` conditional on approval. No label is rewritten. Original 38 classes are preserved.

| Status | Images |
|---|---:|
| eligible | {counts.get('eligible', 0):,} |
| redundant_exact_duplicate | {counts.get('redundant_exact_duplicate', 0):,} |
| unresolved_review | {counts.get('unresolved_review', 0):,} |

Per-class counts after exact duplicate copies are excluded (review-pending images remain visible in their own column):

| Original class | Raw | Exact copies excluded | After exact exclusion | Unresolved review | Currently eligible |
|---|---:|---:|---:|---:|---:|
{class_lines}

The manifest is `data/metadata/plantvillage_training_eligibility.csv` (Git-ignored). It records original relative path and class, crop/disease text, exact group and representative, related candidate IDs, eligibility/reason, mode, and preprocessing action. No split is included.

## Class imbalance and baseline recommendation

Before exact-copy exclusions the majority/minority ratio is **{imbalance['majority_to_minority_ratio_before_duplicate_exclusion']:.2f}:1**; class counts range {imbalance['smallest_class_raw_count']}–{imbalance['largest_class_raw_count']}. The {len(class_rows)} original classes remain represented after proposed exact duplicate exclusions. Small classes risk high-variance estimates and weak per-class recall; overall accuracy alone can conceal this.

Begin only after approval with an unweighted cross-entropy baseline and report macro-F1, balanced accuracy, per-class recall, and accuracy. Compare class-weighted cross-entropy and weighted sampling in separate controlled experiments. Consider targeted, label-preserving augmentation only after group-aware splits; inspect calibration and overfitting. No balancing or augmentation was applied.

## Leakage-aware split recommendation and boundaries

After manual adjudication and owner approval, use a stratified group-aware split so exact duplicate groups and confirmed specimen/leaf groups remain in one partition. Keep field-image evaluation data separate. Choose split ratios only after resolving groups and per-class support. **No train/validation/test split, preprocessing, training, relabeling, raw-file modification, or deletion was performed.** Public model use remains subject to the recorded CC BY-SA 3.0 condition.

## Reproduction

From this module with its `.venv` active: run `python scripts/build_plantvillage_training_readiness.py`. It checks current raw files against the Stage 3C local SHA-256 inventory and writes this report, JSON summary, review manifests, contact sheets, and eligibility CSV. The hash check streams one file at a time through worker threads; it does not load image bytes into memory as a dataset tensor.
'''
    (outputs / "plantvillage_training_readiness.md").write_text(report, encoding="utf-8")

    registry_path = MODULE / "data/metadata/dataset_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    pv = next(item for item in registry["datasets"] if item["dataset_id"] == "plantvillage_color")
    registry["review_date"] = summary["audit_date"]
    registry["approval_status"] = "Stage 3D integrity and readiness manifests prepared. Training remains pending owner approval and human review of perceptual candidates; CC BY-SA 3.0 trained-algorithm condition remains applicable."
    pv["stage3d_integrity_verification"] = {
        "verification_date": integrity["verification_date"],
        "baseline_inventory": integrity["baseline_inventory"],
        "current_matches_recorded_baseline": integrity["current_matches_recorded_baseline"],
        "matched_file_count": integrity["matched_file_count"],
        "missing_file_count": integrity["missing_file_count"],
        "added_file_count": integrity["added_file_count"],
        "size_mismatch_count": integrity["size_mismatch_count"],
        "sha256_mismatch_count": integrity["sha256_mismatch_count"],
        "baseline_is_signed": False,
        "historical_immutability_proven": False,
    }
    pv["training_readiness_status"] = "manifest_prepared_pending_owner_approval_and_human_candidate_review"
    pv["training_approval_status"] = "not_approved"
    pv["acquisition_status"] = "acquired_integrity_verified_pending_training_approval"
    pv["proposed_role_in_krishinect"] = "Stage 3D training-readiness investigation prepared; potential research training remains pending owner approval, human review of perceptual and filename leaf candidates, and adherence to recorded licensing terms."
    pv["usage_restrictions"] = "CC BY-SA 3.0 attribution and share-alike conditions apply. The original release paper states algorithms trained on the data fall under the same license. Acquisition and academic/portfolio audit are owner-authorized. Current image bytes match the local Stage 3C SHA-256 inventory; the baseline is unsigned and does not prove historical immutability. Training remains unapproved pending owner approval and human/source review of unresolved candidate groups. Public model distribution must preserve applicable attribution/licensing and resolve remaining boundaries."
    registry_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"integrity": integrity, "exact_duplicates": exact_check, "pair_counts": {"hash_bucket_pairs": len(hashes), "image_pairs": len(all_candidates), "cross_class_image_pairs": len(cross_candidates), "within_class_image_pairs": len(within_candidates)}, "eligibility": counts, "contact_sheets": contact["page_count"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
