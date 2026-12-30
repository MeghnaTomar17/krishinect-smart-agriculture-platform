# KrishiNect — public release record

**30 December 2026 (IST)** · [Live application](https://krishinect.meghnatomar.live)

The owner confirmed consolidated live end-to-end acceptance: "everything checked and e2e testing succeeded." This is owner-reported acceptance, not an independently recorded per-case browser transcript. No additional browser run, training or holdout evaluation was performed for this closure.

## Deployment evidence

- Application source: `4143b4c08fdd032bac71591e48b5bafaa523f30d`; successful build/test CI run `52698026174` (588 distinct tests at `f9a1946`); exact transferred release archive from run `52711274148`.
- Backend OCI manifest: `sha256:5316e3fb66d66c058cb4abf10e2390a6b7d12b413fbea411972113763d2002f1`; web OCI manifest: `sha256:113d540185786d712f6a2b5cd2681f007dc6eb68227b8d4aaf91617bf6c13790`. Archive and 54 OCI blobs verified on Azure.
- Eight application containers plus isolated database; separate KrishiNect virtual host/certificate on shared Converra ingress. Backend and six intelligence services reported healthy; public HTTPS Google OAuth status enabled. Existing Converra infrastructure was retained.
- PostgreSQL 18.7 / PostGIS 3.7, revision `014_google_oidc`, 35 public tables. Restricted application role; no public database port. Initial backup checksum `b927647e8ad7e72eacfe59285ba621af747aa0e4fe9471b6632a9d346bd4a631`; restore rehearsal not independently evidenced.
- Initial production publication: 16,200 official observations dated 28 December and 14,141 dated 29 December, 30,341 exact total, zero legacy observations, 283 commodity categories, three pilot market coordinates, 35 approved knowledge documents and 55 chunks. No disposable accounts, tokens or live-sync events copied.
- First production timer started at 20:00 IST and completed at 20:05:35 IST on 30 December; India API status succeeded, failure_message null, systemd exit 0. Owner observed updated live records. Exact post-sync total was not read back; launch statistics are dated baseline evidence, not a live count. No repeat synchronization required.

## Intelligence serving

| Service | Evidence |
| --- | --- |
| M01 / M02 | Shared pinned runtime; individual inference acceptance passed |
| M03 | Model startup parity, 38 classes, CNN inference, Grad-CAM and invalid-input rejection passed |
| M04 | 12/12 parity references after patch, maximum discrepancy 1.4210854715202004e-14, unsupported future-year rejection |
| M05 | Production gateway connectivity passed; deterministic next-day moisture reference |
| M06 | 50 historical series, historical retrieval passed; all predictive horizons intentionally unavailable (503), unchanged V2.1 research |

All six production gateway connections passed. No research artifacts were retrained or replaced. Public M06 scope is historical-only; predictive qualification remains failed, and no future-price forecast is enabled.

## Maintenance and release scope

The owner authorized public operation. This is not a claim of third-party source-rights clearance. Preserve source-specific credit and privacy notices, keep raw datasets and model files private, and track unresolved hosted-use permissions in the existing module attribution reviews. The prepared public attribution notice is documented in the security checkpoint; its deployed bytes were not independently read back in this closure.

Security remediation cleared identified fixable Python findings. Strict image screening was not a clean pass: residual HIGH findings remained (69 in the backend and M01/M02/M03 runtime families; 53 in patched M04; zero CRITICAL in those verified scans). Runtime filesystem scans were used for ML images when layer scanning failed with an invalid tar header; this limitation is recorded, not represented as a clean layer scan. See [release image security checkpoint](RELEASE_IMAGE_SECURITY_CHECKPOINT.md) for exact baseline identities and owner-approved residual risks. The documented time-bounded approval expires **30 January 2027, 00:00 IST**; review and patch or renew approval before expiry. The manual TLS certificate expires **30 March 2027** and needs renewal configuration or timely manual renewal.

Keep the single daily 20:00 IST scheduler, private service networking, provider-specific cooldowns, database backups and independent Converra deployment intact. The scheduler invokes a subset Compose configuration; its orphan warning is expected and must not trigger removal of the inference services. Verify future backup recovery and retain audited operational evidence.

Scope: non-commercial student portfolio application, not a claim of enterprise certification, unrestricted artifact redistribution or agronomic guarantees.
