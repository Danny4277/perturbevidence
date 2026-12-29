# Phase 7B — Remaining limitations

**Phase 7B does not deliver persistence, and it does not deliver conversational research.**
It is an engineering refactor: the orchestration and the report management moved behind two
modules so that those capabilities become possible to build and review. Nothing a researcher
can do changed.

## Reports are still lost

A session's reports live in that session's memory. They are lost when:

- the browser session ends, or the visitor opens the application in a new session;
- the hosting process restarts, redeploys or sleeps;
- the visitor clicks "Clear generated reports".

A new session recovers nothing from a previous one, by design and by test. The
process-wide shared report cache survives a session but not a restart, is restricted to the
predefined suggested questions with the approved settings on the shared key, and is not a
record of anyone's work.

This is unchanged from before Phase 7B. What changed is that the loss is now contained
behind one interface rather than spread through the script.

## There is no conversational research

There is one question and one report. No follow-up turn, no conversation history, no
reference to a previous answer. The prompt is unchanged (`research-report-v2`), and so are
the retrieval, ranking and validation.

## Carried forward, recorded rather than changed

- **"Clear generated reports" does not clear failure records.** The button empties
  `reports`, `current`, `report_digest` and `served`, and leaves `failures`. Nothing can
  show a failure record once the pointer to its report is gone, so this is invisible rather
  than wrong, but it is an inconsistency in the store's contract. Pinned by
  `tests/test_report_store.py::test_clearing_keeps_failure_records_as_the_application_always_has`
  and by the characterization test of the button itself. Phase 7C should resolve it.
- **`ReportStore.delete` has no interface path.** It exists because a partial delete would
  be the wrong contract to hand a persistence implementation. It is tested, and unused by
  the application.
- **The application's own question-length check is unreachable through the form.** Streamlit
  clamps the question box to `max_chars` on the server, so the check is a backstop for a
  request built another way. It is now exercised directly in the controller tests. No change
  was made.
- **The interface disables Generate whenever generation is blocked**, so the server-side
  refusals behind it cannot be reached through a browser. They are reached directly in the
  controller tests. This is defence in depth, not a defect, but it means the AppTest suite
  can only assert the widget state for those cases.

## Deferred, and still not authorized

Phase 6D.3A, the CellGemma inference experiments, Phase 6D.2B, and the roadmap's engineering
items E2, E3, E4A and E7 remain out of scope. Phase 7B implemented E1 only.

## What was deliberately not done

No SQLite or other persistent store. No prompt changes. No researcher accounts. No
literature-only mode. No new scientific experiments, inference, decoder execution, Gemini
requests, Europe PMC requests, model discovery or downloads. No accelerator execution, no
billing change, no external correspondence. No new runtime dependency: the refactor needed
none. Total external expenditure for Phase 7B: $0.


## Added after independent review

- **`__contains__` is not part of the contract.** It survives on `SessionReportStore` as a
  spelling of the declared `contains` for `in`. No consumer uses it, and a future store
  need not provide it.
- **The controller's request validation refuses rather than repairs.** An invalid mode,
  question or settings combination is refused with a message, never silently corrected and
  never fallen back to the shared provider. The interface cannot produce any of them, so in
  practice these are programming errors; they are refused so they cannot become quiet ones.
- **Credential sanitization is a replacement of known values, not a pattern.** A credential
  this process does not hold cannot be scrubbed from a provider error. That is the
  deliberate trade: a pattern-based scrubber could corrupt an identifier, a digest or
  legitimate scientific content.

## Added after the second review round

- **A diagnostic that was already truncated upstream is dropped, not repaired.**
  `ApiFailure.detail` reaches the application already redacted and bounded, so a credential
  cut at that bound leaves a fragment no replacement of the whole value can match. Where
  `access.truncated_upstream` sees such a cut, the optional diagnostic is dropped. (This
  round used a fragment-length test instead; finding 14 replaced it, because that test
  ignored the shortest surviving runs.) It is never rendered, never exported and never
  written to a report, and nothing else about the failure is lost — but a local diagnostic
  is occasionally given up to keep that guarantee.
- **The model a request may name is the configured one, and only that one.** There is no
  per-request model choice and none is planned here: the cache identity has to describe the
  model that actually wrote the report, so a request naming any other model is refused.
- **Request settings are exactly five fields.** `k`, `fetch`, `save`, `model` and
  `key_source`. A new generation setting means extending `controller.REQUEST_SETTINGS` and
  its validation deliberately, not adding a key to a dictionary.

## Added after the third review round

- **An untrusted diagnostic that was shortened upstream is withheld in full.** A provider
  may compose its message around text it has already bounded, and a credential cut at that
  bound leaves a beginning that replacing whole values cannot find and no minimum fragment
  length can safely ignore. Where `access.truncated_upstream` sees such a cut, the
  application substitutes one fixed description rather than show the text, and drops the
  optional diagnostic of a classified failure outright. A genuine diagnostic is
  occasionally lost that way. Everything the application acts on — the
  classification, the retryability, the hosting-limit reason, the quota information, the
  reset time and the attempt accounting — travels as fields beside the message and is kept.
- **Credential replacement covers two shapes of each value, not every shape.** Each
  configured value is replaced as stored and as it appears once whitespace is collapsed.
  A credential that reaches a diagnostic transformed some other way — re-encoded, escaped,
  split across fields — would not be matched. It remains a replacement of known values and
  not a pattern, deliberately: a pattern could mangle a prompt digest, an evidence
  identifier or a gene symbol.
- **The settings container is judged, not repaired.** Settings that are not a mapping of
  text-named fields are refused with a message. The interface cannot produce one; the
  controller is public, so it refuses rather than raising.
