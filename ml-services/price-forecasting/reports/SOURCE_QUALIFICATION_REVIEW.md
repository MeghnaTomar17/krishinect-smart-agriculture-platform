# M06 source qualification update - 27 December 2026 IST

## Independent evidence

Kaggle original metadata public API retrieved HTTP 200 (v134, April 23 2026); original description contains specific unit INR/quintal for min/max/modal, GOV OGD source and GODL-India licence. `Other (specified in description)` explicitly resolved by same description. Source bytes and paginated official file listing stored in ignored `data/raw/source-review-20261227/`; no credentials used. Original file sizes from listing, local SHA-256 in `source_parity.json`. Full 2022-24 bounded source-parity audit against existing mirror extract; no repeat of the 20,829,034-row profiling. Compare complete composite identity plus report date and numeric min/max/modal, multiplicities, not just matching medians. Results:

| Year | Upstream/mirror cohort rows | Exact matches | Directional zero bound -> null | Other differences after normalization | Selected series daily rows | Selected exact |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 22,238 | 22,234 | 4 | 0 | 11,055 | 11,055 |
| 2023 | 22,581 | 22,578 | 3 | 0 | 11,407 | 11,406 |
| 2024 | 18,935 | 18,935 | 0 | 0 | 9,854 | 9,854 |
| 2025 | 18,773 mirror only | not compared | not compared | not compared | 8,177 mirror only | not compared |

Actual exact examples (upstream and mirror, INR/quintal, all FAQ): Nagpur Other 2022-07-04 min 2040 max 2152 modal 2124; Akola Other 2023-07-05 min 2165 max 2400 modal 2300; Nagpur Sharbati 2024-06-27 min 3000 max 3500 modal 3375. Full report contains twelve representative matched records and observed discrepancy examples. 2023-06-02 Dhule Other FAQ original min 0, mirror min null; both max 2650/modal 2405. Prior rule excludes missing price bounds, no recovery or synthetic values. This is upstream compiler parity, not direct original government observations. No change to mirror bytes. Original totals differ from whole-national mirror (not reprofiled); file encodings and transformations differ; restrict claims to selected cohort. INR/quintal declared at original source, not guessed based on value magnitude. As compared, daily series keys and prices retained; no observed cross-variety/date aggregation within bounded cohort.

## Official/alternative source assessment

Official DMI documentation and OGD catalogue establish variety daily min/max/modal and mixed commodity units (see attribution). AGMARKNET public API state and commodity endpoints both HTTP 403; no attempts to bypass. OGD public resource HTML HTTP 200 but not usable historic rows (dynamic filtering; in-app browser attach timed out before report). No API credentials used or government record parity invented. CEDA official API https://api.ceda.ashoka.edu.in/ requires email and OTP registration; documented prices route https://api.ceda.ashoka.edu.in/documentation/ supports market-level records, but its data may aggregate across variety/grade; alternative would be separate market/commodity cohort with direct source semantics. CEDA non-commercial terms https://ceda.ifre.org.in/api-terms-conditions/ impose citation, visual logo/credit and no endorsement; register only if owner elects alternative. MSAMB official historical page redirected to error; no dated records. Since full training/validation source comparison is conclusive within the selected scope, no need for an alternative dataset now. Direct government date-level check unavailable; clearly distinguish compiler lineage evidence from independent ground-truth verification.

## Next exact action for source-qualified 2025 holdout

A managed egress reviewer denied the remaining original 2025 download due to unrelated Visual Studio telemetry with unspecified payload; do not retry via workaround, use permitted normal owner environment with only required publisher URL. The mirror 2025 file is already acquired and remains unchanged. Only original Kaggle v134 2025 file is missing. Run on owner PowerShell (no existing file overwrite):

```powershell
Set-Location 'D:\projects-personal\krishinect-smart-agriculture-platform'
$root='ml-services/price-forecasting/data/raw/source-review-20261227'
$dest=Join-Path $root 'kaggle_v134_2025.download'
$part="$dest.part"
if ((Test-Path -LiteralPath $dest) -or (Test-Path -LiteralPath $part)) { throw 'Existing source evidence; review first' }
Invoke-WebRequest -Uri 'https://www.kaggle.com/api/v1/datasets/download/khandelwalmanas/daily-commodity-prices-india/parquet%2F2025.parquet?datasetVersionNumber=134' -OutFile $part -TimeoutSec 180
if ((Get-Item -LiteralPath $part).Length -ne 65758648) { throw 'Unexpected upstream download size' }
Move-Item -LiteralPath $part -Destination $dest
Get-FileHash -LiteralPath $dest -Algorithm SHA256
& ml-services/price-forecasting/.venv/Scripts/python.exe ml-services/price-forecasting/src/source_parity.py
if ($LASTEXITCODE -ne 0) { throw 'Source comparison failed' }
python ml-services/price-forecasting/src/qualified_preflight.py --holdout
if ($LASTEXITCODE -ne 0) { throw 'Holdout qualification failed; stop and review' }
```

Publisher list supplies byte size not a published content SHA, so compute local SHA and compare actual Parquet rows. Successful holdout freeze requires 2025 source parity with no unaccounted differences, unchanged qualified 2022-24 features and exact original provisional 2025 membership. If parity or membership fails, stop; no silent scope reduction. Data `qualified_holdout/` remains ignored until generated and verified; never copy provisional files as approved. Upload only verified holdout directory under selection package, then enable final flag once. Selection package can train/refit and freeze validation winner in advance with no 2025 target rows; no final model checkpoint accepted until holdout evaluated and artifact parity verified.

**Current workflow supersedes the historical V1 holdout commands above:** do not run the old V1 scoring path. Acquire only the original file; complete V2 frozen selection first, then use qualify_holdout_v2.py and the controlled final evaluation as documented in M06_COMPLETION_CHECKPOINT.md. The existing source file and V1 evidence are unchanged.

## Latest original 2025 acquisition

Original acquired by owner and independently verified at the expected path, size 65,758,648 bytes, SHA-256 6a5f576d9ffad08bfee6f541bcde6c8d6f7f0df366b124a223bcf49abed37374, readable Parquet with 5,819,482 records. Supersedes earlier download instruction; do not download again. New national audit partial actual results and managed telemetry blocker in 2025_SOURCE_RECONCILIATION_CHECKPOINT.md. Use updated README_V2.md owner block. No 2025 holdout prediction or re-selection.
