# Release image security checkpoint

30 December 2026 IST. Public deployment is not approved by this checkpoint.

## Verified baseline

- Build-only release CI run 52582471921, source revision `63edc906a167b45804ab3e5dfac079510eb131d1`: 317 backend security, 104 disposable integration and 164 frontend tests passed (585 distinct), with successful lint, build and source-only image build.
- [Security run 52695498126](https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform/actions/runs/52695498126) used Trivy 0.77.0 and resolved Linux/amd64 base digests at the same application revision. Both images built, scan completed, reports uploaded, strict gate failed.
- Original artifact ZIP verified against GitHub SHA-256: `f960f4f8a57f79df6164167a95687fa2394ac0fc211f3c8112fc8f771bc5b2e0`. All four internal SHA256SUMS entries verified. Counts are occurrences in scanned images, not distinct CVE IDs.

| Target | HIGH | CRITICAL | Fixed-version evidence in report |
| --- | ---: | ---: | --- |
| Backend Debian packages | 69 | 0 | No fixed version listed for any of the 69 |
| Backend Pillow 12.3.0 | 24 | 5 | 13.0.0 |
| Backend python-jose 3.5.0 | 0 | 1 | None listed |
| Backend ecdsa 0.19.2 | 1 | 0 | None listed |
| Web Alpine BusyBox family | 9 | 0 | Revisions r32, r33, r35 depending on finding |
| Total | 103 | 6 | |

## Remediation candidate (not yet runtime-qualified)

- Pin published Pillow 13.0.0 in the release constraints; restrict image decoder entry points to their existing accepted formats before parsing. No changes to model artifacts.
- Replace python-jose with published PyJWT 2.15.1 with cryptography support. Preserve HS256 access-token wire format, required claims, fixed issuer/audience, Google RS256 trusted JWK selection, existing iat/nonce/account checks and explicit OIDC at_hash validation. Keep bcrypt and session lifecycle unchanged. Three new focused tests raise expected hosted security inventory to 320 (588 total including unchanged integration and frontend suites).
- Update installed Debian and Alpine packages in production builds from their own signed repositories; the scanner did not report fixed Debian versions, so residual findings are expected to require review rather than assuming upgrades resolve them.
- Security workflow now requires the full current main SHA of the CI-verified candidate at manual dispatch and checks it against the workflow checkout. Resolved base digests, unfiltered vulnerability report, checksum verification and strict zero HIGH/CRITICAL gate remain in place. This is a two-image source-only scan, not acceptance of PostgreSQL or any ML image.

Release dependencies confirmed published on [PyPI (PyJWT)](https://pypi.org/project/PyJWT/2.15.1/) and [PyPI (Pillow)](https://pypi.org/project/pillow/13.0.0/); [PyJWT OIDC documentation](https://pyjwt.readthedocs.io/en/latest/usage.html) describes explicit access-token hash verification. Managed network restrictions prevent fetching new wheels here; source syntax and whitespace validation do not constitute a passing runtime suite. No database access, ML artifact changes, Git write or deployment performed.

## Next acceptance

1. Review and commit only the scoped remediation files. Run hosted release CI on the new main revision; all four jobs must pass before scanning.
2. Dispatch the security workflow using that exact full SHA. Preserve both JSON scan reports, provenance, summary and checksums even if the gate fails.
3. Review residual findings against actual package versions, fixed-version availability and deployment reachability. Do not disable scanner checks or treat an absent fixed version as a safe finding. A residual-risk decision, if required, is separate and owner-approved.
4. Complete image-specific production security and infrastructure gates before public deployment. M06 forecasting remains unavailable; artifact usage restrictions stay in effect.
