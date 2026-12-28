# Phase 7B — What the report-store boundary would need for Phase 7C

**Nothing in this document is implemented.** Phase 7B adds no persistence of any kind. This
records what a future local-persistence implementation behind `ReportStore` would have to
satisfy, so that the boundary can be reviewed now rather than discovered later.

`app/report_store.py` defines `ReportStore` as a Protocol — `save`, `load`, `list`, `contains`, `current`,
`delete`, `clear`, the display-pointer operations and `invalidate_stale_pointers` — with
`SessionReportStore` as its only implementation. A second implementation would sit beside
it; the controller and the interface would not change.

## Explicit opt-in saving

Saving must be a deliberate act, never a side effect of generating. The default must stay
what it is today: a report lives in the session's memory and nothing is written. A saved
investigation is the researcher's decision about one report, made after they have read it,
and it has to be visibly reversible.

This is a different capability from saving a literature index, which already exists and is
controlled by the `save` setting. The two must not be conflated in the interface or in the
settings: one adds abstracts to a retrieval index, the other keeps a research report.

## Report versioning

A stored report needs its own schema version, independent of `ResearchReport.schema_version`,
because the envelope around the report — pointers, digests, failure records, serving
metadata — can change without the report schema changing. A reader must refuse a record
whose envelope version it does not understand rather than interpret it partially.

## Prediction identity

A stored report must keep the `cache_digest()` of the verified artifact it was made for,
exactly as `StoredReport.digest` does now, and a loader must re-verify the artifact and
compare before the report may be shown as current. A report whose artifact is missing or
whose digest no longer matches is readable as history and must never be presented under the
current prediction's banner. This is the one property most easily lost by a persistence
layer, because a database row outlives the artifact it describes.

## Privacy

Saved reports are the researcher's own and must not become shared. The distinction Phase 7B
preserves — a private session store next to a restricted, process-wide shared cache — has to
survive: a stored report must never feed the shared cache, and a shared-cache entry must
never be written to disk as if it were someone's saved investigation. Anything on disk needs
a plain answer to where it is, who can read it, and how to delete it.

## Credential exclusion

No credential may reach storage. `ResearchRequest` and `ResearchResult` hold none today, and
`StoredReport` holds a report, a digest, a serving record and a failure record whose message
is already redacted and scrubbed. A persistence implementation must keep that true at the
write boundary and not rely on callers: a stored record should be rejected if it carries
anything other than those fields. The existing credential tests
(`tests/test_phase7b_app.py`, `tests/test_research_controller.py`, `tests/test_personal_key.py`)
would need equivalents that read the stored bytes back.

## Corruption handling

A truncated, unparsable or partially written record must fail closed: the report is not
shown, the failure is reported plainly, and the rest of the store stays usable. A write must
not be able to leave the store in a state where the pointer names a record that does not
parse. The existing refusal-to-substitute behaviour for unverifiable predictions is the model
to follow.

## Migration

An envelope version bump needs a forward path that is explicit and inspectable, and no
silent rewriting of records in place. Unmigrated records stay readable or are declined; they
are never guessed at. A migration must be a separate, reviewable step, not something that
happens on first launch.

## Deletion

Deletion has to be complete and discoverable: `delete(key)` already removes the report, its
digest, its serving record, its failure record and any pointer aimed at it, and a stored
implementation must remove the bytes too, not just an index entry. There also needs to be a
way to delete everything. Note the asymmetry Phase 7B inherited and did not change:
`clear()` leaves failure records behind, because the application's own button always has.
Phase 7C should resolve that rather than carry it into a file format.

## Abstract retention and redistribution restrictions

A report quotes verified excerpts from publication abstracts. Keeping those on disk is
retention, and sharing a stored report is redistribution. Europe PMC's terms and the
licences of individual records govern both, and they differ per record. Before any report is
written to disk, the per-record licence has to be recorded with it, and any export or
sharing path has to honour it. Nothing in the current architecture does this, because
nothing is stored.

## What stays out of Phase 7C's way

The boundary is deliberately small and the controller depends on no implementation detail:
it holds a `ReportStore`, calls those methods, and never asks where a record lives. Adding a
second implementation requires no change to `app/controller.py` and no change to the
interface beyond whatever opt-in control is added.


## What the independent-store test settled

The open question this page used to leave for Phase 7C — whether the declared contract is
actually sufficient to run the controller — is now answered. `DictReportStore` in
`tests/test_report_store.py` implements the Protocol and nothing else: it does not subclass
`SessionReportStore`, does not hold one, and obtains nothing by delegation. The real
controller is driven through it for generation, provider failure, a cache hit, replacement,
pointer updates, stale pointer invalidation, deletion and clearing, and each test asserts
the controller reached only declared methods. A persistent store satisfying these eleven
methods needs no controller change. See `review-corrections.md`, finding 3.

## What the second review round added

Two things a persistent store will inherit, both settled here rather than left open:

- **Identity is derived, never supplied, and it now includes the model actually
  requested.** A Phase 7C store keyed on `ResearchRequest.key` and
  `limits.CacheIdentity` cannot be given a report about one prediction, or from one model,
  under another's identity — `serve_cached` and `run` both derive the identity from the
  controller's own verified selection and configured model.
- **A request is validated once, by one contract.** `check_request` is the only place a
  request is judged, and a request it refuses carries no key, so a persistent store can
  treat any keyed request it is handed as already valid. A conversational Phase 7C front
  end that builds requests itself goes through `build_request` like any other caller.

Still unauthorized and still absent: SQLite, any disk-backed store, filesystem persistence
and conversational research.
