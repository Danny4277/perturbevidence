"""Phase 7B: the research controller, driven directly with no application running.

Every test here builds a controller out of doubles and calls it. There is no ``AppTest``,
no script rerun and no session state but a plain ``dict`` — which is the point of the
extraction: the orchestration is now reachable without a front end, so the gate order, the
accounting and the provider lifecycle can be asserted on rather than inferred from a page.

Nothing is sent anywhere. The provider, the embedder and the literature search are all
offline doubles, and the credentials are deliberately fake markers.
"""

from __future__ import annotations

import json
import sys
import types
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import (  # noqa: E402
    access,
    content,
    controller,
    hosting_mode,
    limits,
    report_store,
    resources,
    terms,
)
from app import views as views_exports  # noqa: E402
from app.access import LIVE, PERSONAL, PersonalKey  # noqa: E402
from src.models import api_errors  # noqa: E402
from src.models.api_errors import classify, redact  # noqa: E402
from src.models.embeddings import HashingEmbedder  # noqa: E402
from src.models.llm import GeminiProvider, LLMError, MockLLMProvider  # noqa: E402
from src.pipelines import research_pipeline  # noqa: E402
from src.pipelines.prediction_artifacts import PredictionRegistry  # noqa: E402
from src.pipelines.prediction_selection import REFERENCE_ID, select_prediction  # noqa: E402
from tests import imported_doubles  # noqa: E402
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
    """A mock provider that also records the deadline it was handed, and closes.

    ``returns_model`` makes it report a model identity other than the one it was asked
    for, which is what a real provider does when a name is an alias for a dated build. It
    changes only ``LLMResponse.model_version``, never the model requested.
    """

    def __init__(self, returns_model: str | None = None, **kw) -> None:
        super().__init__(**kw)
        #: The model this provider was built for, as the real providers record it.
        self.returns_model = returns_model
        self.closed = 0
        self.deadlines: list[float | None] = []

    def generate_json(self, **kwargs):
        self.deadlines.append(kwargs.get("deadline"))
        response = super().generate_json(**kwargs)
        if self.returns_model is not None:
            response = replace(response, model_version=self.returns_model)
        return response

    def close(self) -> None:
        self.closed += 1


class Doubles:
    def __init__(self, responder=None, responses=None, papers=CORPUS, returns_model=None) -> None:
        self.responder = responder or _responder
        self.responses = responses
        #: The model identity the provider reports back, when it is to differ from the one
        #: requested -- a server-side alias or a silent upgrade, as a real provider may do.
        self.returns_model = returns_model
        self.papers = list(papers)
        self.shared: list[Recorder] = []
        self.personal: list[Recorder] = []
        self.searches: list[str] = []
        self.provider_error: BaseException | None = None
        self.embedder_error: BaseException | None = None

    def _make(self, model: str | None = None) -> Recorder:
        """A provider that records the model it was built for.

        ``model_id`` is the model this provider was actually asked for, so the report's
        ``generation.requested_model`` is the configured one rather than the mock's own
        default. A double that answered for a model nobody asked for is exactly what let
        the configured model and the request's model disagree unnoticed.
        """
        extra = {"returns_model": self.returns_model}
        if model is not None:
            extra["model_id"] = model
        if self.responses is not None:
            return Recorder(responses=list(self.responses), **extra)
        return Recorder(responder=self.responder, **extra)

    def provider(self, name, model) -> Recorder:
        if self.provider_error is not None:
            raise self.provider_error
        made = self._make(model)
        self.shared.append(made)
        return made

    def personal_provider(self, model, api_key) -> Recorder:
        made = self._make(model)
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

    def settings(self, mode: str = LIVE, **over) -> dict:
        """The settings a request in ``mode`` must carry on this deployment.

        The model is read from the controller's own configuration, because a request whose
        model contradicts the configured one is refused: the harness used to supply
        ``"gemini-test"`` while the shared provider was configured for ``"mock-model"``,
        which is the disagreement the controller now rejects.
        """
        s = {
            **limits.APPROVED_SETTINGS,
            "model": self.controller.requested_model(mode),
            "key_source": access.key_source(mode, self.controller.policy.hosted),
        }
        s.update(over)
        return s

    def settings_for(self, mode: str, **over) -> dict:
        """The settings a request in ``mode`` must carry on this deployment."""
        return self.settings(mode, **over)

    def request(self, question=QUESTION, *, mode=LIVE, use_cache=True, **over):
        """Built through the controller, so the key is the canonical one for this
        question, these settings and this prediction. A hand-made key is refused, which
        ``test_a_request_key_that_is_not_the_canonical_one_is_refused`` covers."""
        return self.controller.build_request(
            question, self.settings_for(mode, **over), mode, use_cache=use_cache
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
    secrets: tuple[str, ...] = ("the-servers-own-key-also-fake",),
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
            secret_values=lambda: list(secrets),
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
    assert harness.store.load(result.key).failure is result.failure
    assert harness.store.load(result.key) is not None, "the error report stays in the session"


def test_a_pipeline_exception_releases_the_slot_and_sanitizes_the_message(h, monkeypatch):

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
    assert second.store.load(result.key).serving is not None
    assert second.sink.started == 0, "a cached report opened a progress box"


def test_an_unapproved_request_is_not_cacheable_at_all(offline):
    h = hosted_harness(offline)  # only a hosted deployment has a shared key to cache for
    assert h.controller.cache_identity(SUGGESTION, h.settings()) is not None
    # Not a predefined suggestion.
    assert h.controller.cache_identity(QUESTION, h.settings()) is None
    # Not the approved settings.
    assert h.controller.cache_identity(SUGGESTION, h.settings(k=7)) is None
    assert h.controller.cache_identity(SUGGESTION, h.settings(save=True)) is None
    # Not the shared key: a visitor's own key, and a local install's environment key.
    assert h.controller.cache_identity(SUGGESTION, h.settings(key_source="personal")) is None
    assert (
        h.controller.cache_identity(SUGGESTION, h.settings(key_source="local_environment")) is None
    )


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


# ------------------------------------------- F. the corrections of the Phase 7B review


@pytest.fixture
def other_selection(tmp_path, monkeypatch):
    """A second, independently constructed selection: an imported artifact in a different
    cell line, so its prediction digest differs from the reference's.

    Built in a temporary directory from ``tests/imported_doubles``; nothing is committed
    and no real artifact is read.
    """
    registry = PredictionRegistry(tmp_path)
    folder = imported_doubles.BUILDERS["import_double_b"](tmp_path)
    entry = registry.register(folder, registered_utc="2026-12-18T00:00:00Z")
    monkeypatch.setenv("BIOCOPILOT_REGISTRY", str(tmp_path))
    return select_prediction(entry.prediction_id, registry_root=tmp_path)


def _surfaces(harness, result, marker: str) -> dict[str, str]:
    """Every representation a credential could reach, for one generated report."""
    report = result.report
    stored = harness.store.load(result.key)
    assert stored is not None, "there is no stored report to inspect"
    markdown = views_exports.export_markdown(report)
    payload = views_exports.export_json(report)
    assert markdown.strip(), "the Markdown export is empty: that is not sanitization"
    assert payload.strip(), "the JSON export is empty: that is not sanitization"
    json.loads(payload)  # parseable, so the comparison below is of real content
    failure = stored.failure
    classified = None if failure is None else failure.failure
    return {
        "summary": report.summary or "",
        "generation.error": report.generation.error or "",
        "failure record": "" if failure is None else (failure.message or ""),
        "classified failure": (
            ""
            if classified is None
            else f"{classified.message or ''} {getattr(classified, 'detail', '') or ''}"
        ),
        "result message": result.message or "",
        "markdown export": markdown,
        "json export": payload,
    }


@pytest.mark.parametrize(
    ("name", "fixture"),
    [
        ("a classified provider failure", "503-unavailable.json"),
        ("a rejected key", "400-api-key-invalid.json"),
        ("an unclassified provider failure", None),
    ],
)
@pytest.mark.parametrize("secret", [FAKE_KEY, ODD_SECRET], ids=["key-shaped", "formatless"])
def test_no_credential_reaches_any_report_surface(offline, name, fixture, secret, capsys):
    """Finding 1. A provider error quoting a credential must not reach a report, an export
    or any other representation, whatever the error's shape and whatever the key's.

    A typed ``LLMError`` is the path this covers: the pipeline catches it, copies its text
    into ``generation.error`` **and** interpolates it into the report's summary, and both
    flow into the exports and the page. An unexpected exception hits the controller's own
    backstop instead, which ``test_an_unexpected_pipeline_error_is_reported_safely``
    covers; both are checked here so neither can regress alone.
    """
    quoted = f"request rejected for key={secret} (see the provider's docs)"
    if fixture is None:
        error = LLMError(quoted, retryable=False)
    else:
        failure = llm_failure(fixture).failure
        error = LLMError(
            quoted, retryable=failure.retryable, failure=replace(failure, message=quoted)
        )
    harness = build(doubles=Doubles(responses=[error]), personal_key=secret, hosted=True)
    offline["search"] = harness.doubles.search

    result = harness.run(mode=PERSONAL)

    # The provider was really reached, so this is not a vacuous pass.
    assert result.requests_sent >= 1, "no request was made: nothing was sanitized"
    assert harness.doubles.personal, "no personal provider was built"
    assert result.status == "llm_error"
    assert harness.store.load(result.key) is not None, "no failed report was stored"
    for surface, text in _surfaces(harness, result, secret).items():
        assert secret not in text, f"the credential reached the {surface} ({name})"
    captured = capsys.readouterr()
    assert secret not in captured.out and secret not in captured.err, (
        "the credential reached stdout or stderr"
    )
    # A failed report never enters the cache other sessions read.
    assert len(harness.hosting.cache) == 0, "a failed report entered the shared cache"


@pytest.mark.parametrize("variable", [hosting_mode.GEMINI_KEY_NAMES[0], hosting_mode.HF_TOKEN_NAME])
def test_no_server_credential_reaches_any_report_surface(offline, monkeypatch, variable):
    """Finding 1, the other credential scopes: the server's own Gemini key and the Hugging
    Face token are scrubbed at the same boundary as a visitor's own key.

    The value is handed to the controller here, because the subject is the sanitization
    boundary. The configuration path that reads it is the subject of
    ``test_the_configured_hugging_face_token_reaches_the_sanitization_boundary``; the
    variables named are the ones this application actually reads, so the two agree.
    """
    secret = "sk-server-side-synthetic-marker-0000"
    monkeypatch.setenv(variable, secret)
    quoted = f"request rejected for key={secret}"
    failure = llm_failure("503-unavailable.json").failure
    error = LLMError(quoted, retryable=True, failure=replace(failure, message=quoted))
    harness = build(doubles=Doubles(responses=[error]), hosted=True, secrets=(secret,))
    offline["search"] = harness.doubles.search

    result = harness.run()

    assert result.requests_sent >= 1
    assert result.status == "llm_error"
    for surface, text in _surfaces(harness, result, secret).items():
        assert secret not in text, f"the {variable} value reached the {surface}"


def test_a_classified_failures_own_details_survive_sanitization(offline):
    """Finding 1 must not cost the failure classification. Sanitizing replaces credential
    values only; the kind, the retryability, the reason and the reset information stay."""
    secret = FAKE_KEY
    failure = llm_failure("429-daily-quota-failure.json").failure
    quoted = f"{failure.message} (key={secret})"
    error = LLMError(quoted, retryable=failure.retryable, failure=replace(failure, message=quoted))
    harness = build(doubles=Doubles(responses=[error]), personal_key=secret, hosted=True)
    offline["search"] = harness.doubles.search

    result = harness.run(mode=PERSONAL)

    assert result.failure is not None
    assert result.failure.failure.kind == failure.kind
    assert result.failure.failure.retryable == failure.retryable
    assert result.failure.failure.resets_at == failure.resets_at
    assert secret not in result.failure.failure.message
    # The classification is what sets the personal pause, so it still works.
    assert access.active_pause(harness.state["pauses"], access.PERSONAL_SCOPE) is not None


def test_sanitization_leaves_legitimate_identifiers_and_hashes_alone(offline):
    """Finding 1 is a replacement of known credential values, never a pattern, so a
    report's own identifiers, digests and scientific content are untouched."""
    harness = build(hosted=True, secrets=("sk-server-side-synthetic-marker-0000",))
    offline["search"] = harness.doubles.search

    result = harness.run()

    payload = views_exports.export_json(result.report)
    # A 64-character hex digest is exactly the kind of string a pattern-based scrubber
    # would mangle. It survives intact, character for character.
    digest = result.report.generation.prompt_sha256
    assert len(digest) == 64 and digest in payload, "a prompt digest was altered"
    for item in result.report.evidence:
        assert item.key in payload, "an evidence identifier was altered"


# --- finding 2: report identity and replacement semantics


def test_a_cached_report_cannot_be_served_under_another_predictions_digest(
    offline, other_selection
):
    """Finding 2A. The cache identity is derived from the controller's own verified
    selection, so a report about one experiment can never be stored under another
    experiment's digest and shown under its banner."""
    a = build(hosted=True)
    offline["search"] = a.doubles.search
    made = a.run(SUGGESTION)
    assert made.kind == controller.GENERATED and len(a.hosting.cache) == 1

    # A second, independently constructed selection: a different biological context, and
    # therefore a different prediction digest.
    b = build(hosted=True, selection=other_selection, hosting=a.hosting)
    offline["search"] = b.doubles.search
    assert b.controller.digest != a.controller.digest, "the two selections must differ"

    served = b.controller.serve_cached(SUGGESTION, b.settings())

    assert served is None, "another prediction's cached report was served"
    assert b.store.list() == [], "a report about another prediction was stored"
    assert b.store.current_key(LIVE) is None, "a pointer to another prediction was created"
    assert b.doubles.providers == [], "a provider request was made"
    # A's own cache entry is intact and still serves A.
    again = build(hosted=True, hosting=a.hosting)
    offline["search"] = again.doubles.search
    assert again.controller.serve_cached(SUGGESTION, again.settings()) is not None


def test_a_request_key_that_is_not_the_canonical_one_is_refused(h):
    """Finding 2A, the other half: the key cannot silently associate a report with an
    unrelated question, configuration or prediction."""
    settings = h.settings()
    for label, bad in [
        ("another question", h.controller.canonical_key("A different question?", settings)),
        ("other settings", h.controller.canonical_key(QUESTION, h.settings(k=7))),
        ("a made-up key", "key-not-derived-from-anything"),
    ]:
        request = replace(h.controller.build_request(QUESTION, settings, LIVE), key=bad)
        result = h.controller.run(request)
        assert result.kind == controller.REFUSED, f"a key for {label} was accepted"
        assert h.doubles.providers == [], f"a key for {label} reached the provider"
        assert h.store.list() == [], f"a key for {label} stored a report"


def test_a_failed_refresh_leaves_the_cached_report_and_its_serving_record(offline):
    """Finding 2B. A replacement that never arrives must not relabel the earlier report:
    it keeps its content *and* its cache-serving provenance."""
    first = build(hosted=True)
    offline["search"] = first.doubles.search
    assert first.run(SUGGESTION).kind == controller.GENERATED

    # Both setup failures, and one genuine failure *after* the pipeline has started: the
    # earlier two happen while the provider and the embedder are being built, which is not
    # a pipeline failure at all. The third reaches the provider and fails there, so the
    # retrieval has already run and the report is half made when it goes wrong.
    for label, break_it in [
        (
            "provider setup failure",
            lambda h: setattr(h.doubles, "provider_error", ValueError("no key")),
        ),
        (
            "embedder setup failure",
            lambda h: setattr(h.doubles, "embedder_error", RuntimeError("boom")),
        ),
        (
            "failure after the pipeline started",
            lambda h: setattr(h.doubles, "responses", [RuntimeError("the provider broke")]),
        ),
    ]:
        h = build(hosted=True, hosting=first.hosting)
        offline["search"] = h.doubles.search
        cached = h.run(SUGGESTION)
        assert cached.kind == controller.CACHED, label
        key = cached.key
        before = h.store.load(key)
        assert before.serving is not None, label

        break_it(h)
        refresh = h.run(SUGGESTION, use_cache=False)

        assert refresh.kind == controller.FAILED, f"{label}: the refresh should have failed"
        if label == "failure after the pipeline started":
            # The provider really was reached and the pipeline really was running: the
            # retrieval ran and an attempt was made before anything went wrong.
            assert h.doubles.attempts >= 1, "the provider was never reached"
            assert h.doubles.searches, "the pipeline never got as far as retrieval"
        else:
            assert h.doubles.attempts == 0, f"{label}: this is a setup failure, not a run"
        after = h.store.load(key)
        assert after is not None, f"{label}: the earlier report was lost"
        assert after.report is before.report, f"{label}: the earlier report was replaced"
        assert after.digest == before.digest, f"{label}: the prediction digest changed"
        assert after.serving is not None, (
            f"{label}: the earlier report lost its cache-serving provenance"
        )
        assert h.store.current_key(LIVE) == key, f"{label}: the current pointer moved"


@pytest.mark.parametrize(
    ("first_kind", "second_kind"),
    [
        ("failed", "successful"),
        ("cached", "successful"),
        ("successful", "failed"),
    ],
)
def test_replacement_is_consistent_for_every_piece_of_metadata(offline, first_kind, second_kind):
    """Finding 2C. Saving replaces everything kept under a key, so no replacement inherits
    the previous attempt's failure record or its cache-serving record."""
    error = llm_failure("503-unavailable.json")
    pool = build(hosted=True)
    offline["search"] = pool.doubles.search
    if first_kind == "cached":
        assert pool.run(SUGGESTION).kind == controller.GENERATED

    responses = [error] if first_kind == "failed" else None
    h = build(hosted=True, doubles=Doubles(responses=responses), hosting=pool.hosting)
    offline["search"] = h.doubles.search
    question = SUGGESTION if first_kind == "cached" else QUESTION

    first = h.run(question)
    key = first.key
    if first_kind == "failed":
        assert h.store.load(key).failure is not None
    elif first_kind == "cached":
        assert first.kind == controller.CACHED and h.store.load(key).serving is not None

    h.doubles.responses = [error] if second_kind == "failed" else None
    second = h.run(question, use_cache=False)

    assert second.key == key, "the same request must occupy the same slot"
    stored = h.store.load(key)
    assert stored.report is second.report
    assert stored.serving is None, "a freshly generated report kept a cache-serving record"
    if second_kind == "successful":
        assert stored.failure is None, "a successful replacement inherited a failure record"
    else:
        assert stored.failure is not None, "a failed replacement recorded no failure"


def test_the_same_request_in_two_sessions_keeps_its_own_metadata(offline):
    """Finding 2C. One session's failure record must not describe another's report."""
    error = llm_failure("503-unavailable.json")
    failing = build(doubles=Doubles(responses=[error]))
    offline["search"] = failing.doubles.search
    failed = failing.run()
    assert failed.status == "llm_error"

    ok = build()
    offline["search"] = ok.doubles.search
    good = ok.run()

    assert good.key == failed.key, "the same request in two sessions shares a key"
    assert ok.store.load(good.key).failure is None
    assert failing.store.load(failed.key).failure is not None


# --- finding 4: the controller enforces request policy


@pytest.mark.parametrize(
    ("label", "question"),
    [("empty", ""), ("spaces", "   "), ("whitespace only", "   \n\t  ")],
)
def test_a_question_that_is_empty_after_trimming_is_never_sent(h, label, question):
    """Finding 4. The form cannot submit one of these, but the controller is callable on
    its own and must not send a blank question to the provider."""
    result = h.run(question)

    assert result.kind == controller.REFUSED, label
    _assert_nothing_was_spent(h, label)


def test_a_question_over_the_servers_limit_is_never_sent(h):
    """Finding 4, unchanged behaviour, asserted at the controller: the widget's own
    ``max_chars`` clamps before this is reachable through the form."""
    over = "y" * (h.hosting.config.max_question_chars + 1)

    result = h.run(over)

    assert result.kind == controller.REFUSED
    assert result.notice is not None and result.notice.kind == "hosting_too_long"
    _assert_nothing_was_spent(h, "over the limit")


@pytest.mark.parametrize("mode", ["not-a-mode", "", "example", "live "])
def test_an_unrecognized_generation_mode_never_falls_through_to_the_shared_key(h, mode):
    """Finding 4. An unknown mode is not personal, so before this correction it was served
    by the server's own key. It is refused instead."""
    result = h.controller.run(
        controller.ResearchRequest(
            question=QUESTION,
            settings=h.settings(),
            key=h.controller.canonical_key(QUESTION, h.settings()),
            mode=mode,
        )
    )

    assert result.kind == controller.REFUSED, mode
    assert h.doubles.shared == [], f"{mode!r} reached the shared provider"
    assert h.doubles.personal == [], f"{mode!r} reached a personal provider"
    _assert_nothing_was_spent(h, mode)


def test_a_request_whose_recorded_key_source_contradicts_its_mode_is_refused(offline):
    """Finding 4. A shared request that claims personal provenance would write a visitor's
    provenance onto a report generated with the server's key."""
    h = hosted_harness(offline, personal_key=FAKE_KEY)
    for mode, claimed in [(LIVE, "personal"), (PERSONAL, "shared"), (LIVE, "local_environment")]:
        settings = h.settings(key_source=claimed)
        request = controller.ResearchRequest(
            question=QUESTION,
            settings=settings,
            key=h.controller.canonical_key(QUESTION, settings),
            mode=mode,
        )
        result = h.controller.run(request)

        assert result.kind == controller.REFUSED, f"{mode} claiming {claimed}"
        assert h.store.list() == [], f"{mode} claiming {claimed} stored a report"
        _assert_nothing_was_spent(h, f"{mode} claiming {claimed}")


@pytest.mark.parametrize(
    ("field", "value"),
    [("k", 2), ("k", 99), ("fetch", False), ("save", True)],
)
def test_settings_outside_what_this_deployment_allows_are_refused(offline, field, value):
    """Finding 4. The hosted deployment's retrieval settings and the permitted k range are
    enforced by the controller, not only by the widgets that usually set them."""
    h = hosted_harness(offline)

    result = h.run(**{field: value})

    assert result.kind == controller.REFUSED, f"{field}={value}"
    _assert_nothing_was_spent(h, f"{field}={value}")


def _assert_nothing_was_spent(h, label: str) -> None:
    """A refused fresh request must cost nothing at all."""
    assert h.doubles.providers == [], f"{label}: a provider was constructed"
    assert h.doubles.searches == [], f"{label}: literature was retrieved"
    assert h.hosting.budget.used == 0, f"{label}: the shared daily budget was charged"
    assert h.state.get("shared_reports_used", 0) == 0, f"{label}: the allowance was charged"
    assert h.store.list() == [], f"{label}: a report was stored"
    assert h.store.current_key(LIVE) is None, f"{label}: a pointer was created"
    assert h.store.current_key(PERSONAL) is None, f"{label}: a pointer was created"


# --- finding 4: the quota pause for each credential scope


def _pause(hours: float, key: str = "some-earlier-request") -> access.Pause:
    """A pause whose reset is ``hours`` from now: positive is active, negative expired."""
    failure = llm_failure("429-daily-quota-failure.json").failure
    resets = datetime.now(UTC) + timedelta(hours=hours)
    return access.Pause(until=resets, key=key, failure=replace(failure, resets_at=resets))


def test_an_active_personal_pause_stops_fresh_personal_generation(offline):
    """Finding 4. An established daily exhaustion of a visitor's own key must stop a fresh
    personal request before anything is sent."""
    h = hosted_harness(offline, personal_key=FAKE_KEY)
    h.state["pauses"][access.PERSONAL_SCOPE] = _pause(3)

    result = h.run(mode=PERSONAL)

    assert result.kind == controller.REFUSED
    assert result.notice is not None
    assert h.doubles.personal == [], "a paused personal key reached the provider"
    _assert_nothing_was_spent(h, "active personal pause")


def test_an_expired_personal_pause_does_not_stop_generation(offline):
    """The pause ends at its reset without anything having to clear it."""
    h = hosted_harness(offline, personal_key=FAKE_KEY)
    h.state["pauses"][access.PERSONAL_SCOPE] = _pause(-1)

    result = h.run(mode=PERSONAL)

    assert result.kind == controller.GENERATED
    assert result.status == "complete"


def test_an_active_shared_pause_stops_fresh_shared_generation(offline):
    """Finding 4. The same for the server's own key, whose pause every session sees."""
    h = hosted_harness(offline)
    assert h.hosting.shared_pause.record(_pause(3).failure)

    result = h.run()

    assert result.kind == controller.REFUSED
    assert result.notice is not None
    assert h.doubles.shared == [], "a paused shared key reached the provider"
    _assert_nothing_was_spent(h, "active shared pause")


def test_an_expired_shared_pause_does_not_stop_generation(offline):
    h = hosted_harness(offline)
    h.hosting.shared_pause.record(_pause(-1).failure)

    result = h.run()

    assert result.kind == controller.GENERATED
    assert result.status == "complete"


def test_one_scopes_pause_does_not_disable_the_other(offline):
    """Finding 4. The scopes are independent: a visitor whose own key is exhausted can
    still use the shared one under this app's limits, and the reverse."""
    # A paused personal key leaves the shared key working.
    h = hosted_harness(offline, personal_key=FAKE_KEY)
    h.state["pauses"][access.PERSONAL_SCOPE] = _pause(3)
    shared = h.run()
    assert shared.kind == controller.GENERATED, "a personal pause disabled the shared key"

    # A paused shared key leaves a visitor's own key working.
    other = hosted_harness(offline, personal_key=FAKE_KEY)
    assert other.hosting.shared_pause.record(_pause(3).failure)
    personal = other.run(mode=PERSONAL)
    assert personal.kind == controller.GENERATED, "a shared pause disabled a personal key"


def test_an_approved_cached_report_stays_available_while_a_scope_is_paused(offline):
    """Finding 4's explicit carve-out: a cache hit sends nothing, so it stays available
    under the existing policy even while that credential scope is paused."""
    first = hosted_harness(offline)
    assert first.run(SUGGESTION).kind == controller.GENERATED
    assert len(first.hosting.cache) == 1

    # Both scopes paused at once, so neither pause can be what lets this through.
    h = hosted_harness(offline, personal_key=FAKE_KEY, hosting=first.hosting)
    h.state["pauses"][access.PERSONAL_SCOPE] = _pause(3)
    assert h.hosting.shared_pause.record(_pause(3).failure)
    spent = h.hosting.budget.used  # what the generation above cost

    result = h.controller.serve_cached(SUGGESTION, h.settings())

    assert result is not None, "a cached report was withheld while a scope was paused"
    assert result.kind == controller.CACHED
    assert h.doubles.providers == [], "serving a cached report built a provider"
    assert h.hosting.budget.used == spent, "serving a cached report charged the budget"
    assert h.state.get("shared_reports_used", 0) == 0

    # The same request asked for fresh is still refused: the pause stops generation only.
    fresh = h.run(SUGGESTION, use_cache=False)
    assert fresh.kind == controller.REFUSED
    assert h.doubles.providers == []


# --------------------------------- G. the corrections of the second Phase 7B review round
#
# Three defects, each reproduced against 5a436a2 before it was corrected:
#
# 1. The cache identity was built from ``settings["model"]`` while the provider was built
#    from the configured ``status.model``, and nothing checked that they agreed.
# 2. The request identity's payload puts the question under ``"q"`` and then spreads the
#    settings over it, so a settings field named ``q`` displaced the question; unknown and
#    wrongly typed fields were accepted or raised.
# 3. Credentials were replaced *after* the text had been truncated, so one straddling the
#    length bound left a visible prefix behind.


# --- finding 1: the configured model and the requested model must agree


def _configured(h: Harness, shared: str | None = None, personal: str | None = None) -> Harness:
    """``h`` with its configured models replaced. ``status`` is a namespace, not a frozen
    dataclass, so the fields are set directly."""
    if shared is not None:
        h.controller.status.model = shared
    if personal is not None:
        h.controller.status.personal_model = personal
    return h


@pytest.mark.parametrize(
    ("label", "hosted", "mode", "claimed"),
    [
        ("shared", True, LIVE, "some-other-model"),
        ("personal", True, PERSONAL, "some-other-model"),
        ("local environment", False, LIVE, "some-other-model"),
    ],
)
def test_a_request_naming_a_model_this_deployment_does_not_use_is_refused(
    offline, label, hosted, mode, claimed
):
    """Finding 1. The configured model is the authority. A request naming another one is
    refused before a provider, retrieval, a charge, a report or a pointer exists.

    Reproduced before the correction: a controller configured for one model generated a
    report and cached it under an identity recording a different one.
    """
    h = build(hosted=hosted, personal_key=FAKE_KEY)
    offline["search"] = h.doubles.search
    expected = h.controller.requested_model(mode)
    assert claimed != expected, "the test must actually name a different model"

    result = h.run(SUGGESTION, mode=mode, model=claimed)

    assert result.kind == controller.REFUSED, label
    assert claimed in (result.message or ""), "the refusal does not say which model"
    assert expected in (result.message or ""), "the refusal does not name the configured one"
    _assert_nothing_was_spent(h, label)


@pytest.mark.parametrize(
    ("label", "model"),
    [
        ("missing", None),
        ("empty", ""),
        ("whitespace", "   "),
        ("an integer", 3),
        ("a list", ["gemini"]),
    ],
)
def test_a_request_without_a_usable_model_identity_is_refused(offline, label, model):
    """Finding 1. A model identity has to be a nonempty string; nothing is coerced."""
    h = hosted_harness(offline)
    settings = h.settings()
    if model is None:
        del settings["model"]
    else:
        settings["model"] = model

    result = h.controller.run(h.controller.build_request(QUESTION, settings, LIVE))

    assert result.kind == controller.REFUSED, label
    _assert_nothing_was_spent(h, label)


def test_a_deployment_with_no_configured_model_generates_nothing(offline):
    """Finding 1. With no model configured there is nothing to request, and the controller
    says so rather than asking a provider for ``None``."""
    h = _configured(hosted_harness(offline), shared="")

    result = h.controller.run(h.controller.build_request(QUESTION, h.settings(model="x"), LIVE))

    assert result.kind == controller.REFUSED
    assert "No model is configured" in (result.message or "")
    _assert_nothing_was_spent(h, "no configured model")


def test_two_controllers_with_different_models_never_share_a_cached_report(offline, monkeypatch):
    """Finding 1, the defect itself. Two deployments configured for different models share
    one process-wide cache; a report written by one must never be served as the other's.

    Before the correction the identity recorded ``settings["model"]``, so both controllers
    could present the same identity and the first one's report was served to the second.
    """
    shared_cache = limits.Hosting(limits.LimitsConfig())
    a = _configured(hosted_harness(offline, hosting=shared_cache), shared="model-a")
    b = _configured(hosted_harness(offline, hosting=shared_cache), shared="model-b")
    b.store.clear()

    offline["search"] = a.doubles.search
    made = a.run(SUGGESTION)
    assert made.kind == controller.GENERATED and len(shared_cache.cache) == 1
    assert [p.model_id for p in a.doubles.shared] == ["model-a"], "the wrong model was asked for"
    assert made.report.generation.requested_model == "model-a"

    # 8. A correct request for model-a still receives its own cache hit.
    offline["search"] = a.doubles.search
    own = a.controller.serve_cached(SUGGESTION, a.settings())
    assert own is not None and own.kind == controller.CACHED, "a model lost its own cache hit"

    # 7. The public cache path refuses to serve model-a's report as model-b's.
    offline["search"] = b.doubles.search
    assert b.controller.serve_cached(SUGGESTION, b.settings()) is None, (
        "another model's cached report was served through serve_cached"
    )
    # 6. And so does run(): it generates with model-b rather than serving model-a's report.
    through_run = b.run(SUGGESTION)
    assert through_run.kind == controller.GENERATED, "another model's report was served by run()"
    assert [p.model_id for p in b.doubles.shared] == ["model-b"]
    assert through_run.report.generation.requested_model == "model-b"
    assert len(shared_cache.cache) == 2, "the two models' reports did not stay apart"


def test_a_provider_alias_reporting_a_dated_build_keeps_both_identities(offline):
    """Finding 1 must not blur the configured model and the version the provider answers
    with. A real alias returns a dated build; that stays recorded as the returned version
    while the requested model remains the configured one."""
    returned = "mock-model-001-dated-build"
    h = hosted_harness(offline, doubles=Doubles(returns_model=returned))
    offline["search"] = h.doubles.search

    result = h.run(SUGGESTION)

    generation = result.report.generation
    assert generation.requested_model == h.controller.requested_model(LIVE) == "mock-model"
    assert generation.returned_model_version == returned, "the returned version was lost"
    assert generation.requested_model != generation.returned_model_version
    payload = views_exports.export_json(result.report)
    assert returned in payload, "the returned version is missing from the export"


# --- finding 2: one authoritative request contract


@pytest.mark.parametrize(
    ("label", "field"),
    [
        ("the identity's own question field", "q"),
        ("the identity's prediction field", "prediction"),
        ("an unknown configuration field", "temperature"),
        ("a plausible but unsupported field", "ranking_strategy"),
    ],
)
def test_a_settings_field_this_application_does_not_accept_is_refused(offline, label, field):
    """Finding 2. Unexpected fields were ignored. ``q`` in particular displaced the
    question in the request identity, so two different questions shared one key."""
    h = hosted_harness(offline)

    result = h.controller.run(
        h.controller.build_request(QUESTION, h.settings(**{field: "anything"}), LIVE)
    )

    assert result.kind == controller.REFUSED, label
    assert field in (result.message or ""), "the refusal does not name the field"
    _assert_nothing_was_spent(h, label)


def test_two_different_questions_can_never_share_one_request_identity(offline):
    """Finding 2, the defect itself. Reproduced before the correction: with a settings
    field named ``q``, two unrelated questions produced one key, both completed, and one
    store slot held whichever finished last."""
    h = hosted_harness(offline)
    first = "What does MYC knockdown do to erythroid differentiation?"
    second = "What does this prediction say about apoptosis instead?"
    hijacked = h.settings(q="the question the identity would really use")

    a = h.controller.run(h.controller.build_request(first, hijacked, LIVE))
    b = h.controller.run(h.controller.build_request(second, hijacked, LIVE))

    assert a.kind == b.kind == controller.REFUSED
    assert h.store.list() == [], "a hijacked request occupied a report slot"
    # Without the hijacking field the two questions keep two identities, as they always did.
    keys = {h.controller.canonical_key(q, h.settings()) for q in (first, second)}
    assert len(keys) == 2, "two different questions share one request identity"


@pytest.mark.parametrize(
    ("label", "over"),
    [
        ("k as a float", {"k": 12.0}),
        ("k as a boolean", {"k": True}),
        ("k as not-a-number", {"k": float("nan")}),
        ("k as positive infinity", {"k": float("inf")}),
        ("k as negative infinity", {"k": float("-inf")}),
        ("k as a string", {"k": "12"}),
        ("fetch as the integer 1", {"fetch": 1}),
        ("fetch as the integer 0", {"fetch": 0}),
        ("save as the integer 0", {"save": 0}),
        ("save as the integer 1", {"save": 1}),
    ],
)
def test_a_setting_of_the_wrong_type_is_refused_rather_than_converted(offline, label, over):
    """Finding 2. Each value is checked for what it actually is, before any conversion:
    ``True`` is an ``int`` in Python and ``1`` is not a boolean. Before the correction a
    float ``k`` and an integer flag were accepted, and a non-finite ``k`` raised
    ``OverflowError`` out of the controller.
    """
    h = hosted_harness(offline)

    result = h.controller.run(h.controller.build_request(QUESTION, h.settings(**over), LIVE))

    assert result.kind == controller.REFUSED, label
    _assert_nothing_was_spent(h, label)


@pytest.mark.parametrize("field", ["k", "fetch", "save", "model", "key_source"])
def test_a_missing_setting_is_refused(offline, field):
    """Finding 2. Every permitted field is required; none is defaulted here."""
    h = hosted_harness(offline)
    settings = h.settings()
    del settings[field]

    result = h.controller.run(h.controller.build_request(QUESTION, settings, LIVE))

    assert result.kind == controller.REFUSED
    assert field in (result.message or "")
    _assert_nothing_was_spent(h, field)


@pytest.mark.parametrize(
    ("label", "question"), [("an integer", 7), ("none", None), ("a list", ["a question"])]
)
def test_a_question_that_is_not_text_is_refused_safely(offline, label, question):
    """Finding 2. Before the correction these raised ``AttributeError`` from inside the
    identity, because the question was split before anything checked its type."""
    h = hosted_harness(offline)

    result = h.controller.run(h.controller.build_request(question, h.settings(), LIVE))

    assert result.kind == controller.REFUSED, label
    assert result.key == "", "a malformed request was given a key"
    _assert_nothing_was_spent(h, label)


@pytest.mark.parametrize("k", [4, 12, 20])
def test_a_valid_request_at_each_end_of_the_permitted_range_still_runs(offline, k):
    """Finding 2 must not narrow what a valid request may ask for: the inclusive 4-20 range
    is unchanged."""
    h = build()  # a local install, where k is the researcher's to choose
    offline["search"] = h.doubles.search

    result = h.run(k=k)

    assert result.kind == controller.GENERATED and result.report.status == "complete"
    assert result.report.generation.settings["k"] == k


def test_whitespace_in_a_question_is_normalized_into_one_identity(offline):
    """Finding 2 leaves the existing identity of a valid request exactly as it was: the
    question's internal whitespace is still collapsed, so the same question typed with
    different spacing keeps one key and one cached report."""
    h = hosted_harness(offline)
    spaced = SUGGESTION.replace(" ", "   ", 1) + "  "

    assert h.controller.canonical_key(spaced, h.settings()) == h.controller.canonical_key(
        SUGGESTION, h.settings()
    )
    made = h.run(SUGGESTION)
    assert made.kind == controller.GENERATED
    served = h.controller.serve_cached(spaced, h.settings())
    assert served is not None and served.kind == controller.CACHED


def test_a_requests_settings_cannot_be_changed_after_it_is_built(offline):
    """Finding 2. A caller must not be able to validate a request and then edit the
    configuration it runs with, which would make the executed settings disagree with the
    identity its report is stored and cached under."""
    h = hosted_harness(offline)
    request = h.controller.build_request(SUGGESTION, h.settings(), LIVE)

    with pytest.raises(TypeError):
        request.settings["k"] = 20
    with pytest.raises(TypeError):
        del request.settings["save"]
    with pytest.raises(AttributeError):
        request.settings = dict(request.settings) | {"k": 20}

    result = h.controller.run(request)
    assert result.kind == controller.GENERATED
    assert result.report.generation.settings["k"] == limits.APPROVED_SETTINGS["k"]


@pytest.mark.parametrize(
    ("label", "over"),
    [
        ("an unknown field", {"nonsense": 1}),
        ("a float k", {"k": 12.0}),
        ("a contradictory model", {"model": "some-other-model"}),
    ],
)
def test_a_malformed_request_never_displaces_an_existing_report(offline, label, over):
    """Finding 2. A refused request must leave a valid report, its prediction digest and
    its current pointer exactly as they were."""
    h = hosted_harness(offline)
    good = h.run(SUGGESTION)
    assert good.kind == controller.GENERATED
    before = h.store.load(good.key)
    pointer = h.store.current_key(LIVE)

    bad = h.controller.run(h.controller.build_request(SUGGESTION, h.settings(**over), LIVE))

    assert bad.kind == controller.REFUSED, label
    after = h.store.load(good.key)
    assert after is not None and after.report is before.report, f"{label}: the report changed"
    assert after.digest == before.digest, f"{label}: the prediction digest changed"
    assert h.store.current_key(LIVE) == pointer, f"{label}: the pointer moved"
    assert h.store.list() == [good.key], f"{label}: another slot was occupied"


@pytest.mark.parametrize(
    ("label", "over"),
    [
        ("an unknown field", {"nonsense": 1}),
        ("the identity's question field", {"q": "x"}),
        ("a float k", {"k": 12.0}),
        ("a contradictory model", {"model": "some-other-model"}),
        ("an empty model", {"model": ""}),
    ],
)
def test_the_public_cache_path_refuses_a_malformed_request_too(offline, label, over):
    """Finding 2. ``serve_cached`` is public and stores into this session, so the same
    contract guards it: a request the controller would refuse is not served either."""
    h = hosted_harness(offline)
    made = h.run(SUGGESTION)
    assert made.kind == controller.GENERATED and len(h.hosting.cache) == 1
    h.store.clear()
    h.store.clear_current()

    assert h.controller.serve_cached(SUGGESTION, h.settings(**over)) is None, label
    assert h.store.list() == [], f"{label}: the cache path stored a report"
    assert h.store.current_key(LIVE) is None, f"{label}: the cache path moved the pointer"
    # The same question with valid settings is still served.
    assert h.controller.serve_cached(SUGGESTION, h.settings()) is not None


@pytest.mark.parametrize(
    ("label", "hosted", "mode"),
    [("shared", True, LIVE), ("personal", True, PERSONAL), ("local environment", False, LIVE)],
)
def test_each_deployments_own_valid_request_is_still_accepted(offline, label, hosted, mode):
    """Finding 2 must not refuse any request that was valid before. One valid request per
    key source, each with the model and provenance that deployment actually uses."""
    h = build(hosted=hosted, personal_key=FAKE_KEY)
    offline["search"] = h.doubles.search

    request = h.controller.build_request(QUESTION, h.settings_for(mode), mode)

    assert h.controller.validate(request) is None, label
    assert request.settings["key_source"] == access.key_source(mode, hosted)
    result = h.controller.run(request)
    assert result.kind == controller.GENERATED and result.report.status == "complete", label


# --- finding 3: credentials are removed before the text is truncated


#: A synthetic marker with no recognizable credential shape, long enough that a cut through
#: it leaves an unmistakable fragment behind.
TRUNCATION_MARKER = "SYNTHSECRETabcdefghijklmnopqrstuv"
#: An enum-shaped marker, so it survives the classifier's own shape checks on ``reason``
#: and ``quota_id`` and reaches the session's stored failure.
STRUCTURED_MARKER = "SYNTHSECRETABCDEFGHIJKLMNOP"


@pytest.mark.parametrize(
    ("label", "padding"),
    [("before the boundary", 100), ("crossing the boundary", 287), ("after the boundary", 320)],
)
def test_a_credential_is_removed_wherever_the_length_bound_falls(offline, label, padding):
    """Finding 3, the defect itself. ``_safe`` redacted -- which collapses and truncates --
    before replacing the known values, so a credential straddling the 300-character bound
    left its first characters behind where no later replacement could match them.

    Reproduced before the correction: the crossing case left a visible fragment of the
    marker in the message a visitor is shown.
    """
    h = build(secrets=(TRUNCATION_MARKER,))
    offline["search"] = h.doubles.search
    text = "x" * padding + TRUNCATION_MARKER + " and then some trailing detail"

    message = h.controller._safe(RuntimeError(text), None)

    assert TRUNCATION_MARKER not in message, label
    # The distinctive leading fragment, not merely the whole value: that is what survived.
    assert TRUNCATION_MARKER[:8] not in message, f"{label}: a fragment of the credential survived"
    assert len(message) <= 301, "the length bound was lost"


@pytest.mark.parametrize(
    ("label", "padding"),
    [("before the boundary", 100), ("crossing the boundary", 287), ("after the boundary", 320)],
)
def test_a_provider_setup_failure_cannot_leave_a_credential_fragment(offline, label, padding):
    """Finding 3 on the provider-setup path: the provider cannot be built and the message
    is composed from the exception's own text."""
    quoted = "y" * padding + TRUNCATION_MARKER + " while opening the provider"
    doubles = Doubles()
    doubles.provider_error = LLMError(quoted, retryable=False)
    h = build(doubles=doubles, secrets=(TRUNCATION_MARKER,))
    offline["search"] = doubles.search

    result = h.run()

    assert result.kind == controller.FAILED, label
    assert TRUNCATION_MARKER not in (result.message or "")
    assert TRUNCATION_MARKER[:8] not in (result.message or ""), f"{label}: a fragment survived"


@pytest.mark.parametrize(
    ("label", "padding"),
    [("before the boundary", 100), ("crossing the boundary", 287), ("after the boundary", 320)],
)
def test_an_unexpected_pipeline_failure_cannot_leave_a_credential_fragment(
    offline, monkeypatch, label, padding
):
    """Finding 3 on the controller's own backstop: an exception the pipeline does not
    handle, whose text quotes a configured credential."""
    quoted = "z" * padding + TRUNCATION_MARKER + " from somewhere inside the pipeline"
    h = build(secrets=(TRUNCATION_MARKER,))
    offline["search"] = h.doubles.search

    def explode(*a, **kw):
        raise RuntimeError(quoted)

    monkeypatch.setattr(research_pipeline, "run_research", explode)

    result = h.run()

    assert result.kind == controller.FAILED, label
    assert TRUNCATION_MARKER not in (result.message or "")
    assert TRUNCATION_MARKER[:8] not in (result.message or ""), f"{label}: a fragment survived"


def test_several_configured_credentials_in_one_exception_are_all_removed(offline):
    """Finding 3. Every credential this process holds is replaced, not only the first, and
    not only the one belonging to this session."""
    server, token, personal = (
        "sk-server-synthetic-marker-000000000",
        "hf_syntheticmarkertokenvalue00000",
        FAKE_KEY,
    )
    quoted = f"rejected: gemini={server} hf={token} personal={personal}"
    h = build(secrets=(server, token), personal_key=personal)
    offline["search"] = h.doubles.search

    message = h.controller._safe(RuntimeError(quoted), personal)

    for name, value in [("server key", server), ("HF token", token), ("personal key", personal)]:
        assert value not in message, f"the {name} survived"
        assert value[:8] not in message, f"a fragment of the {name} survived"


def test_a_classified_failures_structured_metadata_keeps_no_credential(offline):
    """Finding 3. ``reason`` and ``quota_id`` are copied from the error envelope and were
    never sanitized, so a credential quoted in either stayed in this session's failure
    record. ``repr`` hides ``detail``, so each field is inspected by name.

    Reproduced before the correction: both fields still held the marker after sanitization.
    """
    body = json.loads(
        json.dumps(load("synthetic", "429-daily-quota-failure.json")).replace(
            "GenerateRequestsPerDayPerProjectPerModel-FreeTier",
            f"GenerateRequestsPerDay-{STRUCTURED_MARKER}",
        )
    )
    body["error"]["details"][1]["reason"] = f"RATE_LIMIT_{STRUCTURED_MARKER}"
    failure = classify(APIError(429, body))
    assert STRUCTURED_MARKER in failure.reason and STRUCTURED_MARKER in failure.quota_id, (
        "the fixture does not actually carry the marker into the structured fields"
    )

    error = LLMError(failure.message, retryable=failure.retryable, failure=failure)
    h = build(doubles=Doubles(responses=[error]), hosted=True, secrets=(STRUCTURED_MARKER,))
    offline["search"] = h.doubles.search

    result = h.run()

    assert result.status == "llm_error", "the provider was not reached"
    stored = h.store.load(result.key)
    recorded = stored.failure.failure
    for field in ("reason", "quota_id", "message", "detail"):
        value = getattr(recorded, field) or ""
        assert STRUCTURED_MARKER not in value, f"the marker survived in {field}"
    # The classification itself is untouched: this is a replacement, not a reclassification.
    assert recorded.kind == failure.kind == "daily_quota"
    assert recorded.retryable == failure.retryable
    assert recorded.resets_at == failure.resets_at
    assert recorded.shows_reset_time, "the reset information was lost"


def test_a_diagnostic_already_truncated_upstream_is_dropped_rather_than_kept_in_part(offline):
    """Finding 3. ``ApiFailure.detail`` reaches this boundary already redacted and
    truncated, so a credential cut at that bound leaves a fragment this application cannot
    remove. The optional diagnostic is dropped instead; nothing else about the failure is.
    """
    cut = redact("w" * 290 + TRUNCATION_MARKER, 300)
    assert TRUNCATION_MARKER not in cut and TRUNCATION_MARKER[:8] in cut, (
        "the fixture does not actually reproduce a cut through the credential"
    )
    failure = replace(llm_failure("503-unavailable.json").failure, detail=cut)
    error = LLMError(failure.message, retryable=failure.retryable, failure=failure)
    h = build(doubles=Doubles(responses=[error]), hosted=True, secrets=(TRUNCATION_MARKER,))
    offline["search"] = h.doubles.search

    result = h.run()

    recorded = h.store.load(result.key).failure.failure
    assert recorded.detail is None, "a partial credential was kept as a diagnostic"
    assert recorded.kind == failure.kind and recorded.retryable == failure.retryable
    # An ordinary bounded diagnostic is still kept.
    ordinary = replace(failure, detail="an ordinary bounded diagnostic")
    keeper = access.FailureRecorder(None, None, None, extra_secrets=(TRUNCATION_MARKER,))
    assert keeper.sanitize_detail(ordinary.detail) == "an ordinary bounded diagnostic"


@pytest.mark.parametrize(
    ("scope", "personal_key", "secrets"),
    [
        ("personal", TRUNCATION_MARKER, ()),
        ("server gemini", None, ("sk-server-synthetic-marker-000000000",)),
        ("hugging face", None, ("hf_syntheticmarkertokenvalue00000",)),
    ],
)
def test_every_credential_scope_is_removed_at_the_truncation_boundary(
    offline, scope, personal_key, secrets, capsys
):
    """Finding 3 across the credential scopes, on the ordinary typed ``LLMError`` path that
    the previous round corrected: that fix stays, and the ordering fix joins it."""
    secret = personal_key or secrets[0]
    quoted = "q" * 287 + secret + " during generation"
    failure = llm_failure("503-unavailable.json").failure
    error = LLMError(quoted, retryable=failure.retryable, failure=replace(failure, detail=quoted))
    h = build(
        doubles=Doubles(responses=[error]),
        hosted=True,
        personal_key=personal_key,
        secrets=secrets,
    )
    offline["search"] = h.doubles.search

    result = h.run(mode=PERSONAL if personal_key else LIVE)

    assert result.requests_sent >= 1, "no request was made: nothing was sanitized"
    assert result.status == "llm_error"
    for surface, text in _surfaces(h, result, secret).items():
        assert secret not in text, f"{scope}: the credential reached the {surface}"
        assert secret[:8] not in text, f"{scope}: a fragment reached the {surface}"
    captured = capsys.readouterr()
    for stream, text in [("stdout", captured.out), ("stderr", captured.err)]:
        assert secret[:8] not in text, f"{scope}: a fragment reached {stream}"
    assert len(h.hosting.cache) == 0, "a failed report entered the shared cache"


# --- the remaining coverage gaps the second review round named


def test_the_configured_hugging_face_token_reaches_the_sanitization_boundary(offline, monkeypatch):
    """The application reads its Hugging Face token as ``hosting_mode.HF_TOKEN_NAME``, and
    the controller is given ``app.resources.secret_values`` to read it with.

    The earlier credential test set ``HUGGINGFACEHUB_API_TOKEN`` -- which this application
    does not read -- and handed the value to the controller directly, so it proved the
    scrubbing but not the configuration path. This test configures ``HF_TOKEN`` and uses
    the real reader, so the value has to travel the whole way on its own.
    """
    secret = "hf_syntheticmarkertokenvalue00000"
    for name in (*hosting_mode.GEMINI_KEY_NAMES, hosting_mode.HF_TOKEN_NAME):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(hosting_mode.HF_TOKEN_NAME, secret)
    assert resources.secret_values() == [secret], (
        "the configured token is not what the application reads"
    )

    quoted = "q" * 287 + secret + " while generating"
    failure = llm_failure("503-unavailable.json").failure
    error = LLMError(quoted, retryable=failure.retryable, failure=replace(failure, detail=quoted))
    harness = build(doubles=Doubles(responses=[error]), hosted=True)
    # The real reader, not a value handed in: this is the configuration path under test.
    harness.controller.resources = replace(
        harness.controller.resources, secret_values=resources.secret_values
    )
    offline["search"] = harness.doubles.search

    result = harness.run()

    assert result.requests_sent >= 1, "no request was made: nothing was sanitized"
    assert result.status == "llm_error"
    for surface, text in _surfaces(harness, result, secret).items():
        assert secret not in text, f"the configured HF_TOKEN reached the {surface}"
        assert secret[:8] not in text, f"a fragment of the HF_TOKEN reached the {surface}"


def test_a_cache_eligible_shared_request_that_fails_leaves_the_shared_cache_empty(offline):
    """A predefined suggested question, in hosted shared mode, with the approved settings:
    exactly the request this deployment *would* cache. When the provider fails, the failed
    report stays in this session and never reaches the cache other sessions read."""
    failure = llm_failure("503-unavailable.json")
    harness = build(doubles=Doubles(responses=[failure]), hosted=True)
    offline["search"] = harness.doubles.search

    # The request really is cache-eligible: it is a suggestion, on the shared key, with the
    # approved settings. Nothing but the failure keeps it out of the cache.
    assert harness.controller.cache_identity(SUGGESTION, harness.settings()) is not None

    result = harness.run(SUGGESTION)

    assert result.requests_sent >= 1, "the provider was never reached"
    assert result.status == "llm_error", "the failure did not actually happen"
    assert harness.store.load(result.key) is not None, "the failed report left this session"
    assert len(harness.hosting.cache) == 0, "a failed report entered the shared cache"
    # A second session asking the same question is not served the failure either.
    other = build(hosted=True, hosting=harness.hosting)
    offline["search"] = other.doubles.search
    assert other.controller.serve_cached(SUGGESTION, other.settings()) is None


# ------------------------- H. the corrections of the third Phase 7B review round
#
# Three defects, each reproduced against 688b981 before it was corrected:
#
# 1. A provider diagnostic shortened *before* this application received it could leave a
#    credential fragment behind that replacing whole values cannot find.
# 2. ``access.safe_message`` collapsed whitespace before it replaced the known values,
#    which rewrites a credential holding a tab or a run of spaces into a shape the stored
#    value no longer matches.
# 3. ``settings=None`` and a settings field named by something other than text still raised
#    ``TypeError`` out of the controller.


# --- finding 11: a diagnostic that was already truncated upstream


#: Exactly 32 characters, of no recognised credential shape, so a cut can be placed at
#: every one of the 31 positions that leaves a partial value behind. Its length is used
#: arithmetically below and is asserted rather than assumed.
UPSTREAM_MARKER = "SYNTHSECRETabcdefghijklmnopqrstu"
MARKER_LEN = 32
assert len(UPSTREAM_MARKER) == MARKER_LEN

#: Text that appears nowhere in an ordinary report, written immediately **before** the
#: marker, so a one- or two-character fragment of it can be told apart from a coincidence:
#: the letter ``S`` on its own occurs all over ordinary prose.
#:
#: Only an opening frame. An earlier version of these tests wrapped the marker in
#: ``ZQXJV{}VJXQZ`` and looked for the whole wrapper, which cannot survive by
#: construction: cutting through the credential removes everything after it, the closing
#: half included. The detector found none of the fragments that were deliberately there,
#: so the assertions passed without testing anything. The fix is in
#: :func:`_fragments_in`, which now looks for the opening frame followed by a beginning of
#: the marker, and in :func:`upstream_padding`, which positions the cut exactly.
OPEN_FRAME = "ZQXJV"
#: ``src.models.llm._short``: what the provider bounds an SDK exception to before it
#: composes its own message around it.
PROVIDER_DIAGNOSTIC_LIMIT = 160


class _RaisingText:
    """A provider response whose ``text`` property raises, as a blocked response does."""

    def __init__(self, message: str) -> None:
        self._message = message
        self.candidates: list = []
        self.model_version = "gemini-offline-fake"
        self.usage_metadata = None

    @property
    def text(self) -> str:
        raise ValueError(self._message)


class FakeGenaiClient:
    """An offline stand-in for ``genai.Client``, injected into the real provider.

    No SDK, no transport, no network and no credential: ``generate_content`` returns an
    object and never leaves this process. The point of using the **real**
    :class:`~src.models.llm.GeminiProvider` around it is that the provider's own
    composition and its own 160-character bound are what the test is about. A pre-made
    ``LLMError`` would skip exactly the truncation being tested.
    """

    def __init__(self, message: str) -> None:
        self.message = message
        self.calls = 0
        outer = self

        class _Models:
            def generate_content(self, **kwargs):
                outer.calls += 1
                return _RaisingText(outer.message)

        self.models = _Models()


def _with_gemini(harness: Harness, message: str, secrets: tuple[str, ...]) -> list:
    """Point ``harness`` at the real provider over an offline client.

    Returns the **clients**, not the providers: a personal provider is closed when the
    request ends, which drops its client, so the clients are what a test can still ask
    whether the provider path was really reached.
    """
    clients: list[FakeGenaiClient] = []

    def make(*_a, **_kw):
        client = FakeGenaiClient(message)
        clients.append(client)
        return GeminiProvider(model_id="gemini-offline-fake", client=client)

    harness.controller.resources = replace(
        harness.controller.resources,
        provider=lambda name, model: make(),
        personal_provider=lambda model, api_key: make(),
        secret_values=lambda: list(secrets),
    )
    return clients


def upstream_padding(prefix_len: int, limit: int = PROVIDER_DIAGNOSTIC_LIMIT) -> int:
    """Characters to write before the frame so that exactly ``prefix_len`` of the marker
    is left on the near side of a cut at ``limit``.

    ``redact`` keeps the first ``limit`` characters, so the marker has to begin at
    ``limit - prefix_len``, and the opening frame takes the places just before it.
    """
    return limit - len(OPEN_FRAME) - prefix_len


def upstream_text(prefix_len: int, limit: int = PROVIDER_DIAGNOSTIC_LIMIT) -> str:
    """Untrusted text whose cut at ``limit`` falls ``prefix_len`` characters into the
    marker."""
    padding = upstream_padding(prefix_len, limit)
    assert padding >= 0, f"a {prefix_len}-character prefix does not fit before {limit}"
    return "p" * padding + OPEN_FRAME + UPSTREAM_MARKER + " and some trailing detail"


def _fragments_in(text: str, marker: str = UPSTREAM_MARKER) -> list[int]:
    """The lengths of every beginning of ``marker`` that survives behind the opening frame.

    Only the opening frame is required. Truncating through the credential removes
    everything after the surviving characters, so a closing frame can never be there to
    find -- which is exactly how an earlier version of this helper came to report nothing
    while fragments were plainly present.
    """
    return [n for n in range(1, len(marker) + 1) if OPEN_FRAME + marker[:n] in text]


def _assert_withheld(harness, result, secret, label, extra=()):
    """Every assertion the withheld-diagnostic correction has to satisfy, in one place."""
    assert result.status == "llm_error", f"{label}: the report is not a provider failure"
    stored = harness.store.load(result.key)
    assert stored is not None, f"{label}: no failed report was stored in the session"

    error = result.report.generation.error or ""
    assert error == access.WITHHELD_DIAGNOSTIC, f"{label}: the provider's own text was kept"
    assert stored.failure is not None, f"{label}: no failure was recorded"
    assert stored.failure.message == access.WITHHELD_DIAGNOSTIC, (
        f"{label}: the recorded failure message is not the withheld description"
    )
    # The optional raw diagnostic of a classified failure goes the same way.
    if stored.failure.failure is not None:
        assert stored.failure.failure.detail is None, (
            f"{label}: a shortened classified diagnostic was kept"
        )

    surfaces = _surfaces(harness, result, secret)
    # The summary and both real exports carry the withheld description, not a cleaned-up
    # version of the provider's text: an empty or missing surface would prove nothing.
    for name in ("summary", "markdown export", "json export"):
        assert access.WITHHELD_DIAGNOSTIC in surfaces[name], (
            f"{label}: the withheld description is missing from the {name}"
        )
    assert "ppppp" not in surfaces["json export"], f"{label}: the diagnostic reached the export"

    for name, text in [*surfaces.items(), *extra]:
        assert secret not in text, f"{label}: the whole marker reached the {name}"
        found = _fragments_in(text)
        assert found == [], f"{label}: fragments of lengths {found} reached the {name}"


@pytest.mark.parametrize("prefix_len", range(1, MARKER_LEN), ids=lambda n: f"prefix-{n}")
@pytest.mark.parametrize("mode", [LIVE, PERSONAL], ids=["shared", "personal"])
def test_a_diagnostic_the_provider_shortened_reaches_no_surface(
    offline, caplog, capsys, prefix_len, mode
):
    """Finding 11, the defect itself, through the real provider, at every cut position.

    ``GeminiProvider`` composes ``"Gemini returned no text (...): <diagnostic>"`` around
    text its own ``_short`` has already bounded to 160 characters, and that ``LLMError``
    carries no classified failure, so nothing examined it for a cut. Reproduced before the
    correction: a marker across that bound left characters of itself in the report summary,
    ``generation.error``, the stored failure message and both exports, in the shared and
    the personal scope alike. The whole value was removed correctly, which is why replacing
    whole values is not enough on its own.

    The padding is computed from the provider's limit, the opening frame and the prefix
    wanted, so every one of the 31 partial lengths is placed deliberately rather than
    hoped for -- and the positive control below proves the fragment really is in the text
    the application receives before it sanitizes anything.
    """
    secret = UPSTREAM_MARKER
    personal = mode == PERSONAL
    inner = upstream_text(prefix_len)
    label = f"{mode} prefix {prefix_len}"

    # Positive control. This is what the provider hands over: the opening frame, exactly
    # ``prefix_len`` characters of the marker, then the mark that says the rest was cut.
    wanted = OPEN_FRAME + secret[:prefix_len]
    received = f"Gemini returned no text (None): {redact(ValueError(inner), 160)}"
    assert received.endswith(wanted + access.TRUNCATION_MARK), (
        f"{label}: the fixture does not actually cut through the credential"
    )
    assert secret not in received, f"{label}: the whole value was not cut at all"
    # Every shorter beginning is a substring of the surviving one, so the detector should
    # report 1..prefix_len. What matters is that it reports the *longest* one at all: the
    # version of this helper that demanded a closing frame reported nothing here.
    assert _fragments_in(received) == list(range(1, prefix_len + 1)), (
        f"{label}: the detector does not see the fragment that is plainly there — "
        f"it reports {_fragments_in(received)}"
    )

    harness = build(
        hosted=True,
        personal_key=secret if personal else None,
        secrets=() if personal else (secret,),
    )
    offline["search"] = harness.doubles.search
    clients = _with_gemini(harness, inner, () if personal else (secret,))

    result = harness.run(SUGGESTION, mode=mode)

    # The real provider path was reached: a provider was built and it called its client.
    assert clients, f"{label}: no provider was built, so nothing was sanitized"
    assert clients[0].calls == 1, f"{label}: the provider never called its client"
    assert result.requests_sent >= 1, f"{label}: no attempt was counted"

    captured = capsys.readouterr()
    _assert_withheld(
        harness,
        result,
        secret,
        label,
        extra=[
            ("result message", result.message or ""),
            ("logs", caplog.text),
            ("stdout", captured.out),
            ("stderr", captured.err),
        ],
    )
    assert len(harness.hosting.cache) == 0, f"{label}: a failed report entered the shared cache"


@pytest.mark.parametrize("mode", [LIVE, PERSONAL], ids=["shared", "personal"])
def test_a_shortened_classified_diagnostic_is_dropped_from_the_failure_and_the_pause(offline, mode):
    """Finding 14. ``ApiFailure.detail`` is built by the classifier as
    ``redact(raw_message)``, bounded at 200 characters, so a credential across that bound
    leaves a beginning behind there too.

    Reproduced before the correction, with the real provider over an offline client raising
    a classified HTTP 429: prefix lengths **1 to 7** stayed in the stored
    ``failure.detail``, and in the personal scope the same diagnostic stayed in the quota
    pause the classification sets. Lengths of 8 and over were already removed, which is the
    point -- the earlier test asked whether at least eight characters survived, and seven
    characters of a key are still seven characters of a key.

    Both fields are read by name: ``repr`` hides ``detail`` deliberately.
    """
    secret = UPSTREAM_MARKER
    personal = mode == PERSONAL
    found: list[int] = []
    for prefix_len in range(1, MARKER_LEN):
        body = json.loads(json.dumps(load("synthetic", "429-daily-quota-failure.json")))
        body["error"]["message"] = upstream_text(prefix_len, api_errors.MAX_MESSAGE)
        classified = classify(APIError(429, body))
        wanted = OPEN_FRAME + secret[:prefix_len]
        assert classified.detail.endswith(wanted + access.TRUNCATION_MARK), (
            f"prefix {prefix_len}: the classifier did not cut through the credential"
        )
        assert classified.kind == "daily_quota", "the fixture stopped being a quota failure"

        error = LLMError(classified.message, retryable=classified.retryable, failure=classified)
        harness = build(
            doubles=Doubles(responses=[error]),
            hosted=True,
            personal_key=secret if personal else None,
            secrets=() if personal else (secret,),
        )
        offline["search"] = harness.doubles.search

        result = harness.run(SUGGESTION, mode=mode)

        assert result.requests_sent >= 1, "the provider was not reached"
        assert result.status == "llm_error"
        recorded = harness.store.load(result.key).failure.failure
        if recorded.detail and wanted in recorded.detail:
            found.append(prefix_len)
        pause = harness.state.get("pauses", {}).get(access.PERSONAL_SCOPE)
        if pause is not None and pause.failure.detail and wanted in pause.failure.detail:
            found.append(prefix_len)

        # The classification itself is untouched: this drops a diagnostic, nothing else.
        assert recorded.detail is None, f"prefix {prefix_len}: the cut diagnostic was kept"
        assert recorded.kind == "daily_quota"
        assert recorded.retryable == classified.retryable
        assert recorded.resets_at == classified.resets_at
        assert recorded.shows_reset_time, "the reset information was lost"
        assert recorded.message == classified.message, "an allowlisted message was replaced"
        if personal:
            assert pause is not None, "the personal quota pause was not set"
            assert pause.failure.detail is None, "the pause kept the cut diagnostic"
            assert harness.hosting.shared_pause.current() is None, (
                "a personal failure paused the shared scope"
            )
        else:
            assert pause is None, "a shared failure paused the personal scope"
            assert harness.hosting.shared_pause.current() is not None, (
                "the shared quota pause was not set"
            )
    assert found == [], f"{mode}: fragments of lengths {found} survived"


def test_an_ordinary_classified_diagnostic_that_was_not_cut_is_kept(offline):
    """Finding 14 must not throw away a safe diagnostic. One short enough not to be cut is
    kept, with every known value still replaced."""
    body = json.loads(json.dumps(load("synthetic", "429-daily-quota-failure.json")))
    body["error"]["message"] = "the project's quota for the day is exhausted"
    classified = classify(APIError(429, body))
    assert not classified.detail.endswith(access.TRUNCATION_MARK), "the fixture was cut"
    error = LLMError(classified.message, retryable=classified.retryable, failure=classified)
    harness = build(doubles=Doubles(responses=[error]), hosted=True, secrets=(UPSTREAM_MARKER,))
    offline["search"] = harness.doubles.search

    result = harness.run(SUGGESTION)

    recorded = harness.store.load(result.key).failure.failure
    assert recorded.detail == classified.detail, "a safe diagnostic was dropped"
    assert "quota for the day is exhausted" in recorded.detail
    assert recorded.kind == "daily_quota" and recorded.shows_reset_time


def test_an_ordinary_response_text_failure_is_still_reported(offline):
    """Finding 11 must not silence an ordinary diagnostic. A provider failure whose text
    quotes no credential and was short enough not to be cut is reported as it was."""
    harness = build(hosted=True, secrets=("an-unrelated-synthetic-secret-00",))
    offline["search"] = harness.doubles.search
    _with_gemini(harness, "the response had no text part", ("an-unrelated-synthetic-secret-00",))

    result = harness.run(SUGGESTION)

    assert result.status == "llm_error"
    error = result.report.generation.error or ""
    assert "Gemini returned no text" in error, "an ordinary provider diagnostic was lost"
    assert access.WITHHELD_DIAGNOSTIC not in error, "a diagnostic was withheld needlessly"


def test_a_diagnostic_the_provider_shortened_is_withheld_in_one_fixed_description(offline):
    """Finding 11's replacement is a fixed description, not a cleaned-up version of the
    text: there is nothing left of the provider's diagnostic to read."""
    secret = UPSTREAM_MARKER
    harness = build(hosted=True, secrets=(secret,))
    offline["search"] = harness.doubles.search
    _with_gemini(harness, upstream_text(15), (secret,))

    result = harness.run(SUGGESTION)

    stored = harness.store.load(result.key)
    assert stored.failure.message == access.WITHHELD_DIAGNOSTIC
    assert (result.report.generation.error or "") == access.WITHHELD_DIAGNOSTIC
    assert "ppppp" not in (result.report.generation.error or ""), "the diagnostic was kept"


def test_a_classified_api_failure_keeps_its_own_allowlisted_message(offline):
    """Finding 11 must leave a recognized classification exactly as it was: its message is
    composed by the classifier from an allowlist and was never truncated."""
    failure = llm_failure("429-daily-quota-failure.json").failure
    error = LLMError(failure.message, retryable=failure.retryable, failure=failure)
    harness = build(doubles=Doubles(responses=[error]), hosted=True, personal_key=FAKE_KEY)
    offline["search"] = harness.doubles.search

    result = harness.run(mode=PERSONAL)

    recorded = harness.store.load(result.key).failure
    assert recorded.message == failure.message, "an allowlisted message was replaced"
    assert access.WITHHELD_DIAGNOSTIC not in recorded.message
    assert recorded.failure.kind == "daily_quota"
    assert recorded.failure.retryable == failure.retryable
    assert recorded.failure.resets_at == failure.resets_at
    assert recorded.failure.shows_reset_time, "the reset information was lost"
    # The quota pause the classification sets still happens.
    assert access.active_pause(harness.state["pauses"], access.PERSONAL_SCOPE) is not None


def test_a_hosting_limit_keeps_its_reason_through_the_boundary(offline):
    """Finding 11 must not disturb this application's own limits: a ``HostingLimit`` is an
    ``LLMError`` too, and its ``reason`` is what the interface renders."""
    harness = build(hosted=True, shared_daily_requests=1, secrets=(UPSTREAM_MARKER,))
    offline["search"] = harness.doubles.search
    assert harness.hosting.budget.reserve(), "the day's one request should be available"

    result = harness.run(SUGGESTION)

    assert result.kind == controller.REFUSED
    assert result.notice is not None and result.notice.kind == "hosting_budget"
    assert harness.doubles.providers == [], "a provider was built after the budget ran out"


# --- finding 12: known values are replaced before the text is normalized


@pytest.mark.parametrize(
    ("label", "secret"),
    [
        ("a tab", "SYNTHSECRET\tWITH\tTABS\tvalue0"),
        ("runs of spaces", "SYNTHSECRET  WITH  RUNS  value0"),
        ("a newline", "SYNTHSECRET\nACROSS\nLINES\nvalue0"),
        ("mixed whitespace", "SYNTHSECRET \t\n MIXED \t value0"),
    ],
)
def test_a_credential_holding_whitespace_is_replaced_in_both_its_shapes(label, secret):
    """Finding 12. ``safe_message`` collapsed whitespace before it replaced the known
    values, so a credential holding a tab or a run of spaces arrived at the diagnostic in a
    normalized shape the stored value no longer matched.

    Reproduced before the correction: the exact value was gone, but
    ``SYNTHSECRET WITH TABS value0`` was there in full.
    """
    normalized = " ".join(secret.split())
    assert normalized != secret, "the fixture must actually change under normalization"

    message = access.safe_message(f"the upstream said {secret} and stopped", [secret])

    assert secret not in message, f"{label}: the credential survived"
    assert normalized not in message, f"{label}: the credential survived in normalized form"
    assert "[redacted]" in message, f"{label}: nothing was replaced at all"
    assert "the upstream said" in message, "the surrounding text was lost"


def test_a_credential_holding_whitespace_reaches_no_report_surface(offline):
    """Finding 12 through a whole generation, not only the helper."""
    secret = "SYNTHSECRET\tWITH\tTABS\tvalue0"
    quoted = f"rejected: key={secret} (see the docs)"
    failure = llm_failure("503-unavailable.json").failure
    error = LLMError(quoted, retryable=failure.retryable, failure=replace(failure, detail=quoted))
    harness = build(doubles=Doubles(responses=[error]), hosted=True, secrets=(secret,))
    offline["search"] = harness.doubles.search

    result = harness.run()

    assert result.requests_sent >= 1 and result.status == "llm_error"
    normalized = " ".join(secret.split())
    for name, text in _surfaces(harness, result, secret).items():
        assert secret not in text, f"the credential reached the {name}"
        assert normalized not in text, f"its normalized form reached the {name}"


# --- finding 13: the settings container itself


@pytest.mark.parametrize(
    ("label", "settings"),
    [
        ("none at all", None),
        ("a list of pairs", [("k", 12)]),
        ("a string", "k=12"),
        ("an integer", 7),
        ("a field named by an integer", {0: 1, **dict(limits.APPROVED_SETTINGS)}),
        (
            "string and integer field names mixed",
            {**dict(limits.APPROVED_SETTINGS), 7: "x", "model": "mock-model"},
        ),
    ],
)
def test_a_settings_container_this_application_cannot_read_is_refused(offline, label, settings):
    """Finding 13. Reproduced before the correction: ``settings=None`` raised
    ``TypeError: 'NoneType' object is not iterable``, and a field name that is not text
    raised ``TypeError: sequence item 0: expected str instance, int found`` from the join
    that builds the refusal message. The container is now judged before anything iterates,
    converts, sorts, joins, hashes or serializes it.
    """
    h = hosted_harness(offline)

    result = h.controller.run(h.controller.build_request(QUESTION, settings, LIVE))

    assert result.kind == controller.REFUSED, label
    assert result.key == "", f"{label}: a malformed request was given a key"
    _assert_nothing_was_spent(h, label)


@pytest.mark.parametrize(
    ("label", "settings"),
    [
        ("none at all", None),
        ("a string", "k=12"),
        ("a field named by an integer", {0: 1, **dict(limits.APPROVED_SETTINGS)}),
    ],
)
def test_the_public_cache_path_refuses_an_unreadable_settings_container(offline, label, settings):
    """Finding 13 on the other public path, which also stores into the session."""
    h = hosted_harness(offline)

    assert h.controller.serve_cached(SUGGESTION, settings) is None, label
    assert h.store.list() == [], f"{label}: the cache path stored a report"
    assert h.store.current_key(LIVE) is None, f"{label}: the cache path moved the pointer"


@pytest.mark.parametrize(
    ("label", "settings"),
    [
        ("none at all", None),
        ("a field named by an integer", {0: 1, **dict(limits.APPROVED_SETTINGS)}),
    ],
)
def test_an_unreadable_settings_container_never_displaces_an_existing_report(
    offline, label, settings
):
    """Finding 13. A refused request must leave a valid report, its digest and its pointer
    exactly as they were."""
    h = hosted_harness(offline)
    good = h.run(SUGGESTION)
    assert good.kind == controller.GENERATED
    before = h.store.load(good.key)
    pointer = h.store.current_key(LIVE)
    spent = h.hosting.budget.used

    bad = h.controller.run(h.controller.build_request(SUGGESTION, settings, LIVE))

    assert bad.kind == controller.REFUSED, label
    after = h.store.load(good.key)
    assert after is not None and after.report is before.report, f"{label}: the report changed"
    assert after.digest == before.digest, f"{label}: the prediction digest changed"
    assert h.store.current_key(LIVE) == pointer, f"{label}: the pointer moved"
    assert h.store.list() == [good.key], f"{label}: another slot was occupied"
    assert h.hosting.budget.used == spent, f"{label}: the budget was charged"


def test_a_valid_request_is_unaffected_and_its_settings_stay_read_only(offline):
    """Finding 13 must change nothing for a request this application can read."""
    h = hosted_harness(offline)

    request = h.controller.build_request(SUGGESTION, h.settings(), LIVE)

    assert h.controller.validate(request) is None
    with pytest.raises(TypeError):
        request.settings["k"] = 20
    result = h.controller.run(request)
    assert result.kind == controller.GENERATED and result.report.status == "complete"
