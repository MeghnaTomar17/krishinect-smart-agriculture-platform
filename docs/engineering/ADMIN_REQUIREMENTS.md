# Admin module requirements and release gates

## Current boundary

`RequireAdmin` remains the server-side authorization boundary. The application now has admin overview, user, listing moderation, report, audit, market-data, category and knowledge-source routes plus an admin UI. Knowledge source create/replace and remove operations require reasons and are audited. This document describes remaining administration work; the presence of routes or UI does not by itself establish database or browser acceptance.

## Required capabilities

| Area | Requirements to resolve and implement |
| --- | --- |
| Admin dashboard | Operational counts, queues requiring action, recent actions, and clear empty/error/loading states. Counts must come from authorized APIs and define their time window. |
| User management | Search/filter, inspect role and account status, view relevant activity, suspend/reactivate, and handle self-suspension and last-admin protections. |
| Listing moderation | Queue and detail review, approve/reject/hide/restore, reason capture, owner notification, and an appeal path. Define which states are reversible. |
| Reports and complaints | Submitter and subject context, evidence handling, assignment/status, resolution notes, escalation, and retention/access rules. |
| Category management | Controlled create/edit/archive, stable identifiers, ordering, and behavior for categories already referenced by listings. |
| Market-data management | Source/provenance, import validation, duplicate handling, correction/retraction, freshness, and licensing visibility. |
| Notification announcements | Audience selection, preview, scheduling, idempotency, delivery status, cancellation, and rate/abuse limits. |
| Audit logs | Actor, action, target, timestamp, before/after or minimal change summary, request correlation, append-only retention, and access controls. Secrets and unnecessary personal data must not be logged. |

## Authorization and safety requirements

- Enforce admin role and active-account status on every server endpoint; client route hiding is not authorization.
- Apply deny-by-default permissions and test farmer/buyer/unauthenticated access to each operation.
- Require explicit reasons for sensitive actions and make mutation operations idempotent where retries are possible.
- Audit sensitive reads and all writes, with a defined retention and export policy.
- Protect the final active administrator and separate announcement composition from dispatch if approval is required.
- Do not expose a route until API tests verify authorization, account suspension, error behavior, and audit persistence.

## Decisions needed before domain implementation

- Suspension grounds, notice, appeal, reinstatement, and whether suspended accounts can export data.
- Moderation policy, rejection reasons, appeals, and report evidence retention.
- Who may manage categories and market data, plus source licensing and correction policy.
- Announcement approval workflow, audience eligibility, and delivery channels.
- Audit retention, visibility, export, and privacy minimization.
- Definition and privacy policy for dashboard metrics.

The current knowledge workflow has an explicit operator confirmation for source permission and accuracy, category, and source verification date. Remaining admin gaps include wider audit policy/retention, announcement workflow, report evidence and appeals, and full browser verification. Do not treat admin capability as evidence that a source is accurate or that a government application is available.
