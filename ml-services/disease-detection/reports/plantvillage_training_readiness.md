# PlantVillage Training Readiness — Stage 3D

**Audit date:** 2026-12-16\
**Source:** pinned original color tree at commit `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a`; tree `6985a76f66926faf50eeae1299ccc50bc01a0a4a`.\
**Decision:** readiness manifest prepared; training approval remains pending owner approval and manual candidate review.

## Integrity verification

- Compared all **54,305** current files against per-file SHA-256 and byte-size values in the existing Stage 3C image inventory.
- Missing: 0; added: 0; size mismatches: 0; SHA-256 mismatches: 0.
- Current tree matches recorded baseline: **True**.
- The audit code has no raw image modification or deletion operation. The SHA-256 baseline is a local Stage 3C inventory, not a signed attestation; this verifies current bytes against that local record. It cannot prove historical immutability or rule out an intervening change followed by restoration.
- Raw files changed by Stage 3D operations: 0; all Stage 3D outputs are in reports/ or data/metadata/.

## Exact duplicates

The Stage 3D SHA-256 grouping reproduced all **21 groups / 42 members** from the Stage 3C exact-duplicate CSV. Each group contains two byte-identical images. There are **0 cross-class conflicts**. A deterministic representative is the case-folded lexical first relative path; the other 21 images are marked `redundant_exact_duplicate`. No source files were removed. See `plantvillage_duplicate_group_manifest.csv`.

## Perceptual similarity candidates

The Stage 3C “310 cross-class candidates” counted **hash-bucket pairs**, not unique image pairs. Expanding each bucket membership yields **311 unique cross-class image pairs**, from 310 cross-class hash-bucket pairs. Across all classes there are 1454 hash-bucket pairs, expanding to 1455 unique image pairs (1144 within-class pairs). Each review-manifest row is one pair of relative image paths; pair IDs are deterministic.

The 64-bit pHash is computed from grayscale 32×32 Lanczos images using a 2D DCT; the top-left 8×8 coefficients are thresholded at their median. Candidates use Hamming distance ≤4. Cross-class distances by expanded image pair: `{"2": 7, "4": 304}`. By crop: `{"different_crop": 304, "same_crop": 7}`. The review manifest records both class labels, crop/disease labels, paths, pHash values, distance, and additional global grayscale SSIM/MAE scores. Those scores prioritize visual review only.

Affected class pairs (top 20 by candidate count):

| Class pair | Candidate image pairs |
|---|---:|
| Raspberry___healthy <> Soybean___healthy | 84 |
| Pepper,_bell___healthy <> Soybean___healthy | 47 |
| Orange___Haunglongbing_(Citrus_greening) <> Soybean___healthy | 23 |
| Cherry_(including_sour)___healthy <> Soybean___healthy | 22 |
| Apple___healthy <> Soybean___healthy | 18 |
| Soybean___healthy <> Tomato___Bacterial_spot | 18 |
| Pepper,_bell___Bacterial_spot <> Soybean___healthy | 11 |
| Blueberry___healthy <> Soybean___healthy | 8 |
| Soybean___healthy <> Tomato___Septoria_leaf_spot | 6 |
| Potato___Late_blight <> Soybean___healthy | 5 |
| Soybean___healthy <> Tomato___Leaf_Mold | 5 |
| Apple___healthy <> Cherry_(including_sour)___healthy | 3 |
| Orange___Haunglongbing_(Citrus_greening) <> Pepper,_bell___healthy | 3 |
| Pepper,_bell___healthy <> Tomato___Bacterial_spot | 3 |
| Potato___healthy <> Soybean___healthy | 3 |
| Soybean___healthy <> Tomato___Early_blight | 3 |
| Apple___healthy <> Raspberry___healthy | 2 |
| Blueberry___healthy <> Cherry_(including_sour)___healthy | 2 |
| Blueberry___healthy <> Tomato___Spider_mites Two-spotted_spider_mite | 2 |
| Grape___Black_rot <> Orange___Haunglongbing_(Citrus_greening) | 2 |

All 311 cross-class pairs remain **automated candidates, not confirmed duplicates, same-leaf matches, or label errors**. Human review is outstanding. Paginated contact sheets are under `plantvillage_candidate_contact_sheets/` (32 pages, ten pairs per page). Within-class pair candidates are listed separately in `plantvillage_within_class_similarity_manifest.csv`; no automatic same-leaf conclusion is made.

## Same-leaf grouping feasibility

Filename analysis: 53,113 UUID-shaped file prefixes are unique. Another 1,192 legacy names are in `{"Corn_(maize)___Common_rust_": 1192}` and use a different naming scheme. The file suffix tokens contain repeated values, but 2,171 repeated suffix values occur across multiple class labels, so they are not globally reliable specimen IDs.

There are 1,945 filenames with an explicit `Leaf` token, organized into 1,865 `(class, series, leaf)` keys. **52 repeated keys cover 132 images; 40 groups include multiple Day values.** These 52 groups are strong filename-based related-image candidates, especially across days, and remain pending source confirmation / human review. See `plantvillage_filename_leaf_group_manifest.csv`. Keep each confirmed group intact in any later split. Dataset documentation describes controlled detached-leaf images and multiple views/sections, so image-level random splitting may leak leaf identity. Similarity links alone are not confirmed same-leaf groups.

## Proposed training eligibility

The manifest status policy is conservative: non-representative byte-identical copies are `redundant_exact_duplicate`; all images in an identical-pHash group, a radius-4 pair, or a repeated explicit `(class, series, Leaf)` filename group are `unresolved_review` until candidate/source adjudication; other images are `eligible` conditional on approval. No label is rewritten. Original 38 classes are preserved.

| Status | Images |
|---|---:|
| eligible | 52,448 |
| redundant_exact_duplicate | 21 |
| unresolved_review | 1,836 |

Per-class counts after exact duplicate copies are excluded (review-pending images remain visible in their own column):

| Original class | Raw | Exact copies excluded | After exact exclusion | Unresolved review | Currently eligible |
|---|---:|---:|---:|---:|---:|
| Apple___Apple_scab | 630 | 0 | 630 | 1 | 629 |
| Apple___Black_rot | 621 | 0 | 621 | 7 | 614 |
| Apple___Cedar_apple_rust | 275 | 0 | 275 | 0 | 275 |
| Apple___healthy | 1645 | 7 | 1638 | 30 | 1608 |
| Blueberry___healthy | 1502 | 0 | 1502 | 25 | 1477 |
| Cherry_(including_sour)___healthy | 854 | 0 | 854 | 52 | 802 |
| Cherry_(including_sour)___Powdery_mildew | 1052 | 0 | 1052 | 26 | 1026 |
| Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot | 513 | 0 | 513 | 0 | 513 |
| Corn_(maize)___Common_rust_ | 1192 | 0 | 1192 | 0 | 1192 |
| Corn_(maize)___healthy | 1162 | 0 | 1162 | 6 | 1156 |
| Corn_(maize)___Northern_Leaf_Blight | 985 | 0 | 985 | 2 | 983 |
| Grape___Black_rot | 1180 | 0 | 1180 | 3 | 1177 |
| Grape___Esca_(Black_Measles) | 1383 | 0 | 1383 | 8 | 1375 |
| Grape___healthy | 423 | 0 | 423 | 2 | 421 |
| Grape___Leaf_blight_(Isariopsis_Leaf_Spot) | 1076 | 0 | 1076 | 0 | 1076 |
| Orange___Haunglongbing_(Citrus_greening) | 5507 | 0 | 5507 | 116 | 5391 |
| Peach___Bacterial_spot | 2297 | 0 | 2297 | 3 | 2294 |
| Peach___healthy | 360 | 0 | 360 | 1 | 359 |
| Pepper,_bell___Bacterial_spot | 997 | 0 | 997 | 16 | 981 |
| Pepper,_bell___healthy | 1478 | 0 | 1478 | 56 | 1422 |
| Potato___Early_blight | 1000 | 0 | 1000 | 5 | 995 |
| Potato___healthy | 152 | 0 | 152 | 3 | 149 |
| Potato___Late_blight | 1000 | 0 | 1000 | 10 | 990 |
| Raspberry___healthy | 371 | 0 | 371 | 79 | 292 |
| Soybean___healthy | 5090 | 0 | 5090 | 1106 | 3984 |
| Squash___Powdery_mildew | 1835 | 0 | 1835 | 2 | 1833 |
| Strawberry___healthy | 456 | 0 | 456 | 4 | 452 |
| Strawberry___Leaf_scorch | 1109 | 0 | 1109 | 4 | 1105 |
| Tomato___Bacterial_spot | 2127 | 0 | 2127 | 35 | 2092 |
| Tomato___Early_blight | 1000 | 0 | 1000 | 5 | 995 |
| Tomato___healthy | 1591 | 6 | 1585 | 18 | 1567 |
| Tomato___Late_blight | 1909 | 8 | 1901 | 118 | 1783 |
| Tomato___Leaf_Mold | 952 | 0 | 952 | 7 | 945 |
| Tomato___Septoria_leaf_spot | 1771 | 0 | 1771 | 8 | 1763 |
| Tomato___Spider_mites Two-spotted_spider_mite | 1676 | 0 | 1676 | 16 | 1660 |
| Tomato___Target_Spot | 1404 | 0 | 1404 | 3 | 1401 |
| Tomato___Tomato_mosaic_virus | 373 | 0 | 373 | 3 | 370 |
| Tomato___Tomato_Yellow_Leaf_Curl_Virus | 5357 | 0 | 5357 | 56 | 5301 |

The manifest is `data/metadata/plantvillage_training_eligibility.csv` (Git-ignored). It records original relative path and class, crop/disease text, exact group and representative, related candidate IDs, eligibility/reason, mode, and preprocessing action. No split is included.

## Class imbalance and baseline recommendation

Before exact-copy exclusions the majority/minority ratio is **36.23:1**; class counts range 152–5507. The 38 original classes remain represented after proposed exact duplicate exclusions. Small classes risk high-variance estimates and weak per-class recall; overall accuracy alone can conceal this.

Begin only after approval with an unweighted cross-entropy baseline and report macro-F1, balanced accuracy, per-class recall, and accuracy. Compare class-weighted cross-entropy and weighted sampling in separate controlled experiments. Consider targeted, label-preserving augmentation only after group-aware splits; inspect calibration and overfitting. No balancing or augmentation was applied.

## Leakage-aware split recommendation and boundaries

After manual adjudication and owner approval, use a stratified group-aware split so exact duplicate groups and confirmed specimen/leaf groups remain in one partition. Keep field-image evaluation data separate. Choose split ratios only after resolving groups and per-class support. **No train/validation/test split, preprocessing, training, relabeling, raw-file modification, or deletion was performed.** Public model use remains subject to the recorded CC BY-SA 3.0 condition.

## Reproduction

From this module with its `.venv` active: run `python scripts/build_plantvillage_training_readiness.py`. It checks current raw files against the Stage 3C local SHA-256 inventory and writes this report, JSON summary, review manifests, contact sheets, and eligibility CSV. The hash check streams one file at a time through worker threads; it does not load image bytes into memory as a dataset tensor.
