# Phase 7B.1 — provider diagnostic retention hardening

A defensive engineering correction, scoped to two production files. It changes no
scientific surface, no prompt, no dependency and no behaviour that a researcher sees.

## What was wrong

`GeminiProvider.last_failure` is written on every failed call:

```python
except Exception as e:
    failure = classify(e)
    self.last_failure = failure
```

It is **not** cleared by a later successful call. The attribute's own comment said "Reset
on every failed call", which is accurate and is precisely the gap: a failure resets it, a
success does not.

For a standalone caller that is correct and wanted. `scripts/research_report.py` reads it
after the run to serve `--show-error-detail`, and that provider is built per run and
dropped with the process.

For the application it is not, for two reasons together:

1. **The shared provider is process-cached.** `app.resources.provider` is a
   `@st.cache_resource` function, so one `GeminiProvider` is built per process and reused
   by every session on the server. A classified failure kept on it outlives the request
   that produced it, the session that caused it, and any number of later successful
   requests.
2. **The application sanitizes a copy, not the original.** `app.access.FailureRecorder`
   calls `sanitize_failure`, which builds a new `ApiFailure` with `replace()`. The
   provider's own attribute still holds the pre-sanitization object — the one whose
   `detail` can carry a credential fragment left behind by the classifier's own
   200-character bound, exactly the retention Phase 7B finding 14 removed from the
   application's copy.

Nothing in `app/` reads `last_failure`, so this was never an observed exposure. It was a
retained object on a long-lived shared instance that the application had deliberately
stopped keeping anywhere else — a defensive gap, not an incident.

## Reproduced before the correction

Offline, with the real `GeminiProvider` over an injected fake client, synthetic markers
only, no SDK, transport, network or real credential:

| | Observed |
|---|---|
| A classified HTTP 400 populates `last_failure` | yes — `kind="auth"`, status 400, the same object the `LLMError` carries |
| Its `detail` holds the synthetic marker fragment | yes |
| The recorder's own sanitized copy | `detail=None`, a different object |
| The provider's retained copy after sanitization | still holds the fragment |
| A later successful request | succeeded; `last_failure` still set, same object, fragment intact |
| Two independent `resources.provider` lookups | the same object, constructed once |
| The CLI | reads `last_failure`, gated by `--show-error-detail`, builds via `get_provider` |

## The correction

One keyword-only argument on `GeminiProvider`:

```python
retain_last_failure: bool = True
```

The default is the behaviour that was already there, so every standalone caller — the CLI,
a script, a notebook, `get_provider` — is untouched. Only the assignment is conditional:

```python
failure = classify(e)
if self._retain_last_failure:
    self.last_failure = failure
```

The classification itself is still built unconditionally, because it drives the retry
decision, the backoff delay, the deadline error and the raised `LLMError`. When retention
is off the attribute is **never assigned**, not even briefly between retries, so there is
no window in which a later reader could see it.

Both application factories pass `False`, on every construction path:

- `app.resources.provider` — the explicit-key branch and the environment-key branch.
- `app.resources.personal_provider` — a visitor's own per-request provider.

What the correction deliberately does **not** do:

- It does not clear a shared attribute after a request. That leaves a window, and on a
  shared object the window is the whole problem.
- It does not add a mutable per-request retention switch to a shared provider. The flag is
  set once at construction and never changes.
- It adds no lock and changes no caching behaviour. The shared provider is still
  `st.cache_resource`-cached and still reused across sessions; the regression tests assert
  that it is.

## Compatibility

Unchanged, and asserted: default standalone provider behaviour; `--show-error-detail`;
`LLMError.failure` and classification semantics; retry decisions and delays; timeout and
deadline enforcement; quota classification and reset times; shared and personal pause
isolation; attempt accounting; hosting limits; provider ownership and closure;
personal-key isolation; reports, summaries and exports; and shared report cache
eligibility and identity.

## Verified after the correction

Through the real application factories, over offline clients:

| Path | `retain_last_failure` | Key path | `last_failure` after HTTP 400 / 429 |
|---|---|---|---|
| `resources.provider` | `False` | explicit | `None` / `None` |
| `resources.provider` | `False` | environment | `None` / `None` |
| `resources.personal_provider` | `False` | explicit | `None` / `None` |

The raised `LLMError` still carries the full classification, its `detail` included, in
every one of those cases. Retries then success leave `None` throughout, read after every
attempt. Several sequential failures of different kinds leave `None` each time.

`tests/test_provider_diagnostic_retention.py` carries the positive control: the same two
fixtures against a **default** provider, asserting the classification is kept, is the same
object, and genuinely holds the marker fragment. Without that control the absence
assertions would prove nothing — the lesson of Phase 7B finding 15. Each case below that
asserts an absence also asserts, first, that the fragment really was in the text it was
given.

## Corrections after independent review

Two bounded corrections, each reproduced before being made.

### 1. The factory contract had a spelling in it

`resources.provider` built a Gemini provider itself for the exact name `"gemini"` and
otherwise delegated to `get_provider`, which lowercases the name and resolves an empty one
from the environment -- so the delegating path reached a real Gemini provider too, built
with the argument absent. Reproduced over 31 synthetic marker truncation positions and two
classified fixtures, each followed by a successful request:

| Call | Before | After |
|---|---|---|
| `resources.provider("gemini", model)` | 0/62 retained | 0/62 |
| `resources.provider("Gemini", model)` | **62/62 retained** | 0/62 |
| `resources.provider("GEMINI", model)` | **62/62 retained** | 0/62 |
| `resources.provider("", model)`, Gemini configured | **62/62 retained** | 0/62 |

The UI normalizes the name before calling the factory, so this was a factory-contract gap
with no production exposure.

`get_provider` now takes the same keyword-only `retain_last_failure: bool = True` and
forwards it when it builds a `GeminiProvider`; the fallback in `resources.provider` passes
`False`. The invariant now has no spelling in it: **every provider an application factory
builds has retention disabled.** Name normalization, environment resolution, key
precedence, mock behaviour, unknown-provider rejection, caching and the standalone default
are unchanged, and each is asserted.

### 2. The CLI test asserted nothing

`test_the_cli_reads_last_failure_from_a_provider_that_still_retains_one` matched source
strings, called `get_provider` with the *mock* provider, and separately built a provider of
its own. With the CLI's diagnostic output disabled outright it still passed.

It is replaced by a behavioural test that calls `scripts/research_report.main()` with
`--provider gemini`, over the real `get_provider` and the real `GeminiProvider`, with only
`genai.Client` replaced by an offline fake raising one classified failure. Nothing in the
script changed. It asserts the provider is a real Gemini provider built with the default
retention and that it actually took the failure, that the exit status is 1, that the
diagnostic appears in stderr **only** with `--show-error-detail`, and that it never reaches
stdout or either written report.

A negative control ships with it, suppressing the stream the CLI writes to and asserting
the diagnostic does not appear. Demonstrated separately, against a working copy that was
restored and never committed: disabling the CLI's output makes the new test fail, where the
old one passed. Reverting the factory fallback makes four of the factory tests fail.

The unscoped `os.environ.setdefault("GEMINI_API_KEY", ...)` is gone; every fabricated
environment value now goes through `monkeypatch.setenv` and is restored after the test.

## Remaining limitations

- The flag is per provider instance and fixed at construction. A caller who wants the
  diagnostic must build its own provider, which is what the CLI does.
- `last_failure` still has no expiry for callers that keep the default. That is the
  documented contract for a standalone, short-lived provider and is unchanged here.
- The attribute is still public. Nothing prevents a future caller from reading it on an
  application provider; it will simply be `None`.
- This addresses retention on the provider object only. The application's own sanitization
  boundary, and its limitations, are unchanged (`docs/phase7b/limitations.md`).
- The invariant is enforced at each factory, not by the type. A future factory that builds
  a `GeminiProvider` without passing `retain_last_failure=False` would retain again; what
  the tests check is the two factories that exist and every provider name they accept.
