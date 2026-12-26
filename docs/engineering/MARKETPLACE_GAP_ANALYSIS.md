# Marketplace workflow gap analysis

**Status: in progress.** This is an API-backed listing and messaging marketplace. It is not an order, reservation, payment, or escrow system.

## Audited implementation

- `CropListing` has farmer/category ownership, title/description, positive price and quantity, unit, one image URL, status (`draft`, `active`, `sold`, `archived`), timestamps, and a full-text index on title/description. There are no quality/grade, multiple-image, favorite, order, purchase-request, or audit models.
- Listing schemas validate positive numeric values and text lengths; listing image input is constrained to the server upload path. Update payloads now reject explicit null for non-nullable fields and normalize title/unit text.
- `/api/v1/crops/listings` always filters to active records and supports search/category/state/district/price/quantity ranges, stable chosen-field sorting, page pagination, and eager-loaded category/farmer summaries. `/mine` supports owner-scoped status/search pagination. Detail returns active listings to the marketplace and limits non-active details to the owning farmer.
- Farmers can create drafts or publish on creation, update their own editable listings, adjust price/quantity, publish, mark sold/archive, and reactivate archived listings. The enforced state subset is draft → active; active → sold or archived; archived → active; sold is terminal and immutable. Hard deletion now returns HTTP 409 until roadmap-required soft deletion and retention are designed. The owner approved this documented subset and deferred deletion.
- Image upload accepts bounded JPEG/PNG/WEBP, checks MIME and decoded format/dimensions, strips metadata through re-encoding, uses randomized filenames, and atomically publishes a temporary file. Listing writes require an existing confined upload file before storing its reference. Image references can be replaced or cleared; failed listing writes do not change the stored database reference. Uploaded files are not removed, so failed create/update operations or replacements may leave unassociated files. Cleanup is deliberately deferred until the owner approves retention behavior; existing uploads are preserved.
- Buyers can browse and open active details, contact the farmer through the existing listing-linked message thread, and see available price/quantity. Saved/favorite listings and purchase activity have no supporting API.
- Current UI exposes search, category, state, district, price and quantity filters; sort/page; detail/contact; and owner edit/publish/sold/archive/reactivate controls. Sold listings have no edit control. Deletion controls are removed while server deletion is blocked. Listing quality filters are unavailable because no quality data contract exists.

## Remaining workflow gaps

| Workflow | State | Gap / dependency |
| --- | --- | --- |
| Farmer create and save draft | Implemented | Needs form tests and browser review. |
| Farmer publish and manage status | Implemented for current states | Owner-approved subset is enforced; additional pending-verification, negotiation, reservation, and completion states require later workflow decisions. |
| Farmer edit, price/quantity update | Implemented | Requires API/database workflow verification on disposable PostGIS. |
| Farmer image upload/manage | Single image supported; replacement references work | Existing files are retained. Safe orphan cleanup/replacement retention requires explicit owner policy and is not implemented. Multi-image gallery needs a data contract. |
| Buyer browse/search/filter/sort/page | Implemented for available fields | Quality/grade filtering needs a farmer-provided data contract. Database-backed filters and pagination require the currently unavailable disposable test-process gates to be restored and retested. |
| Buyer detail/contact | Implemented for active listings | Depends on messaging API; no delivery/response SLA or inquiry inbox summary. |
| Buyer favorites/saved listings | Not implemented | Requires persistence, buyer ownership API, and retention decision. |
| Purchase requests/orders/activity | Not implemented | Domain and API design below; no code or schema added. |

## Purchase request and order design required before implementation

These are design questions, not defaults to assume:

- Decide whether a buyer creates an inquiry or a binding purchase request and what quantity/price is proposed.
- Define status transitions and actors (for example, draft/submitted/accepted/rejected/cancelled/fulfilled), expiry, cancellation rights, and dispute handling.
- Define inventory semantics: whether a request reserves quantity, how concurrent requests prevent oversell, whether partial quantities are allowed, and when a listing can be marked sold.
- Decide if price is locked at request time or may be negotiated; define any counter-offer history.
- Define farmer/buyer activity views, unread/notification behavior, authorization and data retention.
- Keep payment, escrow, fee/tax, and settlement integrations out of scope until separately approved.

Candidate API contract to refine after decisions: buyer-owned `POST /purchase-requests` referencing `listing_id`, requested quantity, and optional message; buyer/farmer scoped list/detail; explicit action endpoints for each approved transition; idempotency/concurrency behavior; immutable price/quantity snapshots; audit events. No migration or endpoint is implemented from this sketch.

See [`MANUAL_ACTIONS.md`](../../MANUAL_ACTIONS.md) for pending policy decisions. Marketplace is not complete until ownership, status rules, image retention, and buyer-to-farmer journeys are verified, and the purchase-request scope is resolved or formally deferred.
