# M04 source qualification: India Geodata DES APY

Status: **verified bytes and qualified restricted cohort for private offline notebook preparation.** No training, final test inference, model export, deployment or platform integration completed. Original archive preserved. This is an isolated staging workspace, not a Git worktree or committed branch; a Git worktree is not required for Colab execution; no files are being copied into the repository.

## Source and license evidence (27 Dec 2026 IST)

- Release: [India Geodata District Crop Area, Production and Yield](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-district-crops/), edition india-district-crops-1997-2023, updated 13 December 2026. [Source metadata](https://raw.githubusercontent.com/yashveeeeeeer/india-geodata/main/data/economy/district-crops/metadata.json) identifies this archive as non-derived original India Data Portal CSV and publishes its exact digest/size.
- Origin attributed to Ministry of Agriculture & Farmers Welfare, Directorate of Economics and Statistics, via India Data Portal, Indian School of Business: [APY collection](https://indiadataportal.com/p/area-production-yield-apy), [IDP CKAN catalog](https://ckan.indiadataportal.com/dataset/area-production-yield-apy), [DES report](https://data.desagri.gov.in/website/crops-apy-report-web). Original government endpoint unavailable; no independent upstream byte comparison or historical boundary validation.
- [IDP catalog mirror](https://ckandev.indiadataportal.com/dataset/area-production-yield-apy) and India Geodata list Open Data Commons Attribution License ([ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/)); India Geodata explicitly also reports upstream API isopen=false. Attribution and notices must be preserved. This is sufficient to prepare a private offline research notebook using supplied bytes; it is not unconditional clearance to redistribute database/derived artifacts, advertise commercially or release publicly. Owner must review the metadata discrepancy and applicable content rights before training/public distribution. The notebook has an explicit source-review gate.
- Attribution: Ministry of Agriculture & Farmers Welfare, Directorate of Economics and Statistics; Crop Wise Area Production Yield, via India Data Portal, Indian School of Business, redistributed as des-source.zip by India Geodata, 1997–98 to 2022–23, release india-district-crops-1997-2023, accessed 27 Dec 2026. Database license reported ODC-By 1.0. No zone geometries used.
- [DES Agricultural Statistics at a Glance 2021, table 2.1](https://desagri.gov.in/wp-content/uploads/2022/07/Agricultural-Statistics-at-a-Glance-2021.pdf#page=67): area in ha, ordinary crop production in tonnes; cotton and jute/mesta reported in bales. The CSV blanket labels all crops tonnes, including coconut yields in the thousands (unit-risk evidence); no conversion guessed.

## Integrity checks

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| des-source.zip | 7,555,441 | 33995c5f77bb756d07f704a979b849953baaf4afcc21653431c644a510a13166 |
| crop-wise-area-production-yield.csv | 56,222,102 | b2cc1ed1830fa88a4473ed48177732dd61dbe7a1b41c906a16fc6a44e12f9a60 |

ZIP matched published SHA exactly; one CSV member, CRC 0x1d677719 and archive CRC test clean. No path traversal or unexpected entries. Source ZIP and extracted CSV copied into data/raw/ with identical hashes; original Downloads archive unchanged.

## Actual source data

- 455,359 rows x 16 fields: id, year, state_name/state_code, district_name/district_code, crop_name/crop_code/crop_type, season, area/area_unit, production/production_unit, yield/yield_unit.
- 26 agricultural years 1997–98 through 2022–23; 34 state/UT codes; 740 state/district code pairs, 737 distinct district names, 115 crop names, 10 crop types; 7 season labels. State+district name maps to one code and district code maps to one state across source; this does not prove historical boundaries are consistent.
- Season counts: Kharif 161,402; Rabi 120,049; Whole Year 81,403; Total 48,044; Summer 26,811; Winter 9,616; Autumn 8,034.
- 5,009 missing production rows all report yield zero (do not treat as observed zero); 21 missing crop codes. No nonpositive areas, negative production or negative yield. 3,997 source production zeros. Zero duplicate district-code/crop-name/season/year keys and zero exact duplicate observations excluding id.
- All 450,350 rows with production reconcile with production/area, rounding error <=0.000501 t/ha under stated units. Arithmetic consistency does NOT prove unit correctness. No authenticated direct gov file comparison.
- Candidate dataset comparison: official OGD district-season dataset is primary but government endpoint timed out; DES query is authoritative but asks for individual state/district/crop/year selections; ICRISAT/TCI DLD (World Bank [package](https://reproducibility.worldbank.org/catalog/409), CC BY 4.0 listed) is plausible but not downloaded and annual scope/units must be reconciled. The supplied hash-verifiable IDP snapshot is the strongest acquired candidate, with explicit labels and agronomic-year coverage. Do not claim uninspected competitors' dimensions.

## Restricted cohort and frozen chronological split

Whitelist: Rice, Wheat, Maize, Jowar, Bajra, Groundnut, Gram, Arhar/Tur, Soyabean, Sunflower, Rapeseed &Mustard, Sugarcane. Only exact source names. Exclude all other crops as unqualified for the first release; exclude both Total and Whole Year to avoid aggregate overlap (limits sugarcane coverage). Retain five observed seasonal labels. Target production/area t/ha. Exclude gross anomalies using broad predefined caution limits (20 t/ha cereals, 10 pulses/oilseeds, 200 sugarcane) as quality screens, not physical maxima or tuned performance thresholds; preserve excluded rows in audit.json. This may exclude some exceptional true records; no replacements or clipping. 17 rows quarantined. All retained targets nonnegative, explicit mass/area units, consistent reported ratio. 312 genuine reported zero-production rows retained. No weather/soil measurements in source.

| Sequential exclusion | Count |
|---|---:|
| Missing production | 5,009 |
| Outside qualified crop whitelist | 266,906 |
| Aggregate/unsupported season | 35,436 |
| Gross yield anomaly | 17 |
| Other checks | 0 |
| Eligible | 147,991 |

| Cohort | Years (starting agricultural year) | Clean rows | Supported modeling rows | Unsupported/insufficient history |
|---|---|---:|---:|---:|
| Train | 1997–2016 | 107,192 | 82,589 | 24,603 |
| Validation | 2017–2019 | 19,946 | 17,277 | 2,669 |
| Test | 2020–2022 | 20,853 | 16,762 | 4,091 |
| Total | 1997–2022 | 147,991 | 116,628 | 31,363 |

7,500 series qualify with >=3 historical observations by training cutoff. Both holdouts use one frozen training-only history snapshot; train rows use only strictly earlier years. Reported dates are crop-year starts. District/season crop estimate only, not farm-level or current-season forecast; data ends 2022–23 and prediction-time availability/publication lag not verified. Future 2026 request rejected by proposed contract. No weather or realized current-year statistics in features. This is historical feasibility, not a deployment-ready model.

Actual output: data/prepared/cleaned.csv, split_manifest.csv, feature_manifest.csv, audit.json (including anomaly rows), split_summary.json, manifest.json, train_eda.png. Notebook preflight all code cells executed on Windows with training/final flags false; no full training, no held-out performance metric, no model selection or model artifact. 5 synthetic helper tests passed (leakage invariance, strict input horizon, small Ridge fit, verified model serialization, immutable run/selection); test fixtures are not source labels. CatBoost/GPU and clean Colab dependency installation not verified. One earlier Windows fsync and dictionary feature bug found and fixed before final helper tests. Local Agg plot warning nonblocking.

## Upload-package follow-up (27 December 2026)

See ATTRIBUTION_AND_LICENSE.md for publisher license corroboration, unresolved live API flag and newer dataset lead. Original source and prepared files preserved; no newer records merged. Cloud processing/training remains gated. The packaged notebook verifies the pinned prepared manifest and reconstructed membership without overwriting it; candidate training rejects test rows. Historical publication vintages remain unverified.

Packaged Windows verification: 6 helper tests passed in 19.68 seconds; all six notebook code cells ran successfully with SOURCE_REVIEW_ACCEPTED, RUN_TRAINING and RUN_FINAL_TEST false. Exact ZIP and CSV hashes, prepared manifest digest, regenerated clean values, row/split membership, supported-feature membership and split summary matched. The Agg backend emitted a non-interactive plot display warning only. No runs directory, candidate fit, model selection, held-out inference or export. Actual Colab dependencies and GPU training remain unverified.

## Owner-reviewed source decision (27 December 2026 IST)

Owner requested private, non-commercial portfolio research only, with ODC-By attribution and unresolved isopen=false metadata caveat. IDP published reuse language and exact CKAN license support research; complete IDP copyright terms unavailable and DES general website policies require permission for reproduction. Scope of that permission requirement for the IDP CSV/private cloud copying remains unconfirmed. Record owner intent separately from source authorization; private cloud/training gate remains pending clarification, and public redistribution/commercial deployment remain unapproved. See ATTRIBUTION_AND_LICENSE.md for primary source URLs and exact closure evidence. No raw data, prepared data, frozen split manifests, notebook, or model code modified; no training or cloud processing.
