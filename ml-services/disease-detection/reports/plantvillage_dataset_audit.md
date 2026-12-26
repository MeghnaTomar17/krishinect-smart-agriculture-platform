# PlantVillage Dataset Audit — Stage 3C

**Audit date:** 2026-12-15\
**Commit:** 7f7ecc7e1eaca78107e3affe7cb5abd9427e139a\
**raw/color tree object:** 6985a76f66926faf50eeae1299ccc50bc01a0a4a\
**License:** CC BY-SA 3.0; see data/metadata/plantvillage_attribution.md.\
**Training approval:** not granted; evidence is presented for owner review.

## Acquisition and integrity
- Source: https://github.com/spMohanty/PlantVillage-Dataset at raw/color; local path data/raw/plantvillage/raw/color.
- Pinned Git snapshot; no archive. Git pack objects stored during acquisition: 854,385,950 bytes. Local image bytes: 850,785,369 (0.792 GiB).
- Image SHA-256 hashes are in the Git-ignored per-image inventory.

## Published and local counts
Author-linked card: 54,306; original paper snapshot (2016): 54,309; TensorFlow Datasets republished variant: 54,303. Local pinned tree: **54,305** images in **38** class directories; local minus author card: -1. These are distinct snapshots/variants, not interchangeable counts.

## Class and crop distribution
Observed crops: 14; healthy/diseased classes: 12/26. Healthy/diseased image counts: 15,084/39,221. Class size min/mean/median/max: 152/1429.1/1092.5/5,507; majority/minority ratio: 36.23:1. Underrepresented means less than 25% of median (273.1) for descriptive review only.

| Class | Crop | Disease | Status | Images | Share % | Underrepresented |
|---|---|---|---|---:|---:|---|
| Apple___Apple_scab | Apple | Apple_scab | diseased | 630 | 1.16 | False |
| Apple___Black_rot | Apple | Black_rot | diseased | 621 | 1.14 | False |
| Apple___Cedar_apple_rust | Apple | Cedar_apple_rust | diseased | 275 | 0.51 | False |
| Apple___healthy | Apple | healthy | healthy | 1645 | 3.03 | False |
| Blueberry___healthy | Blueberry | healthy | healthy | 1502 | 2.77 | False |
| Cherry_(including_sour)___Powdery_mildew | Cherry_(including_sour) | Powdery_mildew | diseased | 1052 | 1.94 | False |
| Cherry_(including_sour)___healthy | Cherry_(including_sour) | healthy | healthy | 854 | 1.57 | False |
| Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot | Corn_(maize) | Cercospora_leaf_spot Gray_leaf_spot | diseased | 513 | 0.94 | False |
| Corn_(maize)___Common_rust_ | Corn_(maize) | Common_rust_ | diseased | 1192 | 2.20 | False |
| Corn_(maize)___Northern_Leaf_Blight | Corn_(maize) | Northern_Leaf_Blight | diseased | 985 | 1.81 | False |
| Corn_(maize)___healthy | Corn_(maize) | healthy | healthy | 1162 | 2.14 | False |
| Grape___Black_rot | Grape | Black_rot | diseased | 1180 | 2.17 | False |
| Grape___Esca_(Black_Measles) | Grape | Esca_(Black_Measles) | diseased | 1383 | 2.55 | False |
| Grape___Leaf_blight_(Isariopsis_Leaf_Spot) | Grape | Leaf_blight_(Isariopsis_Leaf_Spot) | diseased | 1076 | 1.98 | False |
| Grape___healthy | Grape | healthy | healthy | 423 | 0.78 | False |
| Orange___Haunglongbing_(Citrus_greening) | Orange | Haunglongbing_(Citrus_greening) | diseased | 5507 | 10.14 | False |
| Peach___Bacterial_spot | Peach | Bacterial_spot | diseased | 2297 | 4.23 | False |
| Peach___healthy | Peach | healthy | healthy | 360 | 0.66 | False |
| Pepper,_bell___Bacterial_spot | Pepper,_bell | Bacterial_spot | diseased | 997 | 1.84 | False |
| Pepper,_bell___healthy | Pepper,_bell | healthy | healthy | 1478 | 2.72 | False |
| Potato___Early_blight | Potato | Early_blight | diseased | 1000 | 1.84 | False |
| Potato___Late_blight | Potato | Late_blight | diseased | 1000 | 1.84 | False |
| Potato___healthy | Potato | healthy | healthy | 152 | 0.28 | True |
| Raspberry___healthy | Raspberry | healthy | healthy | 371 | 0.68 | False |
| Soybean___healthy | Soybean | healthy | healthy | 5090 | 9.37 | False |
| Squash___Powdery_mildew | Squash | Powdery_mildew | diseased | 1835 | 3.38 | False |
| Strawberry___Leaf_scorch | Strawberry | Leaf_scorch | diseased | 1109 | 2.04 | False |
| Strawberry___healthy | Strawberry | healthy | healthy | 456 | 0.84 | False |
| Tomato___Bacterial_spot | Tomato | Bacterial_spot | diseased | 2127 | 3.92 | False |
| Tomato___Early_blight | Tomato | Early_blight | diseased | 1000 | 1.84 | False |
| Tomato___Late_blight | Tomato | Late_blight | diseased | 1909 | 3.52 | False |
| Tomato___Leaf_Mold | Tomato | Leaf_Mold | diseased | 952 | 1.75 | False |
| Tomato___Septoria_leaf_spot | Tomato | Septoria_leaf_spot | diseased | 1771 | 3.26 | False |
| Tomato___Spider_mites Two-spotted_spider_mite | Tomato | Spider_mites Two-spotted_spider_mite | diseased | 1676 | 3.09 | False |
| Tomato___Target_Spot | Tomato | Target_Spot | diseased | 1404 | 2.59 | False |
| Tomato___Tomato_Yellow_Leaf_Curl_Virus | Tomato | Tomato_Yellow_Leaf_Curl_Virus | diseased | 5357 | 9.86 | False |
| Tomato___Tomato_mosaic_virus | Tomato | Tomato_mosaic_virus | diseased | 373 | 0.69 | False |
| Tomato___healthy | Tomato | healthy | healthy | 1591 | 2.93 | False |

See plantvillage_class_distribution.csv, plantvillage_crop_distribution.csv, and figures class_counts.png, crop_counts.png, healthy_diseased_by_crop.png, disease_distribution_by_crop.png. Imbalance can make accuracy favor majority labels and suppress minority recall or macro-F1. No balancing was performed.

## Image properties and quality
Readable/unreadable: 54,305/0. Extensions: {".jpeg": {"images": 1, "bytes": 12412}, ".jpg": {"images": 54303, "bytes": 850651305}, ".png": {"images": 1, "bytes": 121652}}. Modes/channels: [{"image_mode": "RGB", "channel_count": 3, "images": 54304}, {"image_mode": "RGBA", "channel_count": 4, "images": 1}]. Width range 256–256px (median 256); height 256–256px (median 256); aspect ratio 1.000–1.000; file bytes 3440–121652. Review flags: 1, heuristics only. Unexpected entries: none.

Unreadable files:
None found.

See plantvillage_image_quality.csv, plantvillage_extensions.csv, plantvillage_image_modes.csv and the dimension, aspect, file-size, and native intensity figures.

## Visual exploration, duplicates, and limitations
Seed 31415 drives the per-class gallery and crop comparisons. Visual inspection does not confirm disease labels. Exact/pHash results (radius 4): {"exact_duplicate_groups": 21, "exact_duplicate_images_in_groups": 42, "exact_cross_class_conflict_groups": 0, "identical_phash_groups": 22, "identical_phash_cross_class_candidate_groups": 0, "perceptual_candidate_hash_pairs": 1454, "perceptual_cross_class_candidate_hash_pairs": 310}. Detailed groups and candidate pairs remain in ignored CSVs. Cross-class pHash bucket pairs need manual review; the 310 count is a bucket-pair count, not an image-pair count. This audit implements no raw-image write or delete operation; it did not perform an independent before/after integrity check. See plantvillage_training_readiness.md for the subsequent comparison with the saved Stage 3C SHA-256 inventory and its historical limits. Source images include controlled research-station captures and repeated views/sections of a leaf, so field generalization and image-level split leakage are concerns. Hashes cannot establish physical-leaf identity.

Before preprocessing, review count discrepancies, inspect cross-class matches, investigate leaf-level grouping, and keep all transformations in a separately versioned processed-data area. This report does not approve training.
