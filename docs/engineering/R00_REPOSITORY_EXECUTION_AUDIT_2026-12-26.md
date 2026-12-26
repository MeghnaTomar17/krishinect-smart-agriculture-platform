# R00 — Repository audit, execution plan and development handoff
**26 December 2026 IST | G0 OPEN — owner review required.**

Target: KrishiNect_Product_Development_Master_FINAL.md v2.0. Existing root roadmap remains authoritative for original phase IDs. This is a static, read-only audit, not implementation or a release certification. No application changes, database access, test execution, service startup, model training, installs, commit or push.

## 1. Executive assessment

Reuse the substantial existing implementation. Main is at `734c59fdaa4e22b923330090f3229c45293ec905` tracking origin/main (remote not contacted); previous commits 6e66706 crop, aa66f1d auth, 8d46b64 scaffold. No staged files. **113 modified tracked + 143 untracked = 256 individual paths** before this audit (tracked diff: 11,457 insertions, 2,063 deletions). Most platform stabilization and disease development is uncommitted owner work. Preserve it. No full feature can be declared currently release-verified solely from historical tests.

Critical paths: safe database/browser verification, field/history and inquiry schema, completion of M03, and defensible M04–M06 data acquisition. Four-day freeze is extremely aggressive, not an evidence-based promise. All six ML modules remain mandatory; only explicit owner approval may revise date or label a narrower beta.

New findings: M03 has two completed training epochs and checkpoints, despite an unexecuted saved notebook; canonical split checks pass; M01/M02 artifact hashes match. Both recommendation POST routers have no authentication/role dependency (farmer-only frontend is insufficient). Mandi rows lack provenance/unit/variety/demo flags, so explicit demo seeds cannot be distinguished by query. Fertilizer models and disease checkpoints/manifests are ignored locally, creating artifact portability risks.

## 2. Baseline and verification

| Area | Evidence |
|---|---|
| Backend | backend/app/main.py registers 13 router families; 56 decorated API operations plus /health by static count, not live OpenAPI. FastAPI modular app, async SQLAlchemy, PostgreSQL/PostGIS, Pydantic, HTTPX. Safe error handlers, explicit migration/seed, public static /uploads, liveness only. |
| Frontend | frontend/src/routes/AppRoutes.tsx, package.json: React 18/TS/Vite/Leaflet/Axios; auth, dashboards, listings, maps, messages, notifications, weather, mandi, analytics, crop/fertilizer. Marketplace and mandi UI inside authenticated layout; no admin/new ML routes. |
| Migrations | 001_initial → 002_marketplace_mandi → 003_domain_integrity_constraints → 004_auth_lifecycle. 003/004 untracked; static linear head only, actual applied head unknown. No pending new migration created. |
| ORM | backend/app/models/{user,auth_session,farmer,buyer,farm_location,crop_category,crop_listing,mandi_price,message,notification}.py; no field/cycle/soil/prediction/request/disease/market/knowledge tables. |
| Current checks | AST parsed 123 Python files under backend/app, tests, security_tests, zero errors. M01/M02 hash checks and M03 canonical manifest checks performed; no model loaded or inference run. |
| Historical verification | IMPLEMENTATION_LOG.md: 32/32 DB stabilization; Phase03 49/49 twice; Phase04 56 discovered DB cases not run, 73 security passed + 2 Windows socketpair skips, 34 frontend passed/12 files, lint/build passed; crop 13 and fertilizer 7 passed after elevated local runs. Do not sum repeated runs or claim fresh results. |
| Current environment | Root .venv and disease .venv exist, backend/.venv absent; frontend/node_modules and dist exist. backend/.env exists, frontend/.env absent; no secret values read. No .github/workflows found. |
| Safe test gate | All process variables TEST_DATABASE_URL, APP_ENV, KRISHINECT_ALLOW_TEST_DB_MUTATION, KRISHINECT_TEST_DB_DISPOSABLE, JWT_SECRET_KEY absent. core/database_safety.py requires exact postgresql+asyncpg scheme, host/port, name containing test and disposable, explicit test/1/YES. Do not use development DB. |
| Runtime | Historic isolated PG18.4/PostGIS3.6.2 at 127.0.0.1:55432, not verified currently; target PG16/PostGIS3.4 compatibility unverified. Vite ready but browser/PowerShell loopback timed out historically; Windows socketpair/TestClient issues; use authorized normal local process or Linux CI. |
| Production | No live deployment confirmed. SMTP disabled by default, weather opt-in, market source unapproved. TLS/proxy/secure cookies, readiness, durable media, backups, CI, deployment resources and cost pending. |

References: docs/engineering/IMPLEMENTATION_LOG.md (Phase03, Phase04 continuation, final supplement, closure), REPOSITORY_AUDIT.md (historical), PRODUCTION_READINESS.md (older status; superseded where later evidence exists), ARCHITECTURE_DECISIONS.md, DISPOSABLE_POSTGIS_TEST_SETUP.md, GIS_GAP_ANALYSIS.md, FARM_HISTORY_SCHEMA_REVIEW.md, MARKETPLACE_GAP_ANALYSIS.md, ADMIN_REQUIREMENTS.md, TESTING_STRATEGY.md, MANUAL_ACTIONS.md, docs/roadmap.md and original roadmap.md.

## 3. Complete F01–F27 reconciliation

Status: **I** IMPLEMENTED — VERIFICATION PENDING; **P** PARTIALLY IMPLEMENTED; **N** NOT IMPLEMENTED; **B** BLOCKED; **O** OUT OF RELEASE SCOPE; **V** VERIFIED (requires current acceptance; no full release feature V). BE = backend/app, FE = frontend/src. Tests referenced are existing sources or prior milestone evidence, not fresh passes.

| ID / priority | Status | Backend, database, frontend evidence | Tests and remaining work |
|---|---|---|---|
| F01 MUST identity | P | BE routers/auth,users,farmers,buyers; auth_service/auth_session/004; FE auth pages, AuthContext, AccountSecurity, ProtectedRoutes | test_auth/lifecycle, security, authPages; Phase03 49 prior pass; 56 DB cases pending; real email, HTTPS, cross-tab, role isolation R01/R10 |
| F02 MUST dashboards | P | analytics/farmer, farmers/stats, listing analytics, notifications; FE FarmerDashboard/BuyerDashboard | Dashboards.test; previews and real totals present, field/request metrics absent, DB/browser R02/R06/R07 |
| F03 MUST farms/fields | P | farm_location, maps router (9 ops), gis_service, geo_utils/map schemas; FE FarmMap/MapContainer/mapService; 001 GiST | test_maps/security GIS/FarmMap.test; parcel CRUD already exists, no distinct field/revision/archive, polygon replacement not full vertex editing; R02 |
| F04 MUST field history | N | FARM_HISTORY_SCHEMA_REVIEW design only; no crop cycle/soil/activity/prediction tables or field detail | R02 timeline and schema/retention/ownership tests |
| F05 MUST crop | P | recommendations router/client/service/schema, existing trained service, FE CropRecommendation | test_crop_recommendation, prior 13 service tests; auth/history absent, no per-request SHAP in response; R01/R03 |
| F06 MUST fertilizer | P | fertilizer_recommendations router/client/service/schema, trained service, FE FertilizerRecommendation | test_fertilizer_recommendation, prior 7 service tests; auth/history/portable artifact; R01/R03 |
| F07 MUST disease | P | M03 prep, CNN notebook/source/checkpoints; BE disease adapter stub, no UI/DB | disease test_cnn_v1/pipeline/audit/readiness; finish evaluation/Grad-CAM/API, private media/geotag/history R04/R08 |
| F08 MUST weather | P | weather router/service/provider/cache/schema, FE Weather/weatherService, owner farm weather | test_weather_contracts/Weather.test; disabled default, rights/provider live check, stale/units/advisory R05 |
| F09 MUST mandi | P | mandi_price, mandi_service/router (4 ops), FE MandiPrices | test_mandi; no source/unit/variety/demo marker; seed ambiguity, real source/import R05 |
| F10 MUST nearby mandi | N | farm proximity already exists; no market coordinates/entity/radius route | reuse spatial query pattern, provenance/metrics/missing coordinates R05 |
| F11 MUST listings | P | crops/crop_service/crop_listing/uploads; FE create/edit/details/browse/mine | test_crops/security uploads/query/listing tests; draft/active/sold/archive subset, one image, hard delete blocked 409; real DB/browser R01/R06 |
| F12 MUST nearby listings | N | state/district filters, no consented public point/distance | R05/R06 spatial index and privacy, no private polygon exposure |
| F13 MUST messages/notifications | P | message/notification models, routes/services; FE Chat/Notifications and cursor/poll/read badge | test_messages/notifications/security atomicity/paging; UI tests prior; real DB and request events R01/R06 |
| F14 MUST inquiry | N | listing-linked messages but no persistent PurchaseRequest/status | R06 request model/API/UI, idempotency, participant transitions/atomic notifications |
| F15 TARGET favorites/grade/images | N | single image_url, no favorites or grade | owner-approved optional schema after MUST R06 |
| F16 TARGET reservation/orders | N | no reservation/order; sold status not transaction proof | explicit owner approval, concurrency/rollback/exact once R06 optional |
| F17 MUST analytics/timeline | P | farmer/listing aggregates, FE Analytics/dashboards | dashboard/fixtures; field and buyer request history missing, no revenue claims R07 |
| F18 TARGET admin, secure minimum | P | RequireAdmin guard, no registered admin router/UI/data model | verify role denial/secure bootstrap MUST; approved moderation/audit only R07 |
| F19 TARGET knowledge search | N | ai-assistant scaffold, BE placeholder, no corpus/index/UI | approved corpus/rights, retrieval benchmark/citations R07 |
| F20 TARGET grounded RAG | N | no generation runtime | F19 and resource/quality gate; honest cited search if not delivered |
| F21 MUST reliability/deploy | P | security config, error handling, responsive shell, tests/Compose | actual browser/mobile, DB compatibility, CI/security/performance/readiness/restore R01/R09/R10 |
| F22 R2 payment/KYC/logistics | O | not implemented | separate approval; no real payment claim |
| F23 R2 ratings/disputes | O | no verified transaction/review | defer until approved completed exchange |
| F24 MUST M04–06 | B | modules and BE clients scaffolds only; no data/model/API/UI | approved sources/targets immediately, independent A0–A4 model gates R04/R08 |
| F25 R2 multilingual/offline/push | O | responsive shell, no full i18n/offline/push | baseline accessibility remains F21 |
| F26 R2 satellite/IoT/expert | O | no verified implementation | future rights/domain validation |
| F27 R2 finance/contracts/logistics | O | not implemented | separate feasibility/regulatory/business approval |

### GIS and ecosystem detail

Preserve WGS84 lon/lat Point/Polygon/MultiPolygon, Shapely validation, ST_Intersects, ST_DWithin geography plus bounding envelope, ST_Area(geography)/10000, existing geometry GiST. FarmMap has point placement, polygon draw/replacement, manual coordinates, import/export, pagination; not true child-field edit/revision. Existing area_hectares and manual point area require careful legacy compatibility if canonical m² introduced. db.delete(farm) and CASCADE threaten future historic records; adopt approved archive rather than destroying data. Reuse existing ownership queries; actual spatial index plans, two-account DB and mobile tests still needed. No market/listing point, consented proximity, disease geotag, prediction history or crop-cycle/soil records. Weather reads owner-scoped farm representative location, not a sensor or standalone ML model. Public upload mount unsuitable for private disease media. Existing listing Numeric quantities/price positive checks, unit string, state/district filtering; normalize comparable units before price comparisons. Messaging is not a purchase request; do not invent sales.

## 4. Six-model readiness

| ML | Dataset, notebooks and artifact | Integration / readiness |
|---|---|---|
| M01 | datasets/raw/crop_recommendation.csv; crop-recommendation/notebooks 02–10, 07_final_evaluation, 08_explainability. artifacts/crop-recommendation/{model.joblib,metadata.json,manifest.json}; tracked 17,686,745 bytes; SHA256 ca088012f1a7d7ca19c1c4d4066ca100e6d6004c8296aeef4f30b3b46184311e matches. Historical 22 classes, macro F1 .996966 | src/crop_recommendation/api/{app,routes}.py, inference/service, BE POST /api/v1/crop-recommendation, FE route. Preserve model; auth, history, live verification. |
| M02 | datasets/raw/crop_fertilizer_dataset.csv; fertilizer-recommendation/notebooks 01–10, 08 eval, 09 explainability, 10 pack. artifacts/final_model/{fertilizer_recommendation_pipeline.joblib,phase10_fitted_pipeline.joblib,input_schema.json,manifest.json,MODEL_CARD.md}; 137,415,322 and 137,415,034 bytes, ignored. SHA256 d4b13b0453a3949415948671cea4e7d888a4fb8b47d8311a39f120c7db542850 and 8fd9c021eb6456651ec3657a3b39a8cd686879af4ccb58820e7fe5e6a5a16f10 match. Historical 4513 rows, 19 classes, accuracy .954596, F1 .971207 | app/{main,model_service,schemas}.py; BE POST /api/v1/fertilizer-recommendation; FE route. Preserve, authorize, history, approved artifact distribution. |
| M03 | PlantVillage, two executed preprocessing/exploration notebooks, existing 03_custom_cnn_baseline.ipynb, two epochs/checkpoints (below) | src/plantvillage_pipeline.py, cnn_v1.py, training_readiness.py and tests; no service/UI/DB. PARTIAL. |
| M04 | yield-prediction README/architecture/placeholder only; no local suitable dataset/notebook/model found | BE placeholder and URL setting only. BLOCKED: actual approved crop/region/season/year yield data, units, release-time features, group/time holdout, median baseline vs compact ensemble, MAE/RMSE/bias. No realized production leakage. |
| M05 | irrigation-engine scaffold only, no observed target/measurement data | BE placeholder. BLOCKED: measured soil/irrigation target, units/depth/site/time, grouped holdout, asymmetric errors/abstention and baseline. No synthetic labels or rules presented as trained model. |
| M06 | price-forecasting scaffold, no approved actual historical series in inspected module/shared data | BE placeholder. BLOCKED: dated market/commodity/variety/unit series, cutoff/horizon; rolling-origin backtest vs naive/seasonal baseline, lagged regressor, MAE/RMSE/MASE, no future leakage. R05 shared series contract. |

M01 features N,P,K,temperature,humidity,ph,rainfall; output crop/confidence/top_predictions(3)/model_version. M02 exact features District_Name,Soil_color,Crop,Nitrogen,Phosphorus,Potassium,pH,Rainfall,Temperature; output predicted_fertilizer/confidence/model_version. BE schemas/recommendation.py and fertilizer_recommendation.py forbid extra keys and validate finite inputs. Both main routes lack farmer-role dependencies; add after approval. Preserve private service payloads; optional authorized field ID in main API wrapper only. No fake confidence calibration, explanation or fertilizer dosage. M03–M06 contracts must freeze after actual data, separate artifact readiness/unsupported-input/actual inference. Weather and knowledge are separate capabilities.

### M03 exact continuation

Under ml-services/disease-detection:
- data/raw/plantvillage/raw/color exists; data/metadata/plantvillage_{split_manifest.csv,training_eligibility.csv,class_mapping.json,preprocessing_config.json}; reports/plantvillage_split_manifest_checksums.json, preprocessing_report.md, training_readiness.json/md. 52,448 unique paths, all 52,448 files present, train 36,715 / val 7,873 / test 7,860, 38 classes each, no group_id or sha256 spans splits. Canonical six-column manifest digest af49d9305be0f55dc58f12923dd538df91955fe1e363134e3cdedbd1bc6915a3 and all per-split checksums match. Physical CSV hash 4a606a4cb6219ad544ef95d8246bc7cc4646cca4dea65c3a703060ade2a92c3e differs by design from canonical subset, not corruption. No fresh per-image decode/hash audit. Prior report: 54,305 originals, 1,836 unresolved + 21 redundant excluded, 14 crops, CC BY-SA 3.0 attribution/rights review; specimen isolation not proven.
- Frozen 128x128 RGB, train normalization mean [0.46602069,0.48833757,0.40888673], std [0.18827396,0.16333760,0.20798678], batch32, seed42, workers0 Windows. 01_plantvillage_data_exploration.ipynb and 02_dataset_preprocessing.ipynb each saved executed 8/8 code cells, no saved errors. Do not redo.
- 03_custom_cnn_baseline.ipynb saved with 14 code cells, no execution counts; actual run exists: experiments/cnn_v1/runs/run_20261216_153918/{training_history.csv,json,environment.json,experiment_config.json,model_summary.json,best_model.pth,last_checkpoint.pth}. Best checkpoint SHA256 5f4779bedffa9d324648f7a72cf5102e6a4423d0ee382ebd1021e36d9e102182; last e7810c85360702b78f4dc74abc74c46a172e54f45ef8c45b80eb0dea3e581651. Bytes hashed, not deserialized. No final holdout or package.
- CNN 427,174 parameters, blocks 32/64/128/256, Adam .001, dropout .3, 20 epochs max/patience5. Epoch1 val accuracy .83513 F1 .76309 (1836.68s), epoch2 .84618 F1 .78182 (1449.04s), best=2. Recorded CPU ~27.4 min/epoch, remaining 18 ~8.2h subject to resources; prior free RAM 1.79GiB of 15.43GiB.
- After approval inspect trusted checkpoint compatibility, set RESUME_FROM to last_checkpoint.pth, resume epoch3 in new output directory, preserve original run. cnn_v1.fit verifies config/model/training/dataset_version/normalization/split and restores optimizer/RNG. Changing max epochs blindly fails resume config comparison. Review budget first; timebox transfer candidate (rights/compute), freeze selection on validation then test once, Grad-CAM, artifact card, actual API. Extend existing 03 notebook for all remaining steps; M04/05/06 each one new consolidated notebook (3 new, maximum 4). No duplicate preprocessing or stage-only notebooks.

## 5. Severity-ordered blockers

| Severity | Blocker | Recovery |
|---|---|---|
| P0 release gate | Safe DB process gates absent, 56 previously blocked integration tests | Owner test-only credential, verify isolated identity, current suite warning-strict/repeat R01 |
| P0 release gate | Dirty 256 paths, untracked migrations/owner model work | Review baseline groups; no reset/stash/clean |
| P0 release gate | M04–M06 actual data/labels unavailable locally | Immediate source/rights/target feasibility, narrow validated scope, escalate infeasible date |
| P1 | M01/M02 lack backend auth/role, no field history | R01 direct role/unauth negative tests, R03 history |
| P1 | M03 incomplete eval/artifact/service | R04 resume, validation freeze/test/Grad-CAM/package, R08 actual UI |
| P1 | Hard farm delete, public media mount; privacy/retention | R02 history/archive and R08 private media |
| P1 | Mandi demo ambiguity, no dated source/units | R05 provenance schema and real import, explicit stale/unavailable |
| P1 | No inquiry or public proximity | R05/R06 consented locations, persistent two-party inquiry |
| P1 | Email disabled, no deployed verify/reset | approved SMTP, secure same-origin TLS, actual smoke |
| P1 | Browser loopback/Windows skips, no CI, target DB unknown | approved native/Linux test run, browser E2E, target compatibility |
| P1 | Artifact portability, cloud resources and backup/restore unverified | approved distribution, all six readiness and storage/rollback checks |
| P2 | Cross-tab strict refresh replay, warnings, generated tracked files, upload orphan retention | review test evidence; fix if blocking, no weakening security or owner file deletion |
| P2 | Optional admin/RAG/favorites/reservation compete with MUST | owner scope decision, accurate labels |

## 6. R00–R10 phase reconciliation

Root roadmap high-level phases: 1 foundation, 2 DB, 3 backend, 4 auth, 5 farmer, 6 buyer, 7 marketplace, 8 GIS, 9 communication, 10 weather, 11 ML, 12 DL, 13 assistant, 14 analytics, 15 frontend, 16 QA, 17 security, 18 DevOps, 19 performance, 20 release. Historical Phase03/04 engineering milestones are separate labels.

| Phase | Status | Root mapping | Required exit |
|---|---|---|---|
| R00 | P | all/1–3,16,17 | audit done, decisions, baseline grouping, DB and ML data contracts pending |
| R01 | B | 1–4,7,9,15–17 | current DB/browser/auth/security regression closure |
| R02 | P | 2,5,8,15–17 | field hierarchy/history/archive/area/ownership and map |
| R03 | P | 5,11,15–17 | preserve artifacts, role, field/history actual inference |
| R04 | B | 11–12,16 | M03 partial, M04–06 data blocked; all real artifact/service gates |
| R05 | P | 8,10,11,15–17 | weather rights, real mandi ingestion and nearby market/listing |
| R06 | P | 6,7,9,15–17 | real inquiry and two-account message/notifications |
| R07 | P | 13–15,17 | actual analytics, secure admin minimum, optional approved knowledge |
| R08 | N | 5,8,11–12,15–17 | actual six-model integrated UI/API/history |
| R09 | N | 15–19 | all MUST, current tests, performance, security, G4 signoff |
| R10 | N | 18–20 | approved host, six production smokes, persistence, restore, G5 |

## 7. Dependency-ordered remaining execution plan

Provisional effort estimates, not commitments. One platform/schema owner (Claude), Codex within ML modules, Meghna approves sources/decisions and runs notebooks, ChatGPT reviews contracts. No simultaneous shared migration/router edits. Commands are proposed later verification, NOT executed now. DB tests require approved disposable target. Use appropriate installed venv, frontend npm.cmd.

| Task / features | Likely paths, dependency, effort | Acceptance / verification |
|---|---|---|
| R00.4–8/G0 | Review this audit, decisions, DTO/schema ownership, approved data, artifact delivery and baseline cleanup; 1–2h plus source access | Owner review, confirmed isolated credential and contracts, no app changes until approval |
| R01.1–7/F01,11,13,21 | backend/app/routers/{recommendations,fertilizer_recommendations,auth}.py, core/dependencies.py, regression tests, actual defect paths only; requires safe DB; 2–5h plus environment | backend python -m pytest -q -W error tests, repeat python -m pytest -q tests, python -m pytest -q -rs security_tests; frontend npm.cmd test -- --reporter=default, npm.cmd run lint, npm.cmd run build; two-role browser, wrong role/unauthorized direct tests, migration head |
| R02.1–7/F03,04 | reuse farm_location and maps/gis_service/geo_utils/schema, new field/crop_cycle/soil_observation/prediction model(s) and serialized 005+ migrations, FE FarmMap and field detail/timeline; after R01/owner archive policy, 5–10h | pytest tests/test_maps.py and new field tests/security GIS; actual map/area, archive/revision/history, EXPLAIN and negative ownership; mobile |
| R03/F05–06 | BE recommendation schemas/routers/services, shared history model, FE recommendation pages/services; artifact verification independent; history depends R02, 2–4h | prior service tests rerun, real adapter calls, timeout/error/role, actual saved result/version, unchanged feature contract |
| R04.1–8/F07 | disease-detection/ existing 03 notebook/src/cnn_v1.py; add final eval/Grad-CAM/export/private inference app/tests/model card; independent DB, 1–3h engineering plus measured CPU budget (18 epochs ~8h on historical hardware) | A/B validation and D0–D4, trusted checkpoint resume, test once after freeze, image bounds/actual smoke, model card |
| R04.9/F24 | yield-prediction/notebooks/M04_Yield_EndToEnd.ipynb + source/service/tests; approved dataset, 3–5h estimate after data | A0–A4, scope/units, grouped/time holdout vs baseline, checksum, actual inference, pytest new module suite |
| R04.10/F24 | irrigation-engine/notebooks/M05_Irrigation_EndToEnd.ipynb + source/service/tests; approved actual target/units, 3–5h after data | A0–A4, group/time holdout, asymmetric error, safeguards/abstain, unsupported/stale checks |
| R04.11/F24 | price-forecasting/notebooks/M06_Mandi_Price_Forecast_EndToEnd.ipynb + source/service/tests; approved dated series, 3–5h after data | A0–A4, chronological naive benchmark/backtest, horizon/series tests, actual prediction and provenance |
| R05/F08–10,12 | weather_provider/weather_service, mandi_price + market/import schema, mandi_service/router, import script, crop_listing public point, FE Weather/MandiPrices/CropListings; R02/approved sources, 5–9h | provider/source date/units/demo isolation, idempotent ingestion, nearby GiST queries, privacy/failure tests; pytest test_mandi/test_maps/security weather and new coverage |
| R06/F11–16 | new purchase_request model/schema/router/service and migration, crop_service/notifications/message linkage, FE CropDetails/inquiries/dashboards; R01/R05 contracts, 4–8h | actual two-account publish→inquire→respond/withdraw, idempotency/role/atomicity; pytest tests/test_crops.py tests/test_messages.py tests/test_notifications.py plus request cases |
| R07/F17–20 | analytics_service/router + FE Analytics/dashboards, secure admin guard and approved optional audit/knowledge corpus/index/UI; R02/R05/R06 backing data, required 3–6h, optional 4–8h additional | real scoped totals/negative tests, retrieval citations and insufficient evidence only if approved, no fake RAG |
| R08/F07,F24 | BE ai_modules + actual new model routers/services/schemas, prediction/disease observation/forecast storage, private media, FE disease/yield/irrigation/mandi and field history; R02/R04/R05, 5–9h | six actual UI/API predictions, saved history, valid/invalid/unsupported/unavailable, geotag privacy, north-star E2E |
| R09/G4 | CI, focused release fixes, performance checks, docs and reviewed staging; after all MUST, 4–8h | full DB/security/service/frontend/browser/build/scan, per-model hashes, measured latency, G4 approval; no unresolved P0/P1 |
| R10/G5 | infrastructure/config/README/cards/runbooks, hosting only authorized after G4; 6–12h+ provisioning | target PostGIS/version, deliberate migrations, private services, TLS, durable media restart, backup/restore/rollback, six individual production smokes, G5 approval |

Workload exceeds four days for one person; parallel reuse helps but data acquisition is unbounded. Do not run multiple heavy jobs on prior low-free-RAM machine. No silent model deferral.

## 8. Schedule (IST)

| Date | Platform / Claude | ML / Meghna + Codex | Checkpoint |
|---|---|---|---|
| Dec 26 remaining session | R00 review, test credential and approved grouping, R01 | M03 checkpoint/resource plan; M04–M06 approved source/label feasibility | G0 only after owner decisions, explicit blockers |
| Dec 27 | Close R01, R02 and R03 history | Resume/timebox CNN, M04/05 baseline, M06 cutoff/naive | field contracts, DB, model validation |
| Dec 28 | R05 localized data, R06 inquiries/communication, required R07 analytics | M03 selection/holdout/Grad-CAM, M04–06 held-out/backtest/export/services | six artifacts and actual inference; optional scope decision |
| Dec 29 | R08 all six UI/API and E2E, R09 freeze/test | model parity, performance and limitations | G4 go/no-go; revise date or narrower beta only with permission |
| Dec 30 | only after G4 provision, migrate, deploy TLS/storage | cloud readiness all six | production smoke and defects |
| Dec 31 | fixes, security, backup/restore, README | individual real production predictions | G5 acceptance or explicit blocked status |

## 9. Immediate next task — pending approval

R00 decision gate, then R01 safe baseline restoration. Owner approves proposed baseline grouping and supplies dedicated test-only credential securely in local process (never paste password into chat). Verify previously documented 127.0.0.1:55432 / krishinect_test_disposable / krishinect_test / PG18.4/PostGIS3.6.2 identity; do not assume currently running. TEST_DATABASE_URL exact postgresql+asyncpg scheme and safe named DB, APP_ENV=test, KRISHINECT_ALLOW_TEST_DB_MUTATION=1, KRISHINECT_TEST_DB_DISPOSABLE=YES and test JWT secret >=32 chars. Confirm fixture before connecting; never ordinary dev/prod. Run current full DB tests warning-strict/repeat, security/frontend, actual browser, record exact pass/fail/skips. Fix only demonstrated defects and M01/M02 farmer-role denial gap with direct HTTP tests. No retraining M01/M02. Parallel approved ML track R04 source feasibility and M03 checkpoint reconciliation only, no shared edits. If credentials missing, report blocked and don't bypass. No implementation begun.

## 10. Owner decisions / credentials

- DEC01/21 six MUST confirmed; approve remaining scope, no silent reductions. DEC02/03 farm vs field schema/legacy point area, archive/history/overlap/erasure; DEC04 coarse public location consent. DEC05/06 no-money inquiry semantics, quantity/unit/idempotency/withdrawal; no reservation/payment by default. Existing draft→active, active→sold/archive, archived→active, sold terminal approved historically.
- DEC07/08 weather/mandi provider and tile/geocoder rights, source/date/unit/provenance, actual market positions and demo isolation. DEC22 actual M04 yield source/target scope, M05 observed irrigation labels, M06 historical series. Sources/rights not externally verified here.
- DEC09/10 private/public media/storage/retention, SMTP provider and credentials, notification retention, trusted proxy.
- DEC11/12 cited corpus and local generation feasibility, admin secure minimum/moderation/bootstrap. DEC18 M03 checkpoint trust, CPU budget and pretrained weight rights, thresholds before held-out test.
- DEC14–16 preserve M01/M02, no paid proprietary core API or forced Docker, isolated DB. DEC17 host/credits/CPU/RAM/PostGIS/storage/cost authorization before spend. DEC19 analytics consent. DEC20 scoped commit and explicit push/G4/G5 approvals.
- Secure local disposable credential, authorized Windows/Linux browser/test environment, approved artifact distribution, actual production secret store/domain/TLS/persistence/restore.

## 11. Working-tree stabilization proposal

No staging/cleanup. Appendix inventories every pre-existing dirty path with proposed classification, not verified hunk-level approval. Review actual diffs and cross-domain dependencies before staging. Suggested logical groups:

1. Documentation/audit snapshot: root master, MANUAL_ACTIONS, architecture/docs/engineering including this audit, review sensitive operational details; root roadmap.md currently ignored, owner decides tracking.
2. Foundation: config/errors/database safety/session/seed/main, migration003/domain model constraints, relevant tests/security, README/infrastructure. Split shared hunks by coherent dependencies.
3. Auth: migration004/session/model/service/router/security/rate limiter/email; frontend auth/profile/API tests and config. Review shared main/config hunks first.
4. GIS/weather/mandi/analytics: existing map routes, services, schema, UI, weather adapter, mandi query, analytics, relevant regression tests.
5. Marketplace/communication/dashboard UI, uploads safety, notifications, frontend tooling/lockfiles/design and tests. Separate cohesive commits where practical.
6. Owner M03 research/preprocessing/CNN notebooks, source/tests, approved compact metadata/reports. Preserve ignored raw/split/checkpoints with separate approved backup and hashes. Notebooks 01/02 ~10.5MB/1.65MB; check rights/size, never silently strip outputs. M02 two ~137MB local ignored artifacts: approved artifact storage not casual Git add; M01 tracked model preserved.

Proposed .gitignore improvements (approval only): .pytest-tmp-*/ and backend/uploads/ (keep runtime data, confirm markers), *.tsbuildinfo (already tracked; explicit reviewed untracking or restore generated changes); frontend/vite.config.js and .d.ts only if confirmed generated from TS and unnecessary at runtime (currently tracked). Root uploads/ also review. Preserve .env/secrets, raw data/model ignore patterns. Do not delete uploaded images, model checkpoints or local configs. Existing tracked generated files need explicit owner approval before untracking. Inspect path-specific diffs and git diff --cached --check; stage only explicitly reviewed paths by scope. Verify clean status after approved commits/exclusions; never reset, clean, stash, blanket add or push. No commits now.

## 12. Persistent engineering handoff

This new R00 audit combines execution plan and handoff snapshot to honor the strict one-new-document rule and preserve existing REPOSITORY_AUDIT.md and IMPLEMENTATION_LOG.md. After review, adopt or reference it from existing audit, create EXECUTION_PLAN.md and DEVELOPMENT_HANDOFF.md (or approved equivalent), append factual task history to IMPLEMENTATION_LOG.md after each authorized task. Maintain task/phase/model status, exact changed paths, actual commands/environment/results, migration/DTO/model version, branch/commit, blockers, owner actions and next precise task. No source changes or commits in R00. Frozen existing architecture: modular FastAPI + React + PostgreSQL/PostGIS + private independent inference; preserve M01/M02 feature contracts and M03 split; new field/model/inquiry contracts require approval. Next task §9. This document's proposed paths/estimates are not actual implementation.

## Appendix — per-path working-tree inventory

M = unstaged modified, ?? = untracked. Classification is proposed handling from path/type and recovered evidence; not blanket approval. Secret values and upload contents intentionally not opened.


| Status | Path | Bytes now | Proposed classification |
|---|---|---:|---|
| M | `README.md` | 3009 | Documentation; review |
| M | `backend/.env.example` | 1558 | Configuration template; review placeholder-only |
| M | `backend/Dockerfile` | 474 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/README.md` | 1744 | Documentation; review |
| M | `backend/alembic.ini` | 747 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/alembic/versions/README.md` | 761 | Documentation; review |
| M | `backend/app/ai_modules/ai_assistant/client.py` | 633 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/ai_modules/disease_detection/client.py` | 658 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/ai_modules/irrigation_engine/client.py` | 658 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/ai_modules/price_forecasting/client.py` | 658 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/ai_modules/weather_intelligence/client.py` | 673 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/ai_modules/yield_prediction/client.py` | 653 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/core/config.py` | 4672 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/core/constants.py` | 891 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/core/dependencies.py` | 4979 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/core/security.py` | 2828 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/database/seed.py` | 4919 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/database/session.py` | 1418 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/main.py` | 4336 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/middleware/auth_middleware.py` | 278 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/middleware/logging_middleware.py` | 290 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/models/__init__.py` | 829 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/models/crop_listing.py` | 2585 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/models/mandi_price.py` | 1628 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/models/message.py` | 1899 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/models/notification.py` | 1177 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/models/user.py` | 1896 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/routers/auth.py` | 13376 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/routers/crops.py` | 5035 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/routers/mandi.py` | 2372 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/routers/maps.py` | 3291 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/routers/messages.py` | 2025 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/routers/notifications.py` | 1518 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/schemas/auth.py` | 2703 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/schemas/crop.py` | 5060 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/schemas/mandi.py` | 1185 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/schemas/map.py` | 3693 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/schemas/message.py` | 1175 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/schemas/user.py` | 385 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/services/auth_service.py` | 19200 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/services/crop_service.py` | 14797 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/services/gis_service.py` | 11372 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/services/mandi_service.py` | 7933 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/services/message_service.py` | 12045 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/services/notification_service.py` | 5202 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/utils/geo_utils.py` | 3558 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/utils/helpers.py` | 236 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/utils/pagination.py` | 388 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/utils/uploads.py` | 5180 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/app/utils/validators.py` | 261 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/requirements.txt` | 455 | Legitimate implementation/tooling candidate; review diff |
| M | `backend/tests/README.md` | 1761 | Documentation; review |
| M | `backend/tests/conftest.py` | 6030 | Tests; review |
| M | `backend/tests/test_auth.py` | 3417 | Tests; review |
| M | `backend/tests/test_crops.py` | 14299 | Tests; review |
| M | `backend/tests/test_health.py` | 611 | Tests; review |
| M | `backend/tests/test_mandi.py` | 1728 | Tests; review |
| M | `backend/tests/test_messages.py` | 6798 | Tests; review |
| M | `docs/api-documentation.md` | 11975 | Documentation; review |
| M | `docs/architecture.md` | 3025 | Documentation; review |
| M | `docs/database-schema.md` | 6593 | Documentation; review |
| M | `docs/deployment-guide.md` | 2764 | Documentation; review |
| M | `docs/future-ai-modules.md` | 2702 | Documentation; review |
| M | `docs/gis-module.md` | 3509 | Documentation; review |
| M | `docs/roadmap.md` | 7170 | Documentation; review |
| M | `frontend/.env.example` | 160 | Configuration template; review placeholder-only |
| M | `frontend/README.md` | 1220 | Documentation; review |
| M | `frontend/package-lock.json` | 235360 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/package.json` | 1226 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/components/common/Button.tsx` | 732 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/components/common/Card.tsx` | 496 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/components/forms/FormField.tsx` | 1451 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/components/maps/MapContainer.tsx` | 5276 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/components/marketplace/ListingCard.tsx` | 3434 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/context/AuthContext.tsx` | 3686 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/hooks/useMap.ts` | 2354 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/hooks/useUnreadMessages.ts` | 2144 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/index.css` | 52530 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/layouts/AuthLayout.tsx` | 2089 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/layouts/DashboardLayout.tsx` | 7375 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/analytics/Analytics.tsx` | 6842 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/auth/Login.tsx` | 2542 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/auth/Register.tsx` | 4925 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/dashboard/BuyerDashboard.tsx` | 10484 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/dashboard/FarmerDashboard.tsx` | 11184 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/maps/FarmMap.tsx` | 18082 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/marketplace/CreateListing.tsx` | 7058 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/marketplace/CropDetails.tsx` | 3635 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/marketplace/CropListings.tsx` | 7418 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/marketplace/MyListings.tsx` | 4032 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/messages/Chat.tsx` | 10569 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/pages/profile/Profile.tsx` | 4473 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/routes/AppRoutes.tsx` | 5143 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/services/api.ts` | 3296 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/services/authService.ts` | 4981 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/services/cropService.ts` | 2693 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/services/mapService.ts` | 1402 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/services/messageService.ts` | 1682 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/types/mandi.ts` | 1158 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/types/map.ts` | 857 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/types/marketplace.ts` | 1776 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/types/message.ts` | 878 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/src/types/user.ts` | 377 | Legitimate implementation/tooling candidate; review diff |
| M | `frontend/tsconfig.node.tsbuildinfo` | 48671 | Tracked generated candidate; confirm before untracking |
| M | `frontend/tsconfig.tsbuildinfo` | 2855 | Tracked generated candidate; confirm before untracking |
| M | `frontend/vite.config.d.ts` | 245 | Tracked generated candidate; confirm before untracking |
| M | `frontend/vite.config.js` | 825 | Tracked generated candidate; confirm before untracking |
| M | `frontend/vite.config.ts` | 796 | Legitimate implementation/tooling candidate; review diff |
| M | `infrastructure/README.md` | 697 | Documentation; review |
| M | `infrastructure/docker-compose.yml` | 1816 | Legitimate implementation/tooling candidate; review diff |
| M | `ml-services/README.md` | 1000 | Documentation; review |
| M | `ml-services/disease-detection/README.md` | 5707 | Documentation; review |
| M | `ml-services/disease-detection/architecture.md` | 2454 | Documentation; review |
| ?? | `.pytest-tmp-crop-phase04-rerun/test_manifest_integrity_failur0/artifact/manifest.json` | 333 | Generated test temporary; exclude |
| ?? | `.pytest-tmp-crop-phase04-rerun/test_manifest_integrity_failur0/artifact/metadata.json` | 521 | Generated test temporary; exclude |
| ?? | `.pytest-tmp-crop-phase04-rerun/test_manifest_integrity_failur0/artifact/model.joblib` | 24233 | Generated test temporary; exclude |
| ?? | `.pytest-tmp-crop-phase04-rerun/test_prediction_contract_rejec0/artifact/manifest.json` | 333 | Generated test temporary; exclude |
| ?? | `.pytest-tmp-crop-phase04-rerun/test_prediction_contract_rejec0/artifact/metadata.json` | 520 | Generated test temporary; exclude |
| ?? | `.pytest-tmp-crop-phase04-rerun/test_prediction_contract_rejec0/artifact/model.joblib` | 24233 | Generated test temporary; exclude |
| ?? | `.pytest-tmp-crop-phase04-rerun/test_round_trip_preserves_pred0/artifact/manifest.json` | 333 | Generated test temporary; exclude |
| ?? | `.pytest-tmp-crop-phase04-rerun/test_round_trip_preserves_pred0/artifact/metadata.json` | 520 | Generated test temporary; exclude |
| ?? | `.pytest-tmp-crop-phase04-rerun/test_round_trip_preserves_pred0/artifact/model.joblib` | 24233 | Generated test temporary; exclude |
| ?? | `KrishiNect_Product_Development_Master_FINAL.md` | 178259 | Documentation; review |
| ?? | `MANUAL_ACTIONS.md` | 8398 | Documentation; review |
| ?? | `architecture.md` | 1233 | Documentation; review |
| ?? | `backend/alembic/versions/003_domain_integrity_constraints.py` | 1372 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/alembic/versions/004_auth_lifecycle.py` | 5950 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/core/database_safety.py` | 1198 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/core/errors.py` | 3402 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/models/auth_session.py` | 3411 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/routers/analytics.py` | 950 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/routers/weather.py` | 2209 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/schemas/analytics.py` | 1059 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/schemas/notification.py` | 318 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/schemas/weather.py` | 990 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/services/analytics_service.py` | 3676 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/services/auth_rate_limiter.py` | 1982 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/services/email_delivery.py` | 2188 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/services/weather_provider.py` | 5034 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/app/services/weather_service.py` | 2859 | Legitimate implementation/tooling candidate; review diff |
| ?? | `backend/security_tests/async_helpers.py` | 725 | Tests; review |
| ?? | `backend/security_tests/test_auth_security.py` | 3587 | Tests; review |
| ?? | `backend/security_tests/test_database_safety.py` | 2453 | Tests; review |
| ?? | `backend/security_tests/test_gis_validation.py` | 4327 | Tests; review |
| ?? | `backend/security_tests/test_marketplace_queries.py` | 1749 | Tests; review |
| ?? | `backend/security_tests/test_message_notification_atomicity.py` | 3050 | Tests; review |
| ?? | `backend/security_tests/test_message_pagination.py` | 3748 | Tests; review |
| ?? | `backend/security_tests/test_notifications.py` | 4938 | Tests; review |
| ?? | `backend/security_tests/test_safe_errors.py` | 7796 | Tests; review |
| ?? | `backend/security_tests/test_schema_contracts.py` | 3383 | Tests; review |
| ?? | `backend/security_tests/test_upload_references.py` | 918 | Tests; review |
| ?? | `backend/security_tests/test_upload_validation.py` | 4246 | Tests; review |
| ?? | `backend/security_tests/test_weather_contracts.py` | 3077 | Tests; review |
| ?? | `backend/tests/test_auth_lifecycle.py` | 15576 | Tests; review |
| ?? | `backend/tests/test_notifications.py` | 5621 | Tests; review |
| ?? | `backend/uploads/listings/70fd7ad196e044ea9bf3df16a33105d2.png` | 69 | Runtime media; preserve locally, exclude pending retention |
| ?? | `backend/uploads/listings/75d34b69fc524a4ca63a1e620d6d4df1.png` | 68 | Runtime media; preserve locally, exclude pending retention |
| ?? | `backend/uploads/listings/ab3ecce520a14035b728d56ce741f2e8.png` | 69 | Runtime media; preserve locally, exclude pending retention |
| ?? | `backend/uploads/listings/b680bbc320cb4687b6812e54e31472c9.png` | 69 | Runtime media; preserve locally, exclude pending retention |
| ?? | `backend/uploads/listings/c7858121c79c4799b7fa7f97f988c226.png` | 69 | Runtime media; preserve locally, exclude pending retention |
| ?? | `backend/uploads/listings/e583a5855f744b7081d073b5684030c1.png` | 68 | Runtime media; preserve locally, exclude pending retention |
| ?? | `backend/uploads/listings/f62ca571c5ec4ce59d4c8e5cc1e9fa78.png` | 69 | Runtime media; preserve locally, exclude pending retention |
| ?? | `docs/engineering/ADMIN_REQUIREMENTS.md` | 3215 | Documentation; review |
| ?? | `docs/engineering/ARCHITECTURE_DECISIONS.md` | 3907 | Documentation; review |
| ?? | `docs/engineering/AUTHENTICATION_ARCHITECTURE.md` | 7364 | Documentation; review |
| ?? | `docs/engineering/DISPOSABLE_POSTGIS_TEST_SETUP.md` | 8120 | Documentation; review |
| ?? | `docs/engineering/FARM_HISTORY_SCHEMA_REVIEW.md` | 10316 | Documentation; review |
| ?? | `docs/engineering/GIS_GAP_ANALYSIS.md` | 6786 | Documentation; review |
| ?? | `docs/engineering/IMPLEMENTATION_LOG.md` | 58259 | Documentation; review |
| ?? | `docs/engineering/MARKETPLACE_GAP_ANALYSIS.md` | 5737 | Documentation; review |
| ?? | `docs/engineering/PRODUCTION_READINESS.md` | 4942 | Documentation; review |
| ?? | `docs/engineering/REPOSITORY_AUDIT.md` | 18831 | Documentation; review |
| ?? | `docs/engineering/TESTING_STRATEGY.md` | 21547 | Documentation; review |
| ?? | `frontend/eslint.config.js` | 830 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/components/marketplace/ListingCard.test.tsx` | 3294 | Tests; review |
| ?? | `frontend/src/pages/auth/CheckEmail.tsx` | 1897 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/pages/auth/ForgotPassword.tsx` | 1854 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/pages/auth/ResetPassword.tsx` | 2490 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/pages/auth/VerifyEmail.tsx` | 1632 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/pages/auth/authPages.test.tsx` | 2731 | Tests; review |
| ?? | `frontend/src/pages/dashboard/Dashboards.test.tsx` | 3770 | Tests; review |
| ?? | `frontend/src/pages/maps/FarmMap.test.tsx` | 3102 | Tests; review |
| ?? | `frontend/src/pages/marketplace/CropListings.test.tsx` | 1984 | Tests; review |
| ?? | `frontend/src/pages/marketplace/listingValidation.test.ts` | 1055 | Tests; review |
| ?? | `frontend/src/pages/marketplace/listingValidation.ts` | 649 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/pages/messages/Chat.test.tsx` | 3080 | Tests; review |
| ?? | `frontend/src/pages/notifications/Notifications.test.tsx` | 1935 | Tests; review |
| ?? | `frontend/src/pages/notifications/Notifications.tsx` | 4545 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/pages/profile/AccountSecurity.tsx` | 5179 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/pages/weather/Weather.test.tsx` | 2414 | Tests; review |
| ?? | `frontend/src/pages/weather/Weather.tsx` | 4718 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/routes/ProtectedRoutes.test.tsx` | 1781 | Tests; review |
| ?? | `frontend/src/services/analyticsService.ts` | 363 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/services/api.auth.test.ts` | 2843 | Tests; review |
| ?? | `frontend/src/services/cropService.test.ts` | 1864 | Tests; review |
| ?? | `frontend/src/services/notificationService.ts` | 1256 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/services/weatherService.ts` | 328 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/test/setup.ts` | 165 | Tests; review |
| ?? | `frontend/src/types/analytics.ts` | 448 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/types/notification.ts` | 158 | Legitimate implementation/tooling candidate; review diff |
| ?? | `frontend/src/types/weather.ts` | 666 | Legitimate implementation/tooling candidate; review diff |
| ?? | `ml-services/disease-detection/.gitignore` | 1305 | Owner ML tooling/source/config; preserve |
| ?? | `ml-services/disease-detection/artifacts/.gitkeep` | 0 | ML directory marker |
| ?? | `ml-services/disease-detection/data/metadata/.gitkeep` | 0 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/data/metadata/dataset_registry.json` | 15544 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/data/metadata/plantvillage_attribution.md` | 1865 | Documentation; review |
| ?? | `ml-services/disease-detection/data/metadata/plantvillage_class_mapping.json` | 10103 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/data/metadata/plantvillage_preprocessing_config.json` | 4350 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/data/processed/.gitkeep` | 0 | ML directory marker |
| ?? | `ml-services/disease-detection/data/raw/.gitkeep` | 0 | ML directory marker |
| ?? | `ml-services/disease-detection/experiments/.gitkeep` | 0 | ML directory marker |
| ?? | `ml-services/disease-detection/experiments/README.md` | 1777 | Documentation; review |
| ?? | `ml-services/disease-detection/notebooks/.gitkeep` | 0 | Owner ML notebook; preserve |
| ?? | `ml-services/disease-detection/notebooks/01_plantvillage_data_exploration.ipynb` | 10545920 | Owner ML notebook; preserve |
| ?? | `ml-services/disease-detection/notebooks/02_dataset_preprocessing.ipynb` | 1645097 | Owner ML notebook; preserve |
| ?? | `ml-services/disease-detection/notebooks/03_custom_cnn_baseline.ipynb` | 25782 | Owner ML notebook; preserve |
| ?? | `ml-services/disease-detection/reports/.gitkeep` | 0 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/dataset_provenance.md` | 6370 | Documentation; review |
| ?? | `ml-services/disease-detection/reports/plantvillage_audit_summary.json` | 4021 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_class_distribution.csv` | 3497 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_crop_distribution.csv` | 244 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_dataset_audit.md` | 7318 | Documentation; review |
| ?? | `ml-services/disease-detection/reports/plantvillage_duplicate_group_manifest.csv` | 17110 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_extensions.csv` | 81 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_filename_leaf_group_manifest.csv` | 64294 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_identical_phash_group_manifest.csv` | 5880 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_image_modes.csv` | 56 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_image_quality.csv` | 620 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_integrity_verification.json` | 1510 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_notebook_execution_artifact.json` | 4542 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_perceptual_review_manifest.csv` | 155478 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_preprocessing_report.md` | 5567 | Documentation; review |
| ?? | `ml-services/disease-detection/reports/plantvillage_preprocessing_summary.json` | 36977 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_split_manifest_checksums.json` | 604 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_stage4_integrity_verification.json` | 1563 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_training_class_availability.csv` | 2251 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_training_readiness.json` | 14912 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_training_readiness.md` | 10246 | Documentation; review |
| ?? | `ml-services/disease-detection/reports/plantvillage_unexpected_entries.csv` | 26 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/plantvillage_within_class_similarity_manifest.csv` | 468992 | ML evidence/metadata; review size, rights and privacy |
| ?? | `ml-services/disease-detection/reports/stage3c_run_handoff.md` | 1848 | Documentation; review |
| ?? | `ml-services/disease-detection/requirements.in` | 125 | Owner ML tooling/source/config; preserve |
| ?? | `ml-services/disease-detection/requirements.txt` | 2127 | Owner ML tooling/source/config; preserve |
| ?? | `ml-services/disease-detection/scripts/build_plantvillage_notebook.py` | 25872 | Owner ML tooling/source/config; preserve |
| ?? | `ml-services/disease-detection/scripts/build_plantvillage_training_readiness.py` | 34377 | Owner ML tooling/source/config; preserve |
| ?? | `ml-services/disease-detection/scripts/prepare_plantvillage_splits.py` | 8662 | Owner ML tooling/source/config; preserve |
| ?? | `ml-services/disease-detection/src/.gitkeep` | 0 | ML directory marker |
| ?? | `ml-services/disease-detection/src/cnn_v1.py` | 17247 | Owner ML tooling/source/config; preserve |
| ?? | `ml-services/disease-detection/src/plantvillage_audit.py` | 11960 | Owner ML tooling/source/config; preserve |
| ?? | `ml-services/disease-detection/src/plantvillage_pipeline.py` | 9600 | Owner ML tooling/source/config; preserve |
| ?? | `ml-services/disease-detection/src/training_readiness.py` | 16124 | Owner ML tooling/source/config; preserve |
| ?? | `ml-services/disease-detection/tests/.gitkeep` | 0 | ML directory marker |
| ?? | `ml-services/disease-detection/tests/test_cnn_v1.py` | 4241 | ML test |
| ?? | `ml-services/disease-detection/tests/test_plantvillage_audit.py` | 3792 | ML test |
| ?? | `ml-services/disease-detection/tests/test_plantvillage_pipeline.py` | 5246 | ML test |
| ?? | `ml-services/disease-detection/tests/test_training_readiness.py` | 5092 | ML test |

**Inventory count:** 256 pre-audit paths. The new audit is the only additional path.
