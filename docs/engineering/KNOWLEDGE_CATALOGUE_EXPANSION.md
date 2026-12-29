# Knowledge Hub content-only expansion — 29 December 2026 IST

The existing 15-resource `backend/knowledge/starter_corpus.json` is unchanged. `backend/knowledge/additional_corpus.json` contains 20 distinct, original reference notes using existing categories and the existing schema. The combined catalogue has 35 entries. This is preparation, not publication; the development database still has the previously verified 15 documents. No source publication, source image, or source PDF has been downloaded or redistributed.

## Source review

The official pages/sections below were opened and readable through the research tool on 29 December 2026. The exact URLs (including relevant PDF page anchors), publishers, original summaries, scope, verification dates and known publication dates are in the additional manifest. Generic institutional landing pages were avoided where more specific evidence could be opened. Dates not reliably established are null; dated references are not represented as current local instructions or open schemes.

| Added reference | Evidence reviewed |
|---|---|
| PM-KUSUM | MNRE official scheme FAQ, PDF page 6 |
| Direct-seeded rice | ICAR 2025 kharif advisory, Uttar Pradesh section, PDF page 269 |
| Wheat establishment | ICAR 2021–22 rabi advisory, PDF page 182 |
| Pulse establishment | ICAR 2025 kharif advisory, PDF page 256 |
| Vegetable nursery | ICAR 2021–22 rabi advisory, PDF page 113 |
| Soil sampling | ICAR 2025 kharif advisory, Himachal Pradesh section, PDF page 84 |
| Biofertilizers | NCONF organic farming training manual, PDF page 22 |
| NPSS | Government PIB AI-enabled farmer advisory explainer, PDF page 5 |
| Rice brown planthopper | DPPQS crop-specific package, PDF page 3 |
| Maize fall armyworm | ICAR 2025 kharif advisory, PDF page 196 |
| Agromet advisories | IMD monsoon FAQ, PDF page 18 |
| AGMARKNET observations | Government Agmarknet 2.0 RFP, PDF page 18, portal description (not a live price source) |
| Natural Farming mission | PIB release 2289030 |
| FPO support | PIB release 2154174 |
| Machinery hiring | Government FARMS app service description |
| MIDH | PIB release 2290632 |
| Residue management | ICAR ex-situ crop residue management publication, PDF page 10 |
| Beekeeping mission | PIB release 2296203 |
| Warehouse receipts | Government PIB explainer 2251543 |
| Subsurface drip | ICAR Indian Farming, December 2025, PDF page 48 |

Existing PMFBY, KCC, Agriculture Infrastructure Fund, Soil Health Card, PMKSY and e-NAM entries were excluded as duplicates; the generic FAO IPM entry was also retained rather than duplicated. Crop-specific monitoring, FPO support, machinery hiring, horticulture, residue management, beekeeping and warehouse receipts provide distinct coverage. The original proposed institutional URLs that returned no readable result were replaced with specific accessible official publications or government releases. The dynamic OGD resource page did not expose meaningful content through the web reader, so the AGMARKNET portal-description section of the official RFP is used instead; no live provider retrieval occurred. The PM-KUSUM portal and scheme page were not readable in the open check, so the official FAQ is used. IMD and ICAR dynamic pages were replaced with readable official PDF sections. No new scheme availability, input rates, financial outcomes, or agricultural guarantees are asserted.

## Verification and activation

* Existing `python -m app.services.knowledge_bundle --file knowledge/additional_corpus.json` validated all 20 records without `--approve`.
* Targeted `security_tests/test_knowledge_catalogue.py -q -W error`: 5 passed in 2.86 seconds. New test verifies 15+20 resource count, distinct keys, titles and exact URLs (specific distinct page anchors are intentional), existing categories, attribution and nonempty indexable passages.
* The existing UI fetches up to 100 resource cards, so 35 requires no UI/API change. Existing 15 entries remain unchanged.
* Only after owner approves the manifest and a fresh, verified normal-development backup: use the existing ingestion CLI with `--approve` against the separately verified development DB identity; ingest the additional manifest only. Do not run against a disposable/production database accidentally. The existing CLI can commit individual documents, so reconcile all 20 source keys, content hashes, categories and nonempty chunks after publication. Never report publication until verified. No database writes, commit, push or deployment in this task.

29 December 2026 IST - Owner approved and published the additional 20 notes using the existing indexer. Actual readback: 35 approved documents, 55 chunks; all original 15 and their passages preserved, all 20 new source metadata and content/passage checks passed (one chunk each). No architecture changes or synthetic resources. Private database backups and publication evidence remain outside Git. Production publication remains separately authorized.
