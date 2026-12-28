# ruff: noqa: F811  (the offline fixture is imported from test_research_controller)
"""Phase 7B: the session-backed report store.

The store is a view over one session's own mapping, so every test here uses a plain
``dict`` in place of ``st.session_state`` — which is the point of the interface. Streamlit
is never imported, and no test touches the disk.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.access import FailureRecord  # noqa: E402
from app.limits import CacheServing  # noqa: E402
from app.report_store import (  # noqa: E402
    FAILURES,
    REPORTS,
    SESSION_KEYS,
    ReportStore,
    SessionReportStore,
    StoredReport,
    records,
)
from src.pipelines.examples import load_example  # noqa: E402
from tests import test_research_controller as ctrl  # noqa: E402
from tests.test_research_controller import offline  # noqa: E402,F401  (fixture)

LIVE, PERSONAL = "live", "personal"
DIGEST_A = "0" * 32
DIGEST_B = "1" * 32


def store(state: dict | None = None) -> SessionReportStore:
    return SessionReportStore({} if state is None else state)


def record(key: str, digest: str = DIGEST_A, **kw) -> StoredReport:
    """A record whose ``report`` is a plain marker: the store never looks inside one."""
    return StoredReport(key=key, report=f"report-{key}", digest=digest, **kw)


def serving() -> CacheServing:
    return CacheServing(
        generated_at="2026-12-27T00:00:00+00:00",
        cached_at="2026-12-27T00:01:00+00:00",
        identity_sha256="f" * 64,
    )


# ----------------------------------------------------------------------------- interface


def test_the_session_store_satisfies_the_report_store_interface():
    assert isinstance(store(), ReportStore)


def test_a_new_store_creates_its_five_slices_and_nothing_else():
    state: dict = {}
    store(state)
    assert set(state) == set(SESSION_KEYS)
    assert all(state[name] == {} for name in SESSION_KEYS)


def test_an_existing_session_keeps_the_reports_it_already_held():
    state = {REPORTS: {"k": "an earlier report"}}
    s = store(state)
    assert s.list() == ["k"]
    assert s.load("k").report == "an earlier report"


# ----------------------------------------------------------------------------- save/load


def test_a_saved_report_comes_back_with_everything_kept_about_it():
    s = store()
    s.save(record("k1", serving=serving(), failure=FailureRecord(None, "redacted", None)))

    got = s.load("k1")
    assert got is not None
    assert got.key == "k1"
    assert got.report == "report-k1"
    assert got.digest == DIGEST_A
    assert got.serving is not None
    assert got.failure.message == "redacted"


def test_a_real_research_report_round_trips_unchanged():
    report = load_example().report
    s = store()
    s.save(StoredReport(key="k", report=report, digest=DIGEST_A))

    got = s.load("k").report
    assert got is report
    assert got.question == report.question
    assert [e.evidence_id for e in got.evidence] == [e.evidence_id for e in report.evidence]


def test_an_unknown_request_key_loads_as_nothing():
    s = store()
    s.save(record("k1"))
    assert s.load("not-a-key") is None
    assert s.load(None) is None
    assert "not-a-key" not in s


def test_listing_reports_keeps_the_order_they_were_saved_in():
    s = store()
    for key in ("a", "b", "c"):
        s.save(record(key))
    assert s.list() == ["a", "b", "c"]
    assert [r.key for r in records(s)] == ["a", "b", "c"]


def test_saving_the_same_key_again_replaces_the_report():
    s = store()
    s.save(record("k"))
    s.save(StoredReport(key="k", report="a fresher report", digest=DIGEST_A))

    assert s.list() == ["k"], "a replacement should not add a second entry"
    assert s.load("k").report == "a fresher report"


def test_a_fresh_report_stops_being_described_as_cache_served():
    """A cached report replaced by a fresh one must lose its serving record, or the
    interface would caption a newly generated report as having come from the cache."""
    s = store()
    s.save(record("k", serving=serving()))
    assert s.load("k").serving is not None

    s.save(record("k"))  # the same request, generated fresh
    assert s.load("k").serving is None


def test_a_successful_report_does_not_inherit_an_earlier_failure():
    """Saving is a total replacement: whatever the record does not carry is removed. A
    report that succeeded must not be shown beside the failure of a previous attempt."""
    s = store()
    s.save(record("k", failure=FailureRecord(None, "the earlier attempt failed", None)))
    assert s.load("k").failure is not None

    s.save(record("k"))  # the same request, generated successfully
    assert s.load("k").failure is None, "a successful report inherited a failure record"


# ----------------------------------------------------------------------------- delete


def test_deleting_one_report_removes_everything_kept_about_it():
    s = store()
    s.save(record("keep"))
    s.save(record("drop", serving=serving(), failure=FailureRecord(None, "gone", None)))
    s.set_current(LIVE, "drop")

    s.delete("drop")

    assert s.list() == ["keep"]
    assert s.load("drop") is None
    assert s.current_key(LIVE) is None, "a pointer survived the report it aimed at"
    assert s.load("keep") is not None


def test_deleting_an_unknown_key_changes_nothing():
    s = store()
    s.save(record("k"))
    s.delete("never-existed")
    assert s.list() == ["k"]


# ----------------------------------------------------------------------------- clear


def test_clearing_empties_reports_pointers_digests_and_serving_records():
    s = store()
    s.save(record("a", serving=serving()))
    s.save(record("b"))
    s.set_current(LIVE, "a")
    s.set_current(PERSONAL, "b")

    s.clear()

    assert s.list() == []
    assert s.current_key(LIVE) is None and s.current_key(PERSONAL) is None
    assert s.load("a") is None


def test_clearing_keeps_failure_records_as_the_application_always_has():
    """Existing behaviour, pinned rather than endorsed: see docs/phase7b/limitations.md.
    Nothing can show a failure record once the pointer to its report is gone."""
    state: dict = {}
    s = store(state)
    s.save(record("a", failure=FailureRecord(None, "an earlier failure", None)))

    s.clear()

    assert s.list() == []
    assert state[FAILURES]["a"].message == "an earlier failure"


def test_clearing_touches_nothing_else_in_the_session():
    """Unrelated session settings are not the store's to clear."""
    state = {
        "personal_key": "a-session-held-key-object",
        "question_text": "the question in the box",
        "show_intro": False,
        "shared_reports_used": 2,
        "generation_count": 5,
        "pauses": {"personal": "a pause"},
        "terms_accepted_version": "2026-12-12.1",
    }
    s = store(state)
    s.save(record("a"))

    s.clear()

    assert state["personal_key"] == "a-session-held-key-object"
    assert state["question_text"] == "the question in the box"
    assert state["show_intro"] is False
    assert state["shared_reports_used"] == 2
    assert state["generation_count"] == 5
    assert state["pauses"] == {"personal": "a pause"}
    assert state["terms_accepted_version"] == "2026-12-12.1"


# ----------------------------------------------------------------------------- pointers


def test_each_generation_mode_points_at_its_own_report():
    s = store()
    s.save(record("shared-report"))
    s.save(record("personal-report"))
    s.set_current(LIVE, "shared-report")
    s.set_current(PERSONAL, "personal-report")

    assert s.current(LIVE).report == "report-shared-report"
    assert s.current(PERSONAL).report == "report-personal-report"

    s.set_current(PERSONAL, None)
    assert s.current(PERSONAL) is None
    assert s.current_key(LIVE) == "shared-report", "one mode's pointer cleared another's"


def test_clearing_pointers_leaves_the_reports_themselves():
    s = store()
    s.save(record("a"))
    s.set_current(LIVE, "a")

    s.clear_current()

    assert s.current_key(LIVE) is None
    assert s.load("a") is not None, "dropping a pointer must not discard the report"


# ------------------------------------------------------- prediction identity and digests


def test_two_prediction_identities_do_not_share_a_session_report():
    """The request key carries the prediction digest, so the same question about two
    experiments occupies two slots. The store keeps the digest beside each one."""
    s = store()
    s.save(record("key-for-a", digest=DIGEST_A))
    s.save(record("key-for-b", digest=DIGEST_B))

    assert s.load("key-for-a").digest == DIGEST_A
    assert s.load("key-for-b").digest == DIGEST_B
    assert s.load("key-for-a").report != s.load("key-for-b").report


def test_a_pointer_to_a_report_made_for_another_digest_is_invalidated():
    s = store()
    s.save(record("made-for-a", digest=DIGEST_A))
    s.set_current(LIVE, "made-for-a")

    s.invalidate_stale_pointers(DIGEST_B)  # a different prediction is now selected

    assert s.current_key(LIVE) is None, "a report was left on show under another banner"
    assert s.load("made-for-a") is not None, "the report itself should stay in the session"

    s.invalidate_stale_pointers(DIGEST_A)  # switching back finds it again, if re-pointed
    s.set_current(LIVE, "made-for-a")
    s.invalidate_stale_pointers(DIGEST_A)
    assert s.current_key(LIVE) == "made-for-a"


def test_an_artifact_replaced_under_the_same_id_invalidates_the_pointer():
    """Re-registering an id with different biology changes its digest. A report generated
    under the old digest must stop being current, not be relabelled."""
    s = store()
    s.save(record("k", digest=DIGEST_A))
    s.set_current(LIVE, "k")

    s.invalidate_stale_pointers("a-new-digest-for-the-same-id")

    assert s.current_key(LIVE) is None


def test_invalidation_only_drops_the_stale_modes():
    s = store()
    s.save(record("a", digest=DIGEST_A))
    s.save(record("b", digest=DIGEST_B))
    s.set_current(LIVE, "a")
    s.set_current(PERSONAL, "b")

    s.invalidate_stale_pointers(DIGEST_B)

    assert s.current_key(LIVE) is None
    assert s.current_key(PERSONAL) == "b"


def test_a_report_with_no_recorded_digest_is_never_current():
    """A record saved without a digest cannot match any verified prediction."""
    s = store()
    s.save(StoredReport(key="k", report="r", digest=""))
    s.set_current(LIVE, "k")

    s.invalidate_stale_pointers(DIGEST_A)
    assert s.current_key(LIVE) is None


# ----------------------------------------------------------------------------- isolation


def test_two_sessions_share_nothing():
    a_state: dict = {}
    b_state: dict = {}
    a, b = store(a_state), store(b_state)

    a.save(record("private-to-a"))
    a.set_current(LIVE, "private-to-a")

    assert b.list() == [], "a new session started holding another session's reports"
    assert b.load("private-to-a") is None
    assert b.current_key(LIVE) is None

    # B cannot repoint A, and clearing B does not touch A.
    b.set_current(LIVE, "private-to-a")  # a key B does not hold
    assert b.current(LIVE) is None, "a pointer resolved against another session's reports"
    b.clear()
    assert a.current_key(LIVE) == "private-to-a"
    assert a.load("private-to-a") is not None
    assert a_state[REPORTS] is not b_state[REPORTS]


def test_a_personal_key_report_stays_in_the_session_that_made_it():
    a_state: dict = {}
    a, b = store(a_state), store({})
    a.save(record("personal-request"))
    a.set_current(PERSONAL, "personal-request")

    assert b.current(PERSONAL) is None
    assert b.list() == []
    assert "personal-request" not in b


def test_failure_records_are_isolated_per_session():
    a, b = store(), store()
    a.save(record("k", failure=FailureRecord(None, "A's failure", None)))

    assert a.load("k").failure.message == "A's failure"
    assert b.load("k") is None


def test_cache_serving_records_are_isolated_per_session():
    a, b = store(), store()
    a.save(record("k", serving=serving()))

    assert a.load("k").serving is not None
    assert b.load("k") is None, "one session's cache-serving record reached another"


# ----------------------------------------------------------------------------- no disk


def test_the_store_writes_nothing_to_disk(monkeypatch, tmp_path):
    """Every filesystem door the store could use is slammed for the duration, and a full
    exercise of the interface runs anyway. A store that persisted would raise here."""
    import builtins
    import os
    import sqlite3

    def refuse(*a, **k):
        raise AssertionError("the report store touched the filesystem")

    monkeypatch.setattr(builtins, "open", refuse)
    monkeypatch.setattr(os, "open", refuse)
    monkeypatch.setattr(Path, "write_text", refuse)
    monkeypatch.setattr(Path, "write_bytes", refuse)
    monkeypatch.setattr(Path, "open", refuse)
    monkeypatch.setattr(Path, "mkdir", refuse)
    monkeypatch.setattr(sqlite3, "connect", refuse)
    monkeypatch.chdir(tmp_path)

    s = store()
    s.save(record("a", serving=serving(), failure=FailureRecord(None, "m", None)))
    s.save(record("b", digest=DIGEST_B))
    s.set_current(LIVE, "a")
    s.load("a")
    s.list()
    s.contains("a")
    s.current(LIVE)
    s.invalidate_stale_pointers(DIGEST_A)
    s.save(record("a"))
    s.delete("b")
    s.clear()

    assert list(tmp_path.iterdir()) == [], "the store created a file"


def test_the_store_module_imports_without_streamlit(monkeypatch):
    """It must be usable from a test, a script or a future CLI with no Streamlit runtime."""
    import importlib

    monkeypatch.setitem(sys.modules, "streamlit", None)
    module = importlib.reload(importlib.import_module("app.report_store"))
    assert module.SessionReportStore({}).list() == []


@pytest.mark.parametrize("name", SESSION_KEYS)
def test_a_session_slice_of_the_wrong_type_is_replaced_rather_than_trusted(name):
    """A session key holding something that is not a mapping cannot be used as one."""
    state = {name: "not a mapping"}
    s = store(state)
    assert state[name] == {}
    s.save(record("k"))
    assert s.load("k") is not None


# ------------------------------------------------- an independent implementation


class DictReportStore:
    """A second, independent :class:`ReportStore`, written against the declared Protocol only.

    It shares no code with :class:`SessionReportStore`: it does not subclass it, hold one,
    or delegate to one, and it keeps its records in its own shapes. Its whole purpose is to
    answer the question a ``runtime_checkable`` Protocol cannot — whether an implementation
    that satisfies the declared interface is actually enough to run the controller.

    A reviewer adding a method here should ask whether the Protocol declares it. If it does
    not, the interface is incomplete.
    """

    def __init__(self) -> None:
        self._records: dict[str, StoredReport] = {}
        self._pointers: dict[str, str] = {}
        #: Every call made, so a test can show the controller used only declared methods.
        self.calls: list[str] = []

    def _note(self, name: str) -> None:
        self.calls.append(name)

    def save(self, record: StoredReport) -> None:
        self._note("save")
        self._records[record.key] = record  # the record is the whole truth

    def load(self, key: str | None) -> StoredReport | None:
        self._note("load")
        return self._records.get(key) if key is not None else None

    def list(self) -> list[str]:
        self._note("list")
        return list(self._records)

    def contains(self, key: str) -> bool:
        self._note("contains")
        return key in self._records

    def delete(self, key: str) -> None:
        self._note("delete")
        self._records.pop(key, None)
        for mode in [m for m, k in self._pointers.items() if k == key]:
            self._pointers.pop(mode, None)

    def clear(self) -> None:
        self._note("clear")
        self._records.clear()
        self._pointers.clear()

    def current_key(self, mode: str) -> str | None:
        self._note("current_key")
        return self._pointers.get(mode)

    def current(self, mode: str) -> StoredReport | None:
        self._note("current")
        key = self._pointers.get(mode)
        return self._records.get(key) if key is not None else None

    def set_current(self, mode: str, key: str | None) -> None:
        self._note("set_current")
        if key is None:
            self._pointers.pop(mode, None)
        else:
            self._pointers[mode] = key

    def clear_current(self) -> None:
        self._note("clear_current")
        self._pointers.clear()

    def invalidate_stale_pointers(self, digest: str) -> None:
        self._note("invalidate_stale_pointers")
        for mode, key in list(self._pointers.items()):
            record = self._records.get(key)
            if record is None or record.digest != digest:
                self._pointers.pop(mode, None)


DECLARED = {name for name in vars(ReportStore) if not name.startswith("_")}


def test_the_independent_store_satisfies_the_interface_and_adds_nothing_undeclared():
    independent = DictReportStore()
    assert isinstance(independent, ReportStore)
    assert not isinstance(independent, SessionReportStore)
    public = {
        name
        for name in dir(independent)
        if not name.startswith("_") and callable(getattr(independent, name))
    }
    assert public - DECLARED == set(), (
        f"the independent store offers methods the Protocol does not declare: "
        f"{sorted(public - DECLARED)}"
    )


def test_every_declared_method_exists_on_the_session_store():
    missing = [name for name in DECLARED if not hasattr(SessionReportStore, name)]
    assert missing == [], f"declared but not implemented: {sorted(missing)}"


@pytest.fixture
def independent(offline):
    """The real controller, driven through the independent store."""
    harness = ctrl.build()
    offline["search"] = harness.doubles.search
    harness.controller.store = DictReportStore()
    harness.store = harness.controller.store
    return harness


def test_the_controller_generates_through_an_independent_store(independent):
    result = independent.run()

    assert result.kind == ctrl.controller.GENERATED
    assert result.status == "complete"
    stored = independent.store.load(result.key)
    assert stored is not None and stored.report is result.report
    assert stored.digest == independent.controller.digest
    assert independent.store.current_key(LIVE) == result.key
    assert independent.store.list() == [result.key]
    # Nothing outside the declared interface was reached.
    assert set(independent.store.calls) <= DECLARED


def test_the_controller_records_a_provider_failure_through_an_independent_store(offline):
    error = ctrl.llm_failure("503-unavailable.json")
    harness = ctrl.build(doubles=ctrl.Doubles(responses=[error]))
    offline["search"] = harness.doubles.search
    harness.controller.store = DictReportStore()

    result = harness.run()

    assert result.status == "llm_error"
    stored = harness.controller.store.load(result.key)
    assert stored is not None
    assert stored.failure is result.failure, "the failure was not stored with its report"
    assert stored.failure.failure.kind == "server"
    assert set(harness.controller.store.calls) <= DECLARED


def test_the_controller_serves_a_cache_hit_through_an_independent_store(offline):
    first = ctrl.build(hosted=True)
    offline["search"] = first.doubles.search
    made = first.run(ctrl.SUGGESTION)
    assert made.kind == ctrl.controller.GENERATED

    second = ctrl.build(hosted=True, hosting=first.hosting)
    second.controller.store = DictReportStore()
    result = second.run(ctrl.SUGGESTION)

    assert result.kind == ctrl.controller.CACHED
    stored = second.controller.store.load(result.key)
    assert stored is not None and stored.serving is not None
    assert second.doubles.providers == []
    assert set(second.controller.store.calls) <= DECLARED


def test_replacement_through_an_independent_store_drops_the_earlier_failure(offline):
    error = ctrl.llm_failure("503-unavailable.json")
    harness = ctrl.build(doubles=ctrl.Doubles(responses=[error]))
    offline["search"] = harness.doubles.search
    harness.controller.store = DictReportStore()

    failed = harness.run()
    assert failed.status == "llm_error"
    assert harness.controller.store.load(failed.key).failure is not None

    harness.doubles.responses = None
    harness.doubles.responder = ctrl._responder
    fresh = harness.run(use_cache=False)

    assert fresh.key == failed.key, "the same request must occupy the same slot"
    assert fresh.status == "complete"
    stored = harness.controller.store.load(fresh.key)
    assert stored.report is fresh.report
    assert stored.failure is None, "a successful replacement inherited a failure record"


def test_stale_pointer_invalidation_through_an_independent_store(independent):
    result = independent.run()
    assert independent.store.current_key(LIVE) == result.key

    independent.store.invalidate_stale_pointers("a-digest-from-another-artifact")
    assert independent.store.current_key(LIVE) is None
    assert independent.store.load(result.key) is not None

    independent.store.set_current(LIVE, result.key)
    independent.store.invalidate_stale_pointers(independent.controller.digest)
    assert independent.store.current_key(LIVE) == result.key


def test_deletion_and_clearing_through_an_independent_store(independent):
    result = independent.run()
    assert independent.store.contains(result.key)

    independent.store.delete(result.key)
    assert not independent.store.contains(result.key)
    assert independent.store.current_key(LIVE) is None

    independent.run(use_cache=False)
    independent.store.clear()
    assert independent.store.list() == []
    assert independent.store.current_key(LIVE) is None
