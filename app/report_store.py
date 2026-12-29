"""The reports one browser session holds, behind a small interface.

Phase 7B separates *where a session's reports live* from *who decides to make one*. The
application used to reach into five parallel ``st.session_state`` dictionaries — ``reports``,
``current``, ``report_digest``, ``failures`` and ``served`` — from the middle of its
orchestration. They are the same five dictionaries here, with the same names and the same
contents, reached through :class:`ReportStore` instead.

Keeping the session keys unchanged is deliberate. The store is a *view* over the session's
own mapping, not a container that owns a copy, so nothing about the session's lifetime,
isolation or clearing behaviour changes, and anything that already reads
``st.session_state["reports"]`` still sees what it saw before.

Nothing here imports Streamlit. :class:`SessionReportStore` takes any
``MutableMapping[str, Any]``: Streamlit's session state is one, and so is a plain ``dict``,
which is what the tests use.

**No report is written to disk, by this module or anything it calls.** A session's reports
live in that session's memory and are lost when the session or the process ends. Phase 7C
may add explicit, opt-in local saving behind this same interface; see
``docs/phase7b/phase7c-readiness.md`` for the contract it would have to meet. Nothing in
this module anticipates it.
"""

from __future__ import annotations

from collections.abc import Iterable, MutableMapping
from dataclasses import dataclass, replace
from typing import Any, Protocol, runtime_checkable

#: The session keys the store owns. Unchanged from the application that preceded it, so a
#: session's state is laid out exactly as before.
REPORTS = "reports"  # request key -> ResearchReport
CURRENT = "current"  # generation mode -> request key of the report on show
DIGESTS = "report_digest"  # request key -> the verified prediction digest it was made for
FAILURES = "failures"  # request key -> access.FailureRecord
SERVED = "served"  # request key -> limits.CacheServing, for reports served from the cache

#: Every key a store reads or writes. Anything else in the session belongs to someone else.
SESSION_KEYS = (REPORTS, CURRENT, DIGESTS, FAILURES, SERVED)


@dataclass(frozen=True)
class StoredReport:
    """One report and everything the session keeps *about* it.

    ``digest`` is the ``cache_digest()`` of the prediction selection the report was
    generated against, verified on the run that produced it. The request key already
    carries that digest, but a display pointer does not, so the digest is kept beside the
    report and checked on every run: an artifact re-registered under the same id with
    different biology has a different digest, and a report made under the old one is
    dropped from view rather than shown under the new one's banner.

    ``serving`` is set only for a report served from the process-wide shared cache, and
    ``failure`` only for one whose generation ended in an LLM error. Neither ever holds a
    credential: ``failure`` carries the already-redacted classification and message.
    """

    key: str
    report: Any
    digest: str
    serving: Any | None = None
    failure: Any | None = None


@runtime_checkable
class ReportStore(Protocol):
    """What the research controller and the interface need from a session's reports.

    **Every operation either consumer performs is declared here.** The interface is
    deliberately record-oriented: a :class:`StoredReport` carries the report, its digest,
    its cache-serving record and its failure record together, and :meth:`save` replaces all
    of them at once. There is no separate "attach a failure" or "forget the serving record"
    call, because partial updates are what let a replacement inherit a previous request's
    metadata.

    An independent implementation that satisfies this Protocol is enough to run the
    controller: ``tests/test_report_store.py`` drives the real controller through one that
    shares no code with :class:`SessionReportStore`.
    """

    def save(self, record: StoredReport) -> None:
        """Store ``record`` under its own key, replacing **everything** already there.

        The record is the whole truth about that request: a record whose ``serving`` or
        ``failure`` is ``None`` leaves no earlier serving or failure record behind.
        """

    def load(self, key: str | None) -> StoredReport | None:
        """The record under ``key``, or ``None`` for an unknown or ``None`` key."""

    def list(self) -> list[str]:
        """Every request key the session holds a report for, in insertion order."""

    def contains(self, key: str) -> bool:
        """Whether the session holds a report under ``key``."""

    def delete(self, key: str) -> None:
        """Remove one report and everything kept about it, pointers included."""

    def clear(self) -> None:
        """Remove every report this session holds."""

    def current_key(self, mode: str) -> str | None:
        """The request key of the report on show for ``mode``, if any."""

    def current(self, mode: str) -> StoredReport | None:
        """The record on show for ``mode``, if any."""

    def set_current(self, mode: str, key: str | None) -> None:
        """Point ``mode`` at ``key``; ``None`` clears the pointer."""

    def clear_current(self) -> None:
        """Drop every display pointer, leaving the reports themselves in place."""

    def invalidate_stale_pointers(self, digest: str) -> None:
        """Drop pointers to reports not made for ``digest``."""


class SessionReportStore:
    """A :class:`ReportStore` over one session's own mapping.

    The mapping is the session's, not the store's: two stores over two mappings are two
    sessions and share nothing, and a store never reads a mapping it was not given. The
    five keys are created on construction if they are absent, which is what the
    application's ``setdefault`` calls used to do.
    """

    def __init__(self, state: MutableMapping[str, Any]) -> None:
        self._state = state
        for name in SESSION_KEYS:
            if not isinstance(state.get(name), dict):
                state[name] = {}

    # ------------------------------------------------------------------ the five slices

    @property
    def _reports(self) -> dict:
        return self._state[REPORTS]

    @property
    def _current(self) -> dict:
        return self._state[CURRENT]

    @property
    def _digests(self) -> dict:
        return self._state[DIGESTS]

    @property
    def _failures(self) -> dict:
        return self._state[FAILURES]

    @property
    def _served(self) -> dict:
        return self._state[SERVED]

    # ------------------------------------------------------------------ reports

    def save(self, record: StoredReport) -> None:
        """Replace everything kept under ``record.key``, not just the report.

        A fresh report that replaces a cached one must not keep being described as
        cache-served, and a successful report that replaces a failed one must not inherit
        its failure record. Both follow from the record being the whole truth: whatever it
        does not carry is removed rather than left behind.
        """
        self._reports[record.key] = record.report
        self._digests[record.key] = record.digest
        if record.serving is not None:
            self._served[record.key] = record.serving
        else:
            self._served.pop(record.key, None)
        if record.failure is not None:
            self._failures[record.key] = record.failure
        else:
            self._failures.pop(record.key, None)

    def load(self, key: str | None) -> StoredReport | None:
        if key is None or key not in self._reports:
            return None
        return StoredReport(
            key=key,
            report=self._reports[key],
            digest=self._digests.get(key, ""),
            serving=self._served.get(key),
            failure=self._failures.get(key),
        )

    def list(self) -> list[str]:
        return list(self._reports)

    def contains(self, key: str) -> bool:
        return key in self._reports

    def __contains__(self, key: str) -> bool:  # the same thing, spelt for ``in``
        return key in self._reports

    def delete(self, key: str) -> None:
        """Remove one report completely, its failure record included.

        This is stronger than :meth:`clear`, which leaves failure records behind because
        the application always has. There is no interface path to ``delete`` today; it
        exists because the interface a future store has to satisfy needs it, and because a
        partial delete would be the wrong contract to hand Phase 7C.
        """
        self._reports.pop(key, None)
        self._digests.pop(key, None)
        self._served.pop(key, None)
        self._failures.pop(key, None)
        for mode in [m for m, k in self._current.items() if k == key]:
            self._current.pop(mode, None)

    def clear(self) -> None:
        """Empty the session's reports, exactly as the sidebar button always has.

        Reports, display pointers, digests and cache-serving records go. **Failure records
        do not**, which is the behaviour the application has always had: nothing can show a
        failure record once the pointer to its report is gone. Recorded in
        ``docs/phase7b/limitations.md`` rather than changed, because changing it is not in
        this phase's scope.

        The process-wide shared report cache and the daily and per-session usage counters
        are untouched: they are not this session's to clear.
        """
        self._reports.clear()
        self._digests.clear()
        self._served.clear()
        self._state[CURRENT] = {}

    # ------------------------------------------------------------------ display pointers

    def current_key(self, mode: str) -> str | None:
        return self._current.get(mode)

    def current(self, mode: str) -> StoredReport | None:
        return self.load(self.current_key(mode))

    def set_current(self, mode: str, key: str | None) -> None:
        if key is None:
            self._current.pop(mode, None)
        else:
            self._current[mode] = key

    def clear_current(self) -> None:
        self._state[CURRENT] = {}

    def invalidate_stale_pointers(self, digest: str) -> None:
        """Drop any pointer whose report was not made for ``digest``.

        Called on every run, after the prediction has been verified. A report generated
        for a different verified artifact — a different prediction, or the same id
        re-registered with different biology — stays in the session under its own key and
        simply stops being anything's current report.
        """
        for mode, key in list(self._current.items()):
            if self._digests.get(key) != digest:
                self._current.pop(mode, None)


def records(store: SessionReportStore) -> Iterable[StoredReport]:
    """Every record the session holds, for tests and diagnostics."""
    return (r for r in (store.load(k) for k in store.list()) if r is not None)


def with_failure(record: StoredReport, failure: Any) -> StoredReport:
    """``record`` with its failure attached; nothing else changes."""
    return replace(record, failure=failure)
