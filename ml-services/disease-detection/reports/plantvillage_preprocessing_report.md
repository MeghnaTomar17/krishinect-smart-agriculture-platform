# PlantVillage Stage 4 Preprocessing Report

Notebook execution: 2026-12-16T09:34:01.131864+00:00

PlantVillage source revision: `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a`. Eligibility: 52,448 images in 38 classes. The 1,836 unresolved review and 21 redundant exact-duplicate samples remain excluded as provisional safeguards, not as declarations of incorrect labels.

The source dataset is CC BY-SA 3.0. Preserve the PlantVillage authors’ attribution and applicable share-alike terms for adaptations and trained algorithms; see `data/metadata/plantvillage_attribution.md`.

## Split totals

| Split | Count | Share |
|---|---:|---:|
| train | 36,715 | 70.00% |
| validation | 7,873 | 15.01% |
| test | 7,860 | 14.99% |

Seed: 42; target ratio 70/15/15. Whole supported filename Leaf groups are kept together as provisional grouping constraints, not verified specimen identities. All classes occur in all splits. The builder checks unique paths, class representation, group isolation, SHA-256 duplicate isolation, and known Stage 3D pHash candidate exclusion. These checks cannot establish specimen-level isolation without specimen identifiers.

## Per-class availability and split counts

| Class | Raw | Eligible | Unresolved | Duplicate copies | Train | Validation | Test |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Apple___Apple_scab` | 630 | 629 | 1 | 0 | 440 | 95 | 94 |
| `Apple___Black_rot` | 621 | 614 | 7 | 0 | 430 | 92 | 92 |
| `Apple___Cedar_apple_rust` | 275 | 275 | 0 | 0 | 193 | 41 | 41 |
| `Apple___healthy` | 1645 | 1608 | 30 | 7 | 1126 | 241 | 241 |
| `Blueberry___healthy` | 1502 | 1477 | 25 | 0 | 1034 | 222 | 221 |
| `Cherry_(including_sour)___healthy` | 854 | 802 | 52 | 0 | 562 | 120 | 120 |
| `Cherry_(including_sour)___Powdery_mildew` | 1052 | 1026 | 26 | 0 | 718 | 154 | 154 |
| `Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot` | 513 | 513 | 0 | 0 | 359 | 77 | 77 |
| `Corn_(maize)___Common_rust_` | 1192 | 1192 | 0 | 0 | 834 | 179 | 179 |
| `Corn_(maize)___healthy` | 1162 | 1156 | 6 | 0 | 809 | 174 | 173 |
| `Corn_(maize)___Northern_Leaf_Blight` | 985 | 983 | 2 | 0 | 688 | 148 | 147 |
| `Grape___Black_rot` | 1180 | 1177 | 3 | 0 | 824 | 177 | 176 |
| `Grape___Esca_(Black_Measles)` | 1383 | 1375 | 8 | 0 | 963 | 206 | 206 |
| `Grape___healthy` | 423 | 421 | 2 | 0 | 295 | 63 | 63 |
| `Grape___Leaf_blight_(Isariopsis_Leaf_Spot)` | 1076 | 1076 | 0 | 0 | 753 | 162 | 161 |
| `Orange___Haunglongbing_(Citrus_greening)` | 5507 | 5391 | 116 | 0 | 3774 | 809 | 808 |
| `Peach___Bacterial_spot` | 2297 | 2294 | 3 | 0 | 1606 | 344 | 344 |
| `Peach___healthy` | 360 | 359 | 1 | 0 | 251 | 54 | 54 |
| `Pepper,_bell___Bacterial_spot` | 997 | 981 | 16 | 0 | 687 | 147 | 147 |
| `Pepper,_bell___healthy` | 1478 | 1422 | 56 | 0 | 996 | 213 | 213 |
| `Potato___Early_blight` | 1000 | 995 | 5 | 0 | 697 | 149 | 149 |
| `Potato___healthy` | 152 | 149 | 3 | 0 | 104 | 23 | 22 |
| `Potato___Late_blight` | 1000 | 990 | 10 | 0 | 693 | 149 | 148 |
| `Raspberry___healthy` | 371 | 292 | 79 | 0 | 204 | 44 | 44 |
| `Soybean___healthy` | 5090 | 3984 | 1106 | 0 | 2789 | 598 | 597 |
| `Squash___Powdery_mildew` | 1835 | 1833 | 2 | 0 | 1283 | 275 | 275 |
| `Strawberry___healthy` | 456 | 452 | 4 | 0 | 316 | 68 | 68 |
| `Strawberry___Leaf_scorch` | 1109 | 1105 | 4 | 0 | 773 | 166 | 166 |
| `Tomato___Bacterial_spot` | 2127 | 2092 | 35 | 0 | 1464 | 314 | 314 |
| `Tomato___Early_blight` | 1000 | 995 | 5 | 0 | 697 | 149 | 149 |
| `Tomato___healthy` | 1591 | 1567 | 18 | 6 | 1097 | 235 | 235 |
| `Tomato___Late_blight` | 1909 | 1783 | 118 | 8 | 1248 | 268 | 267 |
| `Tomato___Leaf_Mold` | 952 | 945 | 7 | 0 | 661 | 142 | 142 |
| `Tomato___Septoria_leaf_spot` | 1771 | 1763 | 8 | 0 | 1234 | 265 | 264 |
| `Tomato___Spider_mites Two-spotted_spider_mite` | 1676 | 1660 | 16 | 0 | 1162 | 249 | 249 |
| `Tomato___Target_Spot` | 1404 | 1401 | 3 | 0 | 981 | 210 | 210 |
| `Tomato___Tomato_mosaic_virus` | 373 | 370 | 3 | 0 | 259 | 56 | 55 |
| `Tomato___Tomato_Yellow_Leaf_Curl_Virus` | 5357 | 5301 | 56 | 0 | 3711 | 795 | 795 |

## Image pipeline and runtime validation

Images are converted to RGB (RGBA/transparency composited over white), resized directly to [128, 128] with Pillow bilinear interpolation (source images are square), tensorized as float32 CHW and scaled to [0,1], then normalized using training-only streaming population statistics. RGB mean: `[0.46602069168864746, 0.4883375652793082, 0.4088867287188162]`; std: `[0.18827396407828786, 0.16333760065290254, 0.20798678201891765]`. No random augmentation is used.

PyTorch 2.14.1+cpu; Torchvision 0.29.1+cpu; CUDA build None; CUDA available False. DataLoader batch size 32, workers 0, training shuffle on, evaluation shuffle off, no dropped batches.

Real DataLoader smoke batches:
- train: 36,715 samples; batch [32, 3, 128, 128]; image torch.float32; labels torch.int64.
- validation: 7,873 samples; batch [32, 3, 128, 128]; image torch.float32; labels torch.int64.
- test: 7,860 samples; batch [32, 3, 128, 128]; image torch.float32; labels torch.int64.

The notebook figures are saved under `reports/plantvillage_preprocessing_figures/`. This run prepared data only; no model was trained. PlantVillage controlled conditions do not represent field variability. The split CSV is local/ignored by Git; checksums and configuration are stored in reports and metadata.

Frozen test split SHA-256: `ad47b232bc74c0188510b936a61a8536ccb4fc3f1a05a1454887a9815843a2b3`. See `reports/plantvillage_split_manifest_checksums.json`.
