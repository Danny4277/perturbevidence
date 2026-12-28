"""Phase 7B: the research controller, driven directly with no application running.

Every test here builds a controller out of doubles and calls it. There is no ``AppTest``,
no script rerun and no session state but a plain ``dict`` — which is the point of the
extraction: the orchestration is now reachable without a front end, so the gate order, the
accounting and the provider lifecycle can be asserted on rather than inferred from a page.

Nothing is sent anywhere. The provider, the embedder and the literature search are all
offline doubles, and the credentials are deliberately fake markers.
"""

from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import access, content, controller, hosting_mode, limits, report_store, terms  # noqa: E402
from app.access import LIVE, PERSONAL, PersonalKey  # noqa: E402
from src.models.api_errors import classify  # noqa: E402
from src.models.embeddings import HashingEmbedder  # noqa: E402
from src.models.llm import LLMError, MockLLMProvider  # noqa: E402
from src.pipelines.prediction_selection import REFERENCE_ID, select_prediction  # noqa: E402
from tests.test_api_errors import APIError, load  # noqa: E402
from tests.test_phase6b_app import CORPUS, _responder  # noqa: E402

QUESTION = "Does MYC knockdown change erythroid genes in this prediction?"
SUGGESTION = content.SUGGESTED_QUESTIONS[0][1]
#: Deliberately fake. Shaped like a Gemini key so the redaction paths that recognise the
#: format are exercised, but it is not one and reaches no network.
FAKE_KEY = "AIzaSyFAKEfakeFAKEfakeFAKEfakeFAKEfake00"
#: A secret with no recognisable shape at all, to check that scrubbing is not format-bound.
ODD_SECRET = "correct horse battery staple"


def api_error(name: str) -> APIError:
    body = load("real" if name.startswith(("400", "403")) else "synthetic", name)
    return APIError(body["error"]["code"], body)


def llm_failure(name: str) -> LLMError:
    """A captured Gemini error as the real provider would hand it on: classified, with an
    allowlisted message. Raising the raw SDK error instead would test the backstop."""
    failure = classify(api_error(name))
    return LLMError(failure.message, retryable=failure.retryable, failure=failure)


# ----------------------------------------------------------------------------- doubles


class Recorder(MockLLMProvider):
    """A mock provider that also records the deadline it was handed, and closes."""

    def __init__(self, **kw) -> None:
        super().__init__(**kw)
        self.closed = 0
        self.deadlines: list[float | None] = []

    def generate_json(self, **kwargs):
        self.deadlines.append(kwargs.get("deadline"))
        return super().generate_json(**kwargs)

    def close(self) -> None:
        self.closed += 1


class Doubles:
    def __init__(self, responder=None, responses=None, papers=CORPUS) -> None:
        self.responder = responder or _responder
        self.responses = responses
        self.papers = list(papers)
        self.shared: list[Recorder] = []
        self.personal: list[Recorder] = []
        self.searches: list[str] = []
        self.provider_error: BaseException | None = None
        self.embedder_error: BaseException | None = None

    def _make(self) -> Recorder:
        if self.responses is not None:
            return Recorder(responses=list(self.responses))
        return Recorder(responder=self.responder)

    def provider(self, name, model) -> Recorder:
        if self.provider_error is not None:
            raise self.provider_error
        made = self._make()
        self.shared.append(made)
        return made

    def personal_provider(self, model, api_key) -> Recorder:
        made = self._make()
        made.api_key = api_key
        self.personal.append(made)
        return made

    def embedder(self, model_id):
        if self.embedder_error is not None:
            raise self.embedder_error
        return HashingEmbedder(256)

    def index(self, path):  # never reached: these controllers all run in runtime retrieval
        raise AssertionError("the controller opened an index in runtime retrieval")

    def search(self, query, **kw):
        self.searches.append(query)
        return list(self.papers)

    @property
    def attempts(self) -> int:
        return sum(len(p.calls) for p in self.shared + self.personal)

    @property
    def providers(self) -> list[Recorder]:
        return self.shared + self.personal


class Meter:
    """Stands in for diagnostics.ReportMeter: the controller must not need a real one."""

    def __init__(self, key_source: str) -> None:
        self.key_source = key_source
        self.gemini_requests = 0
        self.stages: list[str] = []
        self.finished: str | None = None

    def stage(self, name: str) -> None:
        self.stages.append(name)

    def finish(self, status: str) -> None:
        self.finished = status


class Sink:
    """Records the progress a front end would draw."""

    def __init__(self) -> None:
        self.started = 0
        self.stages: list[str] = []
        self.events: list[tuple[str, dict]] = []
        self.finished: list[tuple[str, bool]] = []

    def start(self) -> None:
        self.started += 1

    def progress(self, stage: str) -> None:
        self.stages.append(stage)

    def event(self, kind: str, info) -> None:
        self.events.append((kind, dict(info)))

    def finish(self, status: str, ok: bool) -> None:
        self.finished.append((status, ok))


SYNTHETIC = types.SimpleNamespace(
    synthetic=True,
    cache_digest=lambda: "s" * 32,
    prompt_variant="research-report-v2",
    provenance=None,
)


# ----------------------------------------------------------------------------- harness


class Harness:
    def __init__(self, c, store, state, hosting, doubles, meters) -> None:
        self.controller = c
        self.store = store
        self.state = state
        self.hosting = hosting
        self.doubles = doubles
        self.meters = meters

    def settings(self, **over) -> dict:
        s = {**limits.APPROVED_SETTINGS, "model": "gemini-test", "key_source": "shared"}
        s.update(over)
        return s

    def request(self, question=QUESTION, *, mode=LIVE, use_cache=True, **over):
        settings = self.settings(**over)
        if mode == PERSONAL:
            settings["key_source"] = "personal"
        key = f"key-{hash((question, mode, tuple(sorted(settings.items())))) & 0xFFFFFF:06x}"
        return controller.ResearchRequest(
            question=question, settings=settings, key=key, mode=mode, use_cache=use_cache
        )

    def run(self, question=QUESTION, *, mode=LIVE, use_cache=True, sink=None, **over):
        self.sink = sink or Sink()
        return self.controller.run(
            self.request(question, mode=mode, use_cache=use_cache, **over), self.sink
        )


def build(
    *,
    hosted: bool = False,
    doubles: Doubles | None = None,
    selection=None,
    terms_ok: bool = True,
    personal_key: str | None = None,
    shared_off: bool = False,
    all_off: bool = False,
    deadline_s: float | None = 420.0,
    hosting=None,
    state: dict | None = None,
    **config,
) -> Harness:
    d = doubles or Doubles()
    state = {} if state is None else state
    if terms_ok:
        state[terms.STATE_KEY] = terms.VERSION
    if personal_key is not None:
        state["personal_key"] = PersonalKey(personal_key)
    store = report_store.SessionReportStore(state)
    h = hosting or limits.Hosting(limits.LimitsConfig(**config))
    meters: list[Meter] = []

    def meter(key_source: str) -> Meter:
        made = Meter(key_source)
        meters.append(made)
        return made

    c = controller.ResearchController(
        selection=selection if selection is not None else select_prediction(REFERENCE_ID),
        hosting=h,
        status=types.SimpleNamespace(
            runtime=True,
            index_model="hashing-256",
            index_path=Path("unused-in-runtime-retrieval"),
            provider="mock",
            model="mock-model",
            personal_model="gemini-test",
        ),
        store=store,
        session=controller.SessionState(state),
        resources=controller.Resources(
            provider=d.provider,
            personal_provider=d.personal_provider,
            embedder=d.embedder,
            index=d.index,
            secret_values=lambda: ["the-servers-own-key-also-fake"],
            index_version=lambda: "test-index-v1",
        ),
        policy=controller.Policy(
            hosted=hosted,
            shared_off=lambda: shared_off,
            all_off=lambda: all_off,
            suggestions=content.SUGGESTED_QUESTIONS,
            deadline_s=deadline_s,
        ),
        _meter_factory=meter,
    )
    return Harness(c, store, state, h, d, meters)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """No literature request leaves this process, whatever a controller asks for."""
    holder: dict = {}

    def bounded_search(*a, **k):
        return holder["search"]

    monkeypatch.setattr(hosting_mode, "bounded_search", bounded_search)
    holder["search"] = lambda q, **kw: list(CORPUS)
    return holder


@pytest.fixture
def h(offline):
    harness = build()
    offline["search"] = harness.doubles.search
    return harness


def hosted_harness(offline, **kw) -> Harness:
    harness = build(hosted=True, **kw)
    offline["search"] = harness.doubles.search
    return harness


# ----------------------------------------------------------- A. the pipeline's own results


def test_a_successful_generation_returns_a_complete_report_with_its_provenance(h):
    result = h.run()

    assert result.kind == controller.GENERATED
    assert result.status == "complete" and result.ok
    assert result.requests_sent == 1
    assert h.doubles.attempts == 1
    report = result.report
    assert report.evidence, "a complete report must carry its evidence"
    assert [e.evidence_id for e in report.evidence] == sorted(
        {e.evidence_id for e in report.evidence}
    )
    assert report.provenance is not None
    assert report.generation.prompt_version and report.generation.prompt_sha256
    assert report.generation.attempts == 1
    # The report is in the session, bound to the digest of the verified prediction.
    stored = h.store.load(result.key)
    assert stored.report is report
    assert stored.digest == h.controller.digest == select_prediction(REFERENCE_ID).cache_digest()
    assert h.store.current_key(LIVE) == result.key


def test_no_evidence_leaves_the_pipelines_own_insufficient_evidence_status(offline):
    harness = build(doubles=Doubles(papers=[]))
    offline["search"] = harness.doubles.search

    result = harness.run()

    assert result.kind == controller.GENERATED
    assert result.status == "insufficient_evidence"
    assert result.ok, "short of evidence is an honest answer, not a failure"
    assert harness.store.load(result.key) is not None


def test_unusable_structured_output_keeps_the_pipelines_invalid_output_status(offline):
    harness = build(doubles=Doubles(responses=["not json at all", "still not json"]))
    offline["search"] = harness.doubles.search

    result = harness.run()

    assert result.status == "invalid_output"
    assert not result.ok
    assert result.requests_sent == 2, "the re-ask after unusable output was not counted"
    assert harness.store.load(result.key) is not None


def test_a_successful_retry_returns_the_report_and_counts_both_attempts(offline):
    seen = {"n": 0}

    def flaky(system, prompt):
        seen["n"] += 1
        return "not json" if seen["n"] == 1 else _responder(system, prompt)

    harness = build(doubles=Doubles(responder=flaky))
    offline["search"] = harness.doubles.search

    result = harness.run()

    assert result.status == "complete"
    assert result.requests_sent == 2
    assert harness.meters[0].gemini_requests == 2, "the diagnostics meter lost an attempt"


def test_a_provider_failure_is_kept_as_a_sanitized_failure_record(offline):
    harness = build(doubles=Doubles(responses=[llm_failure("503-unavailable.json")]))
    offline["search"] = harness.doubles.search

    result = harness.run()

    assert result.kind == controller.GENERATED
    assert result.status == "llm_error"
    assert result.failure is not None
    assert result.failure.failure.kind == "server"
    assert harness.store.failure(result.key) is result.failure
    assert harness.store.load(result.key) is not None, "the error report stays in the session"


def test_a_pipeline_exception_releases_the_slot_and_sanitizes_the_message(h, monkeypatch):
    from src.pipelines import research_pipeline

    def crash(*a, **k):
        raise KeyError(f"lost {ODD_SECRET} and the-servers-own-key-also-fake")

    monkeypatch.setattr(research_pipeline, "run_research", crash)

    result = h.run()

    assert result.kind == controller.FAILED
    assert result.report is None
    assert "Unexpected error (KeyError)" in result.message
    assert "the-servers-own-key-also-fake" not in result.message
    assert h.hosting.gate.try_acquire(), "the generation slot was not released"
    h.hosting.gate.release()
    assert h.store.list() == [], "a failed run stored a report"


# ----------------------------------------------------------- B. the cache costs nothing


def test_a_shared_cache_hit_builds_no_provider_and_spends_no_budget(offline):
    first = hosted_harness(offline)
    made = first.run(SUGGESTION)
    assert made.kind == controller.GENERATED
    spent = first.hosting.budget.used
    assert spent >= 1

    # A second session, the same process: same Hosting, its own store and state.
    second = hosted_harness(offline, hosting=first.hosting)
    result = second.run(SUGGESTION)

    assert result.kind == controller.CACHED
    assert result.report is not None and result.serving is not None
    assert result.requests_sent == 0
    assert second.doubles.providers == [], "a cached report built a provider"
    assert second.hosting.budget.used == spent, "a cached report spent daily budget"
    assert second.state["shared_reports_used"] == 0, "a cached report used the allowance"
    assert second.store.serving(result.key) is not None
    assert second.sink.started == 0, "a cached report opened a progress box"


def test_an_unapproved_request_is_not_cacheable_at_all(h):
    assert h.controller.cache_identity(SUGGESTION, h.settings()) is not None
    # Not a predefined suggestion.
    assert h.controller.cache_identity(QUESTION, h.settings()) is None
    # Not the approved settings.
    assert h.controller.cache_identity(SUGGESTION, h.settings(k=7)) is None
    assert h.controller.cache_identity(SUGGESTION, h.settings(save=True)) is None
    # Not the shared key.
    assert h.controller.cache_identity(SUGGESTION, h.settings(key_source="personal")) is None


def test_a_cache_filled_while_waiting_for_the_slot_prevents_a_second_generation(offline):
    first = hosted_harness(offline)
    first.run(SUGGESTION)
    assert first.doubles.attempts == 1

    second = hosted_harness(offline, hosting=first.hosting)
    second.store.clear()
    # The cache was empty when this request passed the first lookup, and is filled by the
    # time the slot is granted. The recheck inside the slot has to notice.
    emptied = {}
    identity = second.controller.cache_identity(SUGGESTION, second.settings())
    hit = first.hosting.cache.get(identity)
    assert hit is not None
    real_get = first.hosting.cache.get

    def miss_once(wanted):
        if not emptied:
            emptied["yes"] = True
            return None
        return real_get(wanted)

    first.hosting.cache.get = miss_once
    try:
        result = second.run(SUGGESTION)
    finally:
        first.hosting.cache.get = real_get

    assert result.kind == controller.CACHED, "the in-slot recheck missed the cached report"
    assert second.doubles.providers == [], "a duplicate generation ran"
    assert second.hosting.gate.try_acquire(), "the slot was not released"
    second.hosting.gate.release()


def test_an_explicit_fresh_request_skips_the_cache_but_not_the_limits(offline):
    first = hosted_harness(offline, session_shared_reports=1)
    first.run(SUGGESTION)
    assert first.doubles.attempts == 1

    # The same session asks again, explicitly fresh: the cache is skipped, the allowance
    # is not.
    again = first.run(SUGGESTION, use_cache=False)
    assert again.kind == controller.REFUSED
    assert again.notice.kind == "hosting_session"
    assert first.doubles.attempts == 1, "a fresh request bypassed the session allowance"


def test_a_personal_request_is_never_cached_or_served_from_the_cache(offline):
    shared = hosted_harness(offline)
    shared.run(SUGGESTION)
    assert len(shared.hosting.cache) == 1

    personal = hosted_harness(offline, hosting=shared.hosting, personal_key=FAKE_KEY)
    result = personal.run(SUGGESTION, mode=PERSONAL)

    assert result.kind == controller.GENERATED, "a personal request was served from the cache"
    assert len(personal.doubles.personal) == 1
    assert len(shared.hosting.cache) == 1, "a personal report entered the shared cache"


# ----------------------------------------------------------- C. the gates send nothing


def test_a_synthetic_prediction_is_refused_before_anything_is_built(offline):
    harness = build(selection=SYNTHETIC)
    result = harness.run()

    assert result.kind == controller.REFUSED
    assert "synthetic test fixture" in result.message
    assert harness.doubles.providers == []
    assert harness.doubles.searches == []
    assert harness.store.list() == []


def test_hosted_generation_without_accepted_terms_is_refused(offline):
    harness = hosted_harness(offline, terms_ok=False)
    result = harness.run()

    assert result.kind == controller.REFUSED
    assert result.message == terms.NOT_ACCEPTED
    assert result.severity == "warning"
    assert harness.doubles.providers == []
    assert harness.hosting.budget.used == 0


def test_a_local_install_does_not_require_the_hosted_terms(offline):
    harness = build(terms_ok=False)
    offline["search"] = harness.doubles.search
    assert harness.run().kind == controller.GENERATED


def test_personal_mode_without_a_key_never_reaches_the_shared_provider(h):
    result = h.run(mode=PERSONAL)

    assert result.kind == controller.REFUSED
    assert result.message == controller.NO_PERSONAL_KEY
    assert h.doubles.shared == [], "a personal request fell back to the shared provider"
    assert h.doubles.personal == []


def test_an_over_long_question_is_refused_before_any_provider_request(h):
    limit = h.hosting.config.max_question_chars
    result = h.run("x" * (limit + 1))

    assert result.kind == controller.REFUSED
    assert result.notice.kind == "hosting_too_long"
    assert h.doubles.providers == []
    assert h.doubles.searches == []
    # One character under the limit is not refused by this gate.
    assert h.controller.question_too_long("x" * limit) is None


def test_an_exhausted_daily_budget_refuses_before_the_provider(offline):
    harness = hosted_harness(offline, shared_daily_requests=0)
    result = harness.run()

    assert result.kind == controller.REFUSED
    assert result.notice.kind == "hosting_budget"
    assert harness.doubles.providers == []
    assert harness.doubles.searches == []


def test_an_exhausted_session_allowance_refuses_a_fresh_report(offline):
    harness = hosted_harness(offline, session_shared_reports=1)
    assert harness.run().kind == controller.GENERATED
    assert harness.state["shared_reports_used"] == 1

    second = harness.run("A different question entirely about this prediction?")
    assert second.kind == controller.REFUSED
    assert second.notice.kind == "hosting_session"
    assert harness.doubles.attempts == 1


def test_a_busy_generation_slot_refuses_without_sending(h):
    assert h.hosting.gate.try_acquire()
    try:
        result = h.run()
    finally:
        h.hosting.gate.release()

    assert result.kind == controller.REFUSED
    assert result.notice.kind == "hosting_busy"
    assert h.doubles.providers == []


def test_the_administrator_switches_stop_both_key_sources(offline):
    off = build(all_off=True, personal_key=FAKE_KEY)
    assert off.run().notice.kind == "hosting_all_disabled"
    assert off.run(mode=PERSONAL).notice.kind == "hosting_all_disabled"
    assert off.doubles.providers == []

    shared_only = build(shared_off=True, personal_key=FAKE_KEY)
    offline["search"] = shared_only.doubles.search
    assert shared_only.run().notice.kind == "hosting_kill_switch"
    assert shared_only.run(mode=PERSONAL).kind == controller.GENERATED, (
        "the shared kill switch must not stop a visitor's own key"
    )


def test_the_session_allowance_is_charged_only_on_a_hosted_deployment(h):
    h.run()
    assert h.state["shared_reports_used"] == 0
    assert h.hosting.budget.used == 0, "a local install charged the shared daily budget"


# ----------------------------------------------------------- D. the personal key


def test_a_personal_provider_is_built_from_the_session_key_and_closed(h):
    h.state["personal_key"] = PersonalKey(FAKE_KEY)
    result = h.run(mode=PERSONAL)

    assert result.kind == controller.GENERATED
    assert len(h.doubles.personal) == 1
    provider = h.doubles.personal[0]
    assert provider.api_key == FAKE_KEY
    assert provider.closed == 1, "the personal provider was not closed"
    assert h.doubles.shared == [], "a personal request also built the shared provider"


def test_a_personal_provider_is_closed_when_a_later_resource_fails(h):
    h.state["personal_key"] = PersonalKey(FAKE_KEY)
    h.doubles.embedder_error = RuntimeError("the embedding model could not be loaded")

    result = h.run(mode=PERSONAL)

    assert result.kind == controller.FAILED
    assert len(h.doubles.personal) == 1
    assert h.doubles.personal[0].closed == 1, "a provider built before the failure stayed open"
    assert h.doubles.personal[0].calls == []
    assert h.state["generation_count"] == 0, "a setup failure counted a generation"


def test_a_provider_that_cannot_be_built_fails_without_searching(h):
    h.doubles.provider_error = LLMError("the provider could not be built in this test")

    result = h.run()

    assert result.kind == controller.FAILED
    assert result.message.startswith("Live mode is not available:")
    assert h.doubles.searches == []
    assert h.state["generation_count"] == 0
    assert h.hosting.gate.try_acquire()
    h.hosting.gate.release()


def test_a_rejected_personal_key_is_reported_for_clearing_and_never_retried_shared(offline):
    harness = build(
        doubles=Doubles(responses=[llm_failure("400-api-key-invalid.json")]),
        personal_key=FAKE_KEY,
    )
    offline["search"] = harness.doubles.search

    result = harness.run(mode=PERSONAL)

    assert result.status == "llm_error"
    assert result.failure.failure.kind == "auth"
    assert result.clear_personal_key is True
    assert result.rerun is True
    assert harness.doubles.shared == [], "a rejected personal key fell back to the shared key"


def test_a_personal_daily_quota_failure_pauses_only_the_personal_scope(offline):
    harness = build(
        doubles=Doubles(responses=[llm_failure("429-daily-quota-failure.json")]),
        personal_key=FAKE_KEY,
    )
    offline["search"] = harness.doubles.search

    result = harness.run(mode=PERSONAL)

    assert result.status == "llm_error"
    assert result.rerun is True
    assert access.PERSONAL_SCOPE in harness.state["pauses"]
    assert harness.hosting.shared_pause.current() is None, "a personal key paused everyone"


def test_a_shared_daily_quota_failure_pauses_every_session(offline):
    harness = hosted_harness(
        offline, doubles=Doubles(responses=[llm_failure("429-daily-quota-failure.json")])
    )
    result = harness.run()

    assert result.status == "llm_error"
    assert result.rerun is True
    assert harness.hosting.shared_pause.current() is not None
    assert harness.state["shared_pause_key"] == result.key
    assert access.PERSONAL_SCOPE not in harness.state["pauses"]


# ----------------------------------------------------------- E. deadline and progress


def test_every_attempt_of_one_report_shares_one_generation_deadline(offline):
    seen = {"n": 0}

    def flaky(system, prompt):
        seen["n"] += 1
        return "not json" if seen["n"] == 1 else _responder(system, prompt)

    harness = build(doubles=Doubles(responder=flaky), deadline_s=420.0)
    offline["search"] = harness.doubles.search

    harness.run()

    deadlines = harness.doubles.shared[0].deadlines
    assert len(deadlines) == 2
    assert deadlines[0] is not None
    assert deadlines[0] == deadlines[1], "a retry was given a fresh deadline"


def test_no_deadline_is_imposed_when_the_policy_sets_none(offline):
    harness = build(deadline_s=None)
    offline["search"] = harness.doubles.search
    harness.run()
    assert harness.doubles.shared[0].deadlines == [None]


def test_progress_is_reported_in_order_and_only_once_generation_begins(h):
    sink = Sink()
    result = h.run(sink=sink)

    assert sink.started == 1
    assert sink.stages == ["retrieving", "generating", "validating"]
    assert sink.finished == [(result.status, True)]
    assert any(kind == "gemini_request" for kind, _ in sink.events)
    assert h.meters[0].finished == result.status


def test_a_setup_failure_never_opens_the_progress_box(h):
    h.doubles.provider_error = LLMError("no provider in this test")
    sink = Sink()
    h.run(sink=sink)

    assert sink.started == 0
    assert sink.finished == []


def test_the_controller_runs_with_no_progress_sink_at_all(h):
    assert h.controller.run(h.request()).status == "complete"


# ----------------------------------------------------------- F. nothing leaks


@pytest.mark.parametrize("secret", [FAKE_KEY, ODD_SECRET])
def test_a_secret_quoted_by_an_exception_never_reaches_the_result(offline, secret):
    harness = build(personal_key=secret)
    offline["search"] = harness.doubles.search

    from src.pipelines import research_pipeline

    def crash(*a, **k):
        raise RuntimeError(f"the provider said: {secret}")

    original = research_pipeline.run_research
    research_pipeline.run_research = crash
    try:
        result = harness.run(mode=PERSONAL)
    finally:
        research_pipeline.run_research = original

    assert result.kind == controller.FAILED
    assert secret not in result.message
    assert secret not in repr(result)
    assert harness.store.list() == []


def test_a_result_holds_no_provider_and_no_credential(h):
    h.state["personal_key"] = PersonalKey(FAKE_KEY)
    result = h.run(mode=PERSONAL)

    text = repr(result)
    assert FAKE_KEY not in text
    assert not any(isinstance(v, MockLLMProvider) for v in vars(result).values())
    assert not hasattr(result, "provider")
    request = h.request(mode=PERSONAL)
    assert FAKE_KEY not in repr(request)


def test_the_controller_imports_without_streamlit():
    """It must be usable from a test, a script or a future non-Streamlit front end."""
    import importlib

    blocked = []

    class Block:
        def find_module(self, name, path=None):
            if name == "streamlit" or name.startswith("streamlit."):
                blocked.append(name)
                raise ImportError("streamlit must not be imported by the controller")

    sys.meta_path.insert(0, Block())
    try:
        importlib.reload(importlib.import_module("app.controller"))
    finally:
        sys.meta_path.remove(Block) if Block in sys.meta_path else sys.meta_path.pop(0)
    assert blocked == []
