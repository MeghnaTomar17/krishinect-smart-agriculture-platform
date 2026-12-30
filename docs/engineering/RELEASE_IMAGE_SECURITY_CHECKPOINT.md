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

## Second scan — verified 30 December 2026 IST

[Security run 52702781329](https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform/actions/runs/52702781329) built and scanned source revision `f9a1946d65f597383cccced7f490029dd72347f8` successfully; only the final strict vulnerability gate failed. The downloaded artifact SHA-256 matched GitHub: `f0e4650c4ca25826ec6289be66e6fbd99e9f4be31f2043f89a0f8b72f5241da9`. All four internal checksums passed. No exclusions. Base digests identical to the first scan.

| Image / category | Before HIGH / CRITICAL | After HIGH / CRITICAL |
| --- | ---: | ---: |
| Backend Python | 25 / 6 | 0 / 0 |
| Backend Debian | 69 / 0 | 69 / 0 |
| Web Alpine | 9 / 0 | 0 / 0 |
| Total | 103 / 6 | 69 / 0 |

All 69 residual occurrences match the first scan exactly by CVE, binary package, installed version and status. They represent 21 distinct CVEs, 68 affected occurrences and one fix-deferred occurrence, all with empty FixedVersion. Scanned backend image ID `sha256:59ac5d2006daace7f613680e1ba638a41fb4ddb6f03352c79bdcae29bacd3c10`; web image ID `sha256:7b893f03cc57856b3627afae9413533af11bd56a278646ace68af141fe958345`. These are image IDs from the hosted runner, not registry digests or retrievable image archives. The candidate's functional CI must be verified separately. The findings below are preliminary runtime-applicability review, not accepted exceptions.

| Source family | Occurrences | CVEs (prefix CVE-) | Applicability requiring verification |
| --- | ---: | --- | --- |
| util-linux | 36 | 2026-76642, 2026-78408, 2026-78409, 2026-78410 | Privileged mount/namespace helpers; no such invocation in backend code. Verify no capability, privileged container, host mount or operator path. |
| krb5 | 12 | 2026-137717, 2026-144713, 2026-144715 | KDC/server or cross-realm principal operations; no Kerberos authentication in application. Verify no server or configured realm, including database authentication. |
| sqlite3 | 6 | 2026-119373, 2026-119374, 2026-119379, 2026-119586, 2026-154739, 2026-154740 | FTS5, session changeset and recovery paths; operational database is PostgreSQL. Verify no runtime accepts SQLite files, runs SQLite recovery or exposes SQLite SQL. |
| curl | 4 | 2026-12064, 2026-8458 | Actual OGD transport uses fixed HTTPS URL and protocol allowlist with one request per process; no SFTP or Negotiate authentication. Confirm provider and startup configuration. |
| ncurses | 4 | 2025-69720 | infocmp CLI; verify no exposed terminal tooling or invocation on untrusted input. |
| glibc | 2 | 2026-146838 | CP1255/CP1258 conversion; verify runtime locale and conversion paths. Shared libc remains present, so do not assume non-applicability from non-root alone. |
| systemd | 2 | 2026-16742 | homed-specific account management; verify container does not run systemd-homed. |
| acl | 1 | 2026-54369 | Privileged pathname ACL operations; verify no user-directed privileged ACL operation. |
| dpkg | 1 | 2026-91094 | Unpacking crafted source packages; build uses distribution packages only, verify no runtime package-install path. |
| perl | 1 | 2026-9538 | Archive::Tar parsing; verify no runtime Perl tar processing. |

Debian tracker spot checks confirm that the installed trixie versions of [glibc](https://security-tracker.debian.org/tracker/CVE-2026-146838), [sqlite3](https://security-tracker.debian.org/tracker/CVE-2026-154739), [ncurses](https://security-tracker.debian.org/tracker/CVE-2025-69720), [krb5](https://security-tracker.debian.org/tracker/CVE-2026-137717), [acl](https://security-tracker.debian.org/tracker/CVE-2026-54369) and [util-linux](https://security-tracker.debian.org/tracker/source-package/util-linux) remain affected by the referenced findings. Some are deferred by the distribution, some have fixes in other release branches, and some lack upstream distribution fixes. None of these observations establishes a safe or fully patched alternative image.

Next: no repeat of the unchanged image scan and no experimental distribution switch merely to reduce a count. Review each of the 21 specific CVEs against actual immutable runtime image and production configuration, including non-root UID 10001 and existing no-new-privileges; require capability restrictions and private ingress, inspect reachability, and obtain explicit owner approval of any narrowly scoped, time-limited residual-risk decisions. Current strict gate remains failed; do not represent it as passed. No production opening or risk exception implemented. Private infrastructure preparation may proceed independently under existing approvals.

## Residual review and private deployment preparation

Verified [functional CI run 52698026174](https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform/actions/runs/52698026174) completed successfully for `f9a1946`: enforced inventory 320 security, 104 integration, 164 frontend (588 distinct), lint/build and source-only image-build gates. No tests were rerun locally merely to duplicate that evidence.

- `infrastructure/production/residual-security-review.json` records exactly 69 CVE/package/version/status occurrences and each of the 21 CVE applicability rationales. Conditional non-applicability candidates: 67 occurrences; additional glibc review: 2; approved: **0**. This is a draft, not a suppression file. Proposed expiry 30 January 2027 IST, subject to owner review. Debian tracker spot checks and saved scanner records are the evidence; several individual tracker pages could not be retrieved, so no claim of independently verifying every current fix status.
- Production backend Compose contract now explicitly uses UID/GID 10001, no privileged mode, all capabilities dropped, existing no-new-privileges, a read-only root filesystem, 256 MiB restricted writable temporary storage, and C.UTF-8 locale. The existing uploads volume, network boundary, application contracts and ML restrictions are preserved. YAML and actual non-starting Compose config validation with synthetic settings passed (no real configuration, no engine startup). Runtime uploads, provider configuration, actual DB authentication and ingress remain to be checked.
- `scripts/verify_release_runtime.py` verifies scan hashes, source/image identities, exact residual tuple changes, installed package versions and a network-disabled probe of the scanned backend image. Six targeted evidence/guard checks passed: original evidence, tamper rejection, new package version detection, conflicting version rejection, wrong image refusal and isolated invocation (last two mocked). Python syntax, workflow YAML and Compose contract checks passed. Actual Linux runtime probe has not yet run because the previous job retained only reports, not images.
- Next single owner-dispatched security workflow runs the probe against the newly scanned image, retains its evidence and optionally saves the exact two source-only image archives for review. Archive storage is opt-in (GitHub repository artifact access, not a private access guarantee), only with zero critical/new findings and successful runtime probe. No registry push, credentials, ML artifacts or deployment. One-day retention. The strict HIGH/CRITICAL gate remains unchanged and may still fail; the new evidence must be reviewed before seeking exact, time-limited exceptions. Do not rebuild those images for deployment if the matching archives have been retained.
- Private Azure preparation may proceed without opening public ingress; use a separately approved production DB target, backup/restore, identity, HTTPS and provider checks. No approval to deploy has been given.
