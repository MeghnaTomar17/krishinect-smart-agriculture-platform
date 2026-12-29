# 2025 source acquisition and reconciliation checkpoint — 28 December 2026 IST

## Actual artifact identity independently verified

| Attribute | Original Kaggle v134 | Pinned HF mirror |
|---|---|---|
| Path under data/raw | source-review-20261227/kaggle_v134_2025.download | hf-62ad5b4/mandi_daily_2025.parquet |
| Bytes | 65,758,648 | 71,858,358 |
| SHA-256 | 6a5f576d9ffad08bfee6f541bcde6c8d6f7f0df366b124a223bcf49abed37374 | 65a848dfc4be3f84a911e5375abfa5d67481cf547c6a9ae382932d9166bb5e93 |
| Parquet rows | 5,819,482 | 5,827,604 |
| Row groups | 6 | 47 |
| Arrival_Date schema | string | date32[day] |
| Price types | double | double |
| Other identities | State, District, Market, Commodity, Commodity_Code, Variety, Grade | same columns; string key fields non-null |

Original filename and exact bytes matched preserved Kaggle v134 inventory. Owner-reported local digest independently matched. Parquet metadata opened successfully; January/February actual rows read/compared. Original's row-group date bounds span 2025-01-01 to 2025-12-30; mirror groups span 2025-01-01 to 2025-12-31. No raw source altered. The difference is **8,122** net additional mirror records. The additional last date provides a concrete candidate explanation, not proof that all residual records occur that day.

## Record-level comparison: partial actual results, not a national pass

The new read-only `src/reconcile_2025_source.py` compares all 11 columns by full record multiset per calendar month (canonical date representation; explicit null versus NaN; full multiplicities retained). Exact matches first; unmatched original zero min/max bounds may match mirror null only in that direction. No price rescaling, approximate or fuzzy match, modal normalization, holdout inference, model selection or 2025 model inputs. Source-level aggregate reports only; no raw record or price values exported.

| Month | Original | Mirror | Exact | Directional zero-bound/null pairs | Original residual | Mirror residual |
|---|---:|---:|---:|---:|---:|---:|
| Jan | 595,938 | 595,938 | 595,279 | 659 | 0 | 0 |
| Feb | 563,525 | 563,525 | 563,124 | 401 | 0 | 0 |
| Verified partial | 1,159,463 | 1,159,463 | 1,158,403 | 1,060 | 0 | 0 |

Managed execution rejected further processing at the polling boundary after these two monthly results: unsolicited telemetry to dc.services.visualstudio.com, unknown payload, unauthorized. The process did NOT return a complete report. No bypass or retry. March–December record-level evidence unavailable; **8,122 net count difference not yet reconciled**. Do not assume excess rows are all 31 December, deduplicated, or all excluded from the future frozen cohort. Report `source_reconciliation_2025.json` will only be written after all months and exact totals reconcile; currently absent. Owner-side completion is necessary. The source audit report measures only upstream/mirror parity, not future actual performance; do not use its results to alter 2022–24 cohort, validation winners, or candidate configuration.

## Scope and units/rights

Rechecked local pinned Kaggle v134 metadata SHA 1e58fa50ac23f413ceea7676a709febae90b5c0e5e0e7d362030098b227ba2a9. The description expressly declares INR per quintal for minimum, maximum and modal price and GODL-India, with catalogue label Other (specified in description). Mirror acknowledges DMI/AGMARKNET, Manas Khandelwal and original GODL terms, research purpose and non-endorsement; its empty LICENSE is not a separate proprietary-rights clearance. Official DMI SOP (https://www.agmarknet.gov.in/DailyDataEntry/Docs/SOP_DEO.pdf) describes standard Rs/quintal prices and mandatory local conversion; official GODL terms (https://data.gov.in/Godl) permit lawful reuse of covered data with attribution and other terms. Combined with prior owner decision, this supports private noncommercial historical research and Colab processing of **qualified 2022–24** records with all attribution. No direct primary dated-row parity, independently licensed mirror content, broader public/commercial deployment rights, per-market unit-conversion correctness or exact selected 2025 series qualification claimed. Retain source attribution and no implied endorsement.

The actual holdout script now pins the independently verified original SHA, in addition to expected size, mirror hash and post-selection source/split checks. The national comparison does not qualify the selected V2 holdout: existing frozen candidate comparison must pass unchanged after owner returns actual V2 selection.

## V2 status

The precise V2 preprocessing command was rejected at the prior checkpoint for unsolicited telemetry to untrusted Visual Studio endpoint; no repeat/bypass. Actual expanded_v2 manifest and ready transfer package remain absent. Immutable V1/V2 notebooks and frozen data unchanged. No training or holdout inference. Independent synthetic tests added for exact matching, one-way bound normalization, duplicate counts, residual source-only keys and NaN/null distinction. Owner commands in README_V2.md.

Final current M06 regression suite after source-reconciliation tests and exact original SHA gate: 36 passed in 7.62s, zero failures/skips, one existing Starlette TestClient deprecation warning. Neither raw source changed, no national COMPLETE report/expanded manifest/Colab package/holdout manifest produced, no Git staging, commit or push.

## Superseding result: national comparison completed and residual investigation independently verified

Owner's full national report `source_reconciliation_2025.json` SHA-256 35b46dba9c4bd1c6809482747403954ed9e2de2b875505c44f3eff0bec373edd. Bounded independent detailed comparison `source_reconciliation_2025_details.json` SHA-256 24de643f6b5a57ab3e9e80c8dbf66f53cfd817a3206c4b24f955140a69e99ded re-read exact source records, rehashed both original files, verified December aggregates against owner report and compared the entire 2025 approved 50-series wheat mapping. No national re-run, holdout training feature construction, inference, or scoring. The detailed source report contains actual residual prices, and is **excluded from the V2 upload package**.

| National accounting | Count |
|---|---:|
| Original | 5,819,482 |
| Mirror | 5,827,604 |
| Exact matched records | 5,811,080 |
| Directional zero-bound-to-null pairs | 5,315 |
| Original residual | 3,087 |
| Mirror residual | 11,209 |
| Original duplicate excess | 3,081 |
| Mirror duplicate excess | 0 |

January through November have no residuals after the predeclared zero-bound normalization; all remaining records differ in December. National source equivalence is **not established**.

### December reconciliation by date

| Day | Original | Mirror | Exact | Original residual | Mirror residual | Explanation |
|---|---:|---:|---:|---:|---:|---|
| Dec 15 | 6,859 | 6,858 | 6,858 | 1 | 0 | Original-only key/day, invalid modal below minimum |
| Dec 16 | 4,681 | 4,680 | 4,680 | 1 | 0 | Original-only key/day, invalid modal below minimum |
| Dec 28 | 7,547 | 4,465 | 4,463 | 3,084 | 2 | 3,080 exact duplicate copies plus four conflicting rows at two keys versus two averaged mirror rows |
| Dec 29 | 6,053 | 6,052 | 6,052 | 1 | 0 | One original exact duplicate copy |
| Dec 30 | 11 | 5,308 | 11 | 0 | 5,297 | Original has partial reporting coverage; all its rows match; 5,297 additional mirror key-days |
| Dec 31 | 0 | 5,910 | 0 | 0 | 5,910 | All additional mirror key-days; day absent from original |

Every net record is accounted for: 11,207 additional mirror key-days minus 3,081 exact duplicate copies minus 2 original-only invalid records minus 2 net records from the two conflict collapses = 8,122. Not a full missing reporting day on Dec 30 (11 originals exist); Dec 31 entirely missing in pinned original. The extra records are observed coverage differences between these artifacts, not independently confirmed official source updates. No official publication vintage or source revision logs establish why those records differ.

### Two same-key/day discrepancies: observed arithmetic aggregation

Both date 2025-12-28; all prices listed as original declared INR/quintal.

| Full series identity (state / district / market / commodity code-variety-grade) | Original tuples (min, max, modal) | Mirror tuple |
|---|---|---|
| Madhya Pradesh / Jabalpur / Paatan APMC / Black Gram (Urd Beans)(Whole), 8, Urda/Urd, FAQ | (6200, 6800, 6800); (6800, 6800, 6800) | (6500, 6800, 6800) |
| Madhya Pradesh / Seoni / Chhpara APMC / Maize, 4, Local, Non-FAQ | (1500, 1750, 1750); (1710, 1750, 1710) | (1605, 1750, 1730) |

The mirror tuples are exactly the component-wise arithmetic means of both distinct original tuples. This provides evidence consistent with conflict aggregation for these two keys, not a demonstrated official price correction or a generally documented mirror algorithm. No normalization of this difference; the original pipeline would exclude the conflicting series/day rather than average it, and the maize modal actually differs from both original modal observations. The Black Gram series lies outside V2 candidate commodities; Chhpara Maize lies within candidate state/commodity scope but whether it belongs to the frozen future V2 cohort is unknown. Do not use this information to select or exclude series.

Two original-only invalid rows (both Karnataka) are Hubli (Amaragol) APMC Black Gram Dal (Urd Dal), code 264, variety Black Gram Dal, Local, Dec 15 (10000, 10100, 8500); Bangalore APMC Onion, code 23, Puna, Local, Dec 16 (2000, 3400, 1500). The modal is below min in both, consistent with invalid-bound filtering, not documented proof of the mirror publisher's reason for removal. Both outside V2 scope.

### Separate approved wheat scope

| Scope | Original | Mirror | Exact | Original residual | Mirror residual |
|---|---:|---:|---:|---:|---:|
| All Maharashtra wheat | 18,731 | 18,773 | 18,730 | 1 | 43 |
| Fixed approved 50 series | 8,177 | 8,177 | 8,177 | 0 | 0 |

All-Maharashtra wheat residuals: one original exact duplicate on Dec 28; 25 additional mirror key-days Dec 30 and 18 Dec 31. All differences are outside fixed approved 50-series mapping. Frozen mapping SHA-256 250966ed103f72aaf6400c34156c3eb9d3b6551ac9a4a4ca6a0e17bb456d1f52. All 8,177 approved 2025 records are exact without duplicate excess or zero-bound transformation. This is source-scope equality, **not** qualified holdout membership, model performance, or future V2 parity.

### Stage-specific source decision and dependency

- 2022–23 training and 2024 validation: unchanged pinned HF mirror only for exact series passing compared original v134 2022–24 and permitted directional bound-null check; existing frozen V1 data untouched. Original compiler is the independent lineage reference; national 2025 differences not required for V2 preprocessing and cannot influence membership, fit, or validation selection. Existing V2 implementation reads YEARS=(2022,2023,2024), ranks on training support, and tests fixed V1 membership. No 2025 detailed audit included in selection transfer.
- 2025 held-out evaluation: original pinned v134 is the qualification reference; for fixed approved V1 series both sources are exactly equivalent at record level. Do not score V1 now because V2 is the sole predeclared final selection continuation. For expanded V2 use the existing mirror-based holdout only **after** actual selection freeze and strict full selected-series parity with original. If selected series mismatch (including December coverage or duplicate multiplicities), stop and review without dropping series, normalizing averages, changing date bounds, substituting original or proceeding to scoring. No retrospective change of selection. Current weekly target calendar ends 2025-12-28, so Dec 30/31 extras are outside existing weekly target period, but the explicitly frozen source gate remains stricter and is not weakened.
- Neither artifact is direct authenticated DMI published row-level truth. National mixture or mirror aggregation is not eligible as a shortcut. A different canonical source or revised qualification policy would require explicit prospective protocol review without holdout performance access; currently deferred.
- V2 preprocessing is methodologically independent and safe to proceed on 2022–24. Actual execution still blocked by prior managed rejection of expanded_data.py (unsolicited Visual Studio telemetry); the successful **bounded** December/approved wheat inspection does not authorize a previously denied operation. No repeat/bypass. Owner local V2 preflight/package step remains; no re-download or repeated national audit. Existing package builder, frozen protocol and selection notebook untouched. No V2 expanded manifest, ready package, holdout manifest, fit or scored holdout exists.

Verification: detailed independent source inspection passed actual December and fixed cohort; 38 M06 automated tests passed in 6.55s, zero failures/skips; one already-known Starlette deprecation warning. No raw source modification, Git write, database work or model training.
