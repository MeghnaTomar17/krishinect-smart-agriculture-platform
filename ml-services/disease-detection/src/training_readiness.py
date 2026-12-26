"""Build transparent Stage 3D duplicate and training-readiness manifests."""

from __future__ import annotations

from collections import defaultdict
from pathlib import PurePosixPath
from typing import Any, Iterable


def _sort_path(row: dict[str, Any]) -> tuple[str, str]:
    path = str(row["relative_image_path"])
    return path.casefold(), path


def exact_duplicate_manifest(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return one row per member of SHA-256 verified duplicate groups."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        digest = str(row.get("sha256") or "")
        if digest:
            groups[digest].append(row)
    groups_with_members = [
        (digest, sorted(members, key=_sort_path))
        for digest, members in groups.items()
        if len(members) > 1
    ]
    groups_with_members.sort(key=lambda item: _sort_path(item[1][0]))
    output: list[dict[str, Any]] = []
    for index, (digest, members) in enumerate(groups_with_members, start=1):
        representative = str(members[0]["relative_image_path"])
        labels = sorted({str(row["original_class_label"]) for row in members})
        group_id = f"EXACT-{index:04d}"
        for row in members:
            path = str(row["relative_image_path"])
            is_representative = path == representative
            output.append(
                {
                    "exact_duplicate_group_id": group_id,
                    "sha256": digest,
                    "relative_image_path": path,
                    "original_class_label": row["original_class_label"],
                    "class_labels_in_group": ";".join(labels),
                    "cross_class_conflict": len(labels) > 1,
                    "representative_path": representative,
                    "is_representative": is_representative,
                    "exact_duplicate_disposition": "representative" if is_representative else "redundant_exact_duplicate",
                    "exclusion_or_review_reason": "Deterministic representative retained for byte-identical group, subject to any separate perceptual review." if is_representative else "Byte-identical copy; retain source file, omit duplicate copy from eventual training inventory.",
                }
            )
    return output


def expand_hash_pairs(
    records: Iterable[dict[str, Any]], hash_pairs: Iterable[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Expand perceptual-hash bucket pairs into deterministic unique image pairs."""
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        value = str(row.get("phash_64") or "").lower()
        if value:
            buckets[value].append(row)
    for members in buckets.values():
        members.sort(key=_sort_path)

    sorted_hash_pairs = sorted(
        hash_pairs,
        key=lambda row: (
            int(row["hamming_distance"]),
            str(row["left_phash"]),
            str(row["right_phash"]),
        ),
    )
    output: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    image_pair_index = 0
    for hash_pair_index, pair in enumerate(sorted_hash_pairs, start=1):
        left_hash, right_hash = str(pair["left_phash"]).lower(), str(pair["right_phash"]).lower()
        left_members, right_members = buckets[left_hash], buckets[right_hash]
        hash_pair_id = f"PHASH-{hash_pair_index:04d}"
        for left in left_members:
            for right in right_members:
                left_path, right_path = str(left["relative_image_path"]), str(right["relative_image_path"])
                key = tuple(sorted((left_path, right_path), key=str.casefold))
                if key in seen:
                    continue
                seen.add(key)
                image_pair_index += 1
                left_label = str(left["original_class_label"])
                right_label = str(right["original_class_label"])
                left_crop = left.get("crop_name")
                right_crop = right.get("crop_name")
                output.append(
                    {
                        "candidate_id": f"PHC-{image_pair_index:05d}",
                        "hash_pair_id": hash_pair_id,
                        "candidate_unit": "unique image pair across two distinct pHash buckets",
                        "left_phash": left_hash,
                        "right_phash": right_hash,
                        "hamming_distance": int(pair["hamming_distance"]),
                        "left_relative_path": left_path,
                        "right_relative_path": right_path,
                        "left_class_label": left_label,
                        "right_class_label": right_label,
                        "left_crop": left_crop,
                        "right_crop": right_crop,
                        "left_disease_label": left.get("disease_name"),
                        "right_disease_label": right.get("disease_name"),
                        "same_crop_species": bool(left_crop == right_crop),
                        "pair_class_relation": "within_class" if left_label == right_label else "cross_class",
                        "automated_finding_status": "automated_candidate",
                        "human_review_status": "not_reviewed",
                    }
                )
    return output


def same_hash_groups(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """List same-pHash multi-image groups; these are similarity candidates, not IDs."""
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        value = str(row.get("phash_64") or "").lower()
        if value:
            buckets[value].append(row)
    groups = []
    for value, members in buckets.items():
        if len(members) < 2:
            continue
        members.sort(key=_sort_path)
        classes = sorted({str(row["original_class_label"]) for row in members})
        groups.append(
            {
                "candidate_related_group_id": f"PHASH-EQ-{value}",
                "phash_64": value,
                "member_count": len(members),
                "distinct_sha256_count": len({str(row.get("sha256")) for row in members}),
                "class_labels": ";".join(classes),
                "cross_class_candidate": len(classes) > 1,
                "relative_paths": ";".join(str(row["relative_image_path"]) for row in members),
                "finding_status": "automated_candidate",
                "human_review_status": "not_reviewed",
            }
        )
    groups.sort(key=lambda row: row["candidate_related_group_id"])
    return groups


def eligibility_manifest(
    records: Iterable[dict[str, Any]],
    exact_rows: Iterable[dict[str, Any]],
    candidates: Iterable[dict[str, Any]],
    identical_hash_groups: Iterable[dict[str, Any]],
    filename_leaf_groups: Iterable[dict[str, Any]] = (),
) -> list[dict[str, Any]]:
    """Assign conservative audit eligibility while preserving original labels."""
    exact_by_path: dict[str, dict[str, Any]] = {}
    for row in exact_rows:
        exact_by_path[str(row["relative_image_path"])] = row
    related: dict[str, set[str]] = defaultdict(set)
    for row in candidates:
        related[str(row["left_relative_path"])].add(str(row["candidate_id"]))
        related[str(row["right_relative_path"])].add(str(row["candidate_id"]))
    for group in identical_hash_groups:
        for path in str(group["relative_paths"]).split(";"):
            related[path].add(str(group["candidate_related_group_id"]))
    for group in filename_leaf_groups:
        related[str(group["relative_image_path"])].add(str(group["filename_leaf_group_id"]))

    output = []
    for row in sorted(records, key=_sort_path):
        path = str(row["relative_image_path"])
        exact = exact_by_path.get(path)
        candidate_ids = sorted(related.get(path, set()))
        if exact and not bool(exact["is_representative"]):
            status = "redundant_exact_duplicate"
            reason = "Byte-identical duplicate copy; preserve raw image, omit only from proposed training inventory."
        elif candidate_ids:
            status = "unresolved_review"
            reason_parts = []
            if any(value.startswith("PHC-") or value.startswith("PHASH-EQ-") for value in candidate_ids):
                reason_parts.append("Participates in an automated perceptual-similarity candidate; adjudicate possible duplicate/leakage before splitting.")
            if any(value.startswith("LEAF-TOKEN-") for value in candidate_ids):
                reason_parts.append("Filename repeats an explicit series/Leaf token, with Day values suggesting related captures; confirm source identity and keep together if confirmed.")
            reason = " ".join(reason_parts)
        else:
            status = "eligible"
            reason = "No exact duplicate exclusion or recorded pHash review candidate; eligibility remains conditional on owner approval."

        crop, disease = row.get("crop_name"), row.get("disease_name")
        if row.get("image_mode") == "RGBA":
            action = "Convert alpha-bearing image to RGB in a derived loader/dataset after approval; preserve raw file."
        else:
            action = "No audit preprocessing applied; future model input scaling/normalization must be explicit and derived."
        output.append(
            {
                "relative_image_path": path,
                "original_class_label": row["original_class_label"],
                "crop_label": crop,
                "disease_label": disease,
                "exact_duplicate_group_id": exact["exact_duplicate_group_id"] if exact else "",
                "exact_duplicate_representative_path": exact["representative_path"] if exact else "",
                "candidate_related_group_id": ";".join(candidate_ids),
                "training_eligibility_status": status,
                "exclusion_or_review_reason": reason,
                "image_mode": row.get("image_mode"),
                "required_preprocessing_action": action,
            }
        )
    return output


def filename_identifier_summary(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Describe filename tokens without treating UUIDs or suffixes as specimen IDs."""
    from collections import Counter
    import re

    uuids: list[str] = []
    suffixes: list[str] = []
    suffix_classes: dict[str, set[str]] = defaultdict(set)
    no_uuid_names: list[tuple[str, str]] = []
    leaf_tokens: list[tuple[str, str, str, str | None]] = []
    leaf_pattern = re.compile(r"^(?P<series>.+?)\s+Leaf\s+(?P<leaf>[0-9]+(?:\.[0-9]+)?)(?:\s+Day\s+(?P<day>[0-9]+))?$", re.IGNORECASE)
    for row in records:
        name = PurePosixPath(str(row["relative_image_path"])).name
        stem = name.rsplit(".", 1)[0]
        prefix, separator, suffix = stem.partition("___")
        if separator:
            uuids.append(prefix.lower())
            suffixes.append(suffix)
            suffix_classes[suffix].add(str(row["original_class_label"]))
            match = leaf_pattern.fullmatch(suffix)
            if match:
                leaf_tokens.append((str(row["original_class_label"]), match.group("series"), match.group("leaf"), match.group("day")))
        else:
            no_uuid_names.append((str(row["original_class_label"]), stem))
    uuid_counts, suffix_counts = Counter(uuids), Counter(suffixes)
    uuid_pattern_count = sum(bool(re.fullmatch(r"[0-9a-fA-F-]{36}", value)) for value in uuids)
    leaf_group_members: dict[tuple[str, str, str], list[str | None]] = defaultdict(list)
    for label, series, leaf, day in leaf_tokens:
        leaf_group_members[(label, series.casefold(), leaf)].append(day)
    repeated_leaf_groups = [days for days in leaf_group_members.values() if len(days) > 1]
    leaf_groups_with_multiple_days = [days for days in repeated_leaf_groups if len({day for day in days if day is not None}) > 1]
    no_uuid_classes = Counter(label for label, _ in no_uuid_names)
    return {
        "images_with_double_underscore_filename_separator": len(uuids),
        "uuid_shaped_filename_prefixes": uuid_pattern_count,
        "unique_filename_prefixes": len(uuid_counts),
        "repeated_filename_prefix_values": sum(count > 1 for count in uuid_counts.values()),
        "filenames_without_uuid_separator": len(no_uuid_names),
        "filenames_without_uuid_separator_by_class": dict(no_uuid_classes),
        "leaf_token_filename_count": len(leaf_tokens),
        "unique_class_series_leaf_keys": len(leaf_group_members),
        "repeated_class_series_leaf_groups": len(repeated_leaf_groups),
        "images_in_repeated_class_series_leaf_groups": sum(len(days) for days in repeated_leaf_groups),
        "repeated_leaf_groups_with_multiple_day_values": len(leaf_groups_with_multiple_days),
        "images_in_multi_day_leaf_groups": sum(len(days) for days in leaf_groups_with_multiple_days),
        "unique_filename_suffixes": len(suffix_counts),
        "repeated_filename_suffix_values": sum(count > 1 for count in suffix_counts.values()),
        "repeated_suffix_values_crossing_classes": sum(1 for suffix, count in suffix_counts.items() if count > 1 and len(suffix_classes[suffix]) > 1),
        "limitation": "UUID-shaped prefixes identify files. A subset of suffixes explicitly includes series, Leaf number, and Day tokens and yields provisional same-leaf groups; raw filenames lack an authoritative specimen manifest, so these groups require source confirmation. Other repeated suffixes are reused across classes and are not safe identity keys.",
    }


def filename_leaf_group_manifest(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Find repeated, same-class source filename tokens with explicit Leaf IDs."""
    import re

    pattern = re.compile(r"^(?P<series>.+?)\s+Leaf\s+(?P<leaf>[0-9]+(?:\.[0-9]+)?)(?:\s+Day\s+(?P<day>[0-9]+))?$", re.IGNORECASE)
    grouped: dict[tuple[str, str, str], list[tuple[dict[str, Any], str, str, str | None]]] = defaultdict(list)
    for row in records:
        name = PurePosixPath(str(row["relative_image_path"])).name
        stem = name.rsplit(".", 1)[0]
        suffix = stem.partition("___")[2]
        match = pattern.fullmatch(suffix)
        if not match:
            continue
        label = str(row["original_class_label"])
        series, leaf, day = match.group("series"), match.group("leaf"), match.group("day")
        grouped[(label, series.casefold(), leaf)].append((row, series, leaf, day))

    repeated = [(key, members) for key, members in grouped.items() if len(members) > 1]
    repeated.sort(key=lambda item: (item[0][0].casefold(), item[0][1], item[0][2]))
    output = []
    for index, ((label, _, leaf), members) in enumerate(repeated, start=1):
        members.sort(key=lambda item: _sort_path(item[0]))
        days = sorted({day for _, _, _, day in members if day is not None}, key=lambda value: int(value))
        group_id = f"LEAF-TOKEN-{index:04d}"
        series = members[0][1]
        for row, _, _, day in members:
            output.append(
                {
                    "filename_leaf_group_id": group_id,
                    "source_series_token": series,
                    "leaf_token": leaf,
                    "day_token": day or "",
                    "original_class_label": label,
                    "relative_image_path": row["relative_image_path"],
                    "sha256": row.get("sha256"),
                    "group_member_count": len(members),
                    "distinct_day_tokens": ";".join(days),
                    "group_has_multiple_days": len(days) > 1,
                    "evidence_status": "filename_indicated_related_candidate",
                    "human_review_status": "source_confirmation_and_visual_review_pending",
                    "grouping_note": "Files share the class, series token, and explicit Leaf number; day suffixes suggest longitudinal captures. This filename evidence is provisional, not an authenticated specimen manifest.",
                }
            )
    return output
