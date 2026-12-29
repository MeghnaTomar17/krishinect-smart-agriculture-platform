# M06 V2.1 final evaluation and research closure — 28 December 2026 IST

**Source qualification PASS (Q1/Q2/Q3); evaluation COMPLETE; release qualification FAIL (0/3 horizons).** R04/G3 remain open. The owner ran source qualification and the separately authorized one-shot evaluation in ordinary local PowerShell. The managed telemetry rejection was not attributed or bypassed by the agent. No repeat scoring, training or threshold changes.

## Source and eligibility

Full-year original Kaggle v134 and pinned HF mirror reconciliation for the frozen 250-series cohort: 30,945 records each, 30,941 exact pairs, four directional zero-bound-to-null pairs, zero unexplained records, zero conflicting/duplicate excess or mismatching series. Modal prices identical. National source parity is not claimed. 209 series had 2025 records, 5,875 eligible series-weeks; all 43,140 historical split rows reconstructed. Original and mirror provisional V1 membership hashes equal the frozen expected hash df07cd8e257ed93a145e9516c438e077d350ce97d473cd6d4048cfa3d7d0d340. Q1 detail and Q2 no longer blocked. No predictions or performance metrics were produced during source qualification.

| Horizon | Eligible origins | Calendar origins | Supported series | Unsupported series |
|---|---:|---:|---:|---:|
| 7 days | 3967 | 12750 | 189 | 61 |
| 14 days | 3788 | 12500 | 185 | 65 |
| 28 days | 3506 | 12000 | 160 | 90 |

## Frozen model and one-shot evaluation

Owner's 2022–24 V2.1 run completed 72/72 fits, 18 model artifacts, 216 parity references, 161 manifest payloads (previously independently verified). All three validation winners were last_observed. 2025 was previously examined for source/membership diagnostics, not used for model or threshold selection. The first evaluation invocation failed before STARTED.json at missing parent directory creation; owner created only the parent and completed the one-shot evaluation. The 2025 holdout is now consumed.

| Horizon | n | MAE INR/quintal | RMSE INR/quintal | MASE | Bias INR/quintal | WAPE | sMAPE | Qualified |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 7d | 3967 | 60.502836 | 105.036506 | 1.417617 | 7.044555 | 2.0860% | 2.0753% | No |
| 14d | 3788 | 74.366288 | 125.447526 | 1.791212 | 13.116156 | 2.5714% | 2.5541% | No |
| 28d | 3506 | 95.614732 | 157.519190 | 2.425233 | 23.817099 | 3.3349% | 3.3206% | No |

Every horizon passed positivity and MAE/RMSE no worse than both benchmarks, but failed MASE <= 1 using the frozen adjacent-week training scale. Seasonal-naive MAE 212.537308 / 206.564546 / 192.790431 respectively. Persisted forecasts equal last_observed. No trained challenger selected; no prediction interval. Snapshot count 0; forecast-v2.json correctly absent. Do not report this as a qualified forecast or reinterpret the MASE denominator after seeing the holdout.

Independent post-run verification: 8/8 final COMPLETE payloads, holdout manifest and both bound files, 11,261 saved prediction identities against the frozen split, and all six reported metrics per horizon recomputed from saved predictions (absolute tolerance 1e-9). Stored predictions equal persistence; no new inference. The original owner workspaces are unchanged.

## Manifest lineage and local archive

Immutable V2.1 package hash: 123eecaef4b07aa22b36ec2e3f498233f6801acf4bec2f714df3ab7faa08467a.
- Qualification summary: 7201cb1c4060ad6b0b441624e79c7debcd6cc7cb81f8ef23860966f038355110
- Per-series reconciliation: 3a3314aab2298a387537042b3f7c02a4f1e4d0e1b94f7cad30bc7dd97b9e803f
- Per-series eligibility: 9a827cdd3e4af1d98c203ba542eb5601d158f241eb43084ca4ebf36bb1f3aed8
- Qualification workspace manifest: 81ac8070a96fc264ffc6383f2b3b8714d5bf619d948977c77389df0338c0ba96
- Selection COMPLETE: 034b8fd25f88e73ea5154ccedeb17a9a73bf99e0af989c448ef6f1a44c556d84
- Selection JSON: 1cd3a51f624e4ff3929efa74a0439706208e3a807ece72babc4dae9903b13564
- Holdout manifest: a4cce517216e46d6a2cd51dfb2a3a8c1294c1d6a9c3187e681d817ab97e6a91b
- Final COMPLETE: 076e6f6fbc7ba4f7ec9cac957edb1df41c19c2ff6ad113122c345ff39d8edfb3
- Final evaluation JSON: 2bd06774f47ab6db27348c8980fed8447e0e4e58bb906ceeaf88375eaff1b495
- Evaluator: 69363303fda3e0359eff43ea290445fc65ed271da3e8de3fad070adce5604cc7

Local archive: `ml-services/price-forecasting/experiments/v2.1-research-archive/` (210 files, 126,954,180 bytes, Git-ignored). Copies verified on both sides before/after transfer: manifest-bound package (29), run (161), final (8), holdout (2), their manifests and qualification evidence, audit and evaluator scripts. It is evidence preservation, not a runnable replacement for the exact owner workspaces; raw inputs and other original execution logs remain in place. Do not stage any archive, dataset, model binary, row-level prediction or raw source. The following external workspaces remain authoritative backups:
- D:/workspace/krishinect-m06-expanded-v2-ready-v2.1
- D:/workspace/krishinect-m06-expanded-v2.1-source-qualification-v1
- D:/workspace/krishinect-m06-expanded-v2.1-local-cpu-v1
- D:/workspace/krishinect-m06-expanded-v2.1-final-evaluation-v1

Canonical repo src/expanded_data.py now matches the corrected V2.1 implementation (SHA 455a33d46e4631df3736634407b28468be4cf1407524404563467fc51aac00e7), and tests/test_constant_rolling_std.py matches its synthetic tests (8/8 passed in 1.70s). Old repository prepared V2 data is archival and not compatible with the corrected code's manifest by design; use the frozen V2.1 workspace, never relax or regenerate historical evidence. No original V1 or V2 package overwritten.

## Serving and remaining acceptance

Actual-artifact in-process FastAPI verification passed: liveness 200, forecast readiness 503, metadata unavailable/history available, 50 historical series with zero forecast support, history 200, valid forecast request 503, invalid horizon 422. Existing Starlette TestClient deprecation warning remains. No new live socket/browser verification in this checkpoint. Earlier targeted 20 service/23 gateway/4 frontend tests remain historical evidence, not rerun or added to the new 8 tests. Historical mode requires private research flag; no final snapshot or forecast pins may be set. Public/commercial rights and direct government-record parity remain unresolved. Existing M01–M05 and platform code untouched. No database work or Git writes.

Next: review historical-only UI and gateway behavior in owner-side consolidated browser acceptance; do not present a forecast. For a future M06 predictive release, pre-register a defensible new experiment with a genuinely independent evaluation period after 2025 and appropriately qualified source rights/units. Obtain approval before V3, no retrospective tuning or re-evaluating 2025. R04/G3 and all six mandatory modules remain in scope.
