# M06 dataset audit — 28 December 2026

Fresh read-only streaming audit: `src/reverify_source.py` matched all five publisher-pinned byte sizes, SHA-256 values, Parquet schemas, annual row counts, dates, missing-value counts and invalid-price counts in the existing audit. See `reports/source_reverification.json` for actual per-column statistics and source metadata hashes.

| Year | Rows | Invalid/missing price bounds | Maharashtra wheat rows |
|---|---:|---:|---:|
| 2022 | 4,476,887 | 8,765 | 22,238 |
| 2023 | 4,415,064 | 7,709 | 22,581 |
| 2024 | 5,527,169 | 9,080 | 18,935 |
| 2025 | 5,827,604 | 5,315 | 18,773 |
| 2026 | 582,310 | 7 | 1,784 |
| Total | 20,829,034 | 30,876 | 84,311 |

Full corpus is verified through 2026-04-21, not the end of 2026. The bounded Maharashtra wheat cohort has 702 full composite series; zero excess exact duplicates and zero conflicting series/date groups. Duplicate/conflict profiling was restricted to the bounded cohort, NOT the entire national corpus. The empty LICENSE is still empty; it is not independent authorization. No source bytes changed. The 2025/26 audit only inspected source quality and chronology, not forecast metrics or selection.

Actual frozen 2022-24 reconstruction passed: 50 eligible series, train/validation counts 1,233/850 (7 d), 1,192/823 (14 d), 1,164/762 (28 d). The 2025 counts 788/740/693 remain provisional; no prediction or evaluation. Weekly target is median of daily modal values for distinct state/district/market/commodity/code/variety/grade, at least three valid daily reports, exact weekly calendar and no filling of targets.

## Two different 2025 files

- Mirror verified: `data/raw/hf-62ad5b4/mandi_daily_2025.parquet`, 71,858,358 bytes (68.53 MiB), SHA-256 `65a848dfc4be3f84a911e5375abfa5d67481cf547c6a9ae382932d9166bb5e93`.
- Original compiler: Kaggle dataset ID 8543411, slug `khandelwalmanas/daily-commodity-prices-india`, version 134 (2026-04-23), publisher file `parquet/2025.parquet`, 65,758,648 bytes (62.71 MiB); local expected path `data/raw/source-review-20261227/kaggle_v134_2025.download`. Missing, not a naming discrepancy. Expected SHA-256 not published in preserved publisher file inventory; calculate it on acquisition. Do not use the mirror hash as the original's checksum. Originals for 2022–24 separately present and verified in prior source review.

Source chain and rights: `ATTRIBUTION_AND_LICENSE.md`; 2022–24 original compiler to mirror comparison supports INR/quintal for approved private historical research series only. Fresh review of official DMI SOP https://www.agmarknet.gov.in/DailyDataEntry/Docs/SOP_DEO.pdf and manual https://agmarknet.gov.in/DailyDataEntry/UserManual.pdf confirms standard price units and variety conversion rules; GODL https://data.gov.in/Godl requires source/provider/license attribution for covered government data. Mirror documentation identifies compilation and yearly processing; no direct DMI dated row verification or independent public/commercial rights clearance. Never claim national or live price coverage.

## Latest 2025 source acquisition and incomplete reconciliation

See reports/2025_SOURCE_RECONCILIATION_CHECKPOINT.md. Original 65,758,648 bytes and SHA-256 6a5f576d9ffad08bfee6f541bcde6c8d6f7f0df366b124a223bcf49abed37374 independently verified, 5,819,482 rows. Mirror contains 5,827,604, delta 8,122. National Jan–Feb comparison yielded 1,158,403 exact and 1,060 directional normalization pairs, zero residual; complete audit blocked by telemetry denial. December 31 exists in mirror only by metadata; unverified whether it explains all 8,122. No forecasting metrics or cohort changes. No need to acquire original again.

## Full national reconciliation supersedes prior partial status

National owner report complete and bounded independent December reproduction/accounting verified. See 2025_SOURCE_RECONCILIATION_CHECKPOINT.md latest section plus source_reconciliation_2025_details.json. 5,811,080 exact and 5,315 permitted directional normalized; 3,087 original residual, 11,209 mirror residual. 8,122 net fully classified, not national equivalence. Two differing same-key/day groups exactly match arithmetic averages of competing original rows; do not qualify their synthetic values as original reports. Approved 50 Maharashtra wheat series match all 8,177 original/mirror records without normalization or duplicates. V2 expanded source review and selection remains 2022–24 only, actual selected 2025 parity/freeze after selection mandatory, not altered by this audit. Source differences and public/commercial caveats persist.
