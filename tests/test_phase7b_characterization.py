"""Phase 7B: what the application does today, pinned before the controller is extracted.

These tests exist to make a behavioural change *observable*. They run the real
``app/streamlit_app.py`` through Streamlit's ``AppTest``, drive its widgets and read its
session state and the process-wide hosting objects. Nothing here inspects source strings:
each assertion is about what the app did — how many outbound attempts a provider saw, how
much of the daily budget was spent, which session keys hold what, whether a provider was
closed.

They are written against the *gate order* and the *accounting*, which is what an extraction
of the orchestration can plausibly break, rather than against the pipeline's own output,
which ``tests/test_research_pipeline.py`` and ``tests/test_phase6b_app.py`` already cover.

The verified order is recorded in ``docs/phase7b/architecture.md``. Every outbound
dependency is an offline double, so this file makes no request and spends nothing.
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import phase6a_fixtures as fx  # noqa: E402

from app import access, content, limits, resources  # noqa: E402
from src.models.embeddings import HashingEmbedder  # noqa: E402
from src.models.llm import LLMError, MockLLMProvider  # noqa: E402
from src.pipelines.prediction_artifacts import PredictionRegistry  # noqa: E402
from tests import imported_doubles  # noqa: E402
from tests.test_phase6b_app import APP, CORPUS, _responder  # noqa: E402

BUILD = {**fx.BUILDERS, **imported_doubles.BUILDERS}
OWN_QUESTION = "Does MYC knockdown change erythroid genes in this prediction?"
SUGGESTION_LABEL, SUGGESTION = content.SUGGESTED_QUESTIONS[0]


# ----------------------------------------------------------------------------- harness


class ClosableProvider(MockLLMProvider):
    """A mock provider that records being closed, as a personal provider must be."""

    def __init__(self, **kw) -> None:
        super().__init__(**kw)
        self.closed = 0

    def close(self) -> None:
        self.closed += 1


class Doubles:
    """The offline stand-ins, and a record of everything the app asked them for."""

    def __init__(self) -> None:
        self.providers: list[MockLLMProvider] = []
        self.personal: list[ClosableProvider] = []
        self.searches: list[str] = []
        #: Raised by ``embedder`` when set, to stand for a resource that cannot be built
        #: *after* a personal provider already exists.
        self.embedder_error: BaseException | None = None
        #: Raised by ``provider`` when set, to stand for a provider that cannot be built.
        self.provider_error: BaseException | None = None
        self.responses: list | None = None

    def _make(self, cls):
        if self.responses is not None:
            return cls(responses=list(self.responses))
        return cls(responder=_responder)

    def provider(self, *a, **k) -> MockLLMProvider:
        if self.provider_error is not None:
            raise self.provider_error
        made = self._make(MockLLMProvider)
        self.providers.append(made)
        return made

    def personal_provider(self, *a, **k) -> ClosableProvider:
        made = self._make(ClosableProvider)
        self.personal.append(made)
        return made

    def embedder(self, *a, **k):
        if self.embedder_error is not None:
            raise self.embedder_error
        return HashingEmbedder(256)

    def search_fn(self, *a, **k):
        def search(query, **kw):
            self.searches.append(query)
            return list(CORPUS)

        return search

    @property
    def attempts(self) -> int:
        """Outbound attempts every provider this process built has seen, retries included."""
        return sum(len(p.calls) for p in self.providers + self.personal)


@pytest.fixture
def doubles(monkeypatch):
    """Every outbound dependency replaced, on a *local install* (not hosted)."""
    from app import hosting_mode

    d = Doubles()
    real_status = resources.live_status

    def status_with_an_sdk():
        # The providers here are doubles, so whether the Gemini SDK is installed is exactly
        # the thing that is irrelevant. Everything else about the status is left real.
        return dataclasses.replace(real_status(), sdk_installed=True)

    monkeypatch.setattr(resources, "live_status", status_with_an_sdk)
    monkeypatch.setattr(resources, "provider", d.provider)
    monkeypatch.setattr(resources, "personal_provider", d.personal_provider)
    monkeypatch.setattr(resources, "embedder", d.embedder)
    monkeypatch.setattr(hosting_mode, "bounded_search", d.search_fn)
    monkeypatch.setenv("BIOCOPILOT_RETRIEVAL", "runtime")
    monkeypatch.setenv("BIOCOPILOT_EMBEDDING_MODEL", "hashing-256")
    monkeypatch.setenv("GEMINI_API_KEY", "offline-test-double-not-a-credential")
    monkeypatch.delenv("BIOCOPILOT_HOSTED", raising=False)
    monkeypatch.delenv(limits.ENV_DISABLE_ALL, raising=False)
    monkeypatch.delenv(limits.ENV_DISABLE_SHARED, raising=False)
    monkeypatch.chdir(ROOT)
    resources.hosting.clear()  # the process-wide gate, budget, pause and cache
    yield d
    resources.hosting.clear()


@pytest.fixture
def hosted(monkeypatch, doubles):
    """The same doubles, on a hosted deployment: shared key, budget, session allowance."""
    monkeypatch.setenv("BIOCOPILOT_HOSTED", "1")
    resources.hosting.clear()
    yield doubles
    resources.hosting.clear()


@pytest.fixture
def registry(tmp_path, monkeypatch):
    """A registry holding one imported-artifact double and one synthetic fixture."""
    reg = PredictionRegistry(tmp_path)
    ids = {}
    for name in ("import_double_a", "signed_tokens_only"):
        folder = BUILD[name](tmp_path)
        ids[name] = reg.register(folder, registered_utc="2026-12-18T00:00:00Z").prediction_id
    monkeypatch.setenv("BIOCOPILOT_REGISTRY", str(tmp_path))
    monkeypatch.setenv("BIOCOPILOT_ALLOW_SYNTHETIC_PREDICTIONS", "1")
    return reg, ids


def app(mode: str = "live", timeout: int = 240):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(APP, default_timeout=timeout)
    at.query_params["mode"] = mode
    at.run()
    assert not at.exception, at.exception
    return at


def accept_terms(at):
    for box in at.checkbox:
        if box.key == "terms_box" and not box.value:
            box.check()
    return at


def ask(at, question: str = OWN_QUESTION, *, regenerate: bool = False, terms: bool = True):
    next(t for t in at.text_area if t.label == "Research question").set_value(question)
    if regenerate:
        next(c for c in at.checkbox if c.key == "regenerate").check()
    if terms:
        accept_terms(at)
    next(b for b in at.button if b.label == "Generate report").click().run()
    assert not at.exception, at.exception
    return at


def shown(at, mode: str = "live"):
    return at.session_state["reports"].get(at.session_state["current"].get(mode))


def hosting():
    return resources.hosting()


def generate_button(at):
    return next(b for b in at.button if b.label == "Generate report")


def assert_generation_unavailable(at, doubles):
    """The interface refuses to offer generation, and nothing was sent.

    ``AppTest`` will not click a disabled widget, which is itself the assertion: a browser
    user cannot either. The *server-side* refusal that backs this up — the one that runs
    when a request arrives anyway — is exercised directly in
    ``tests/test_research_controller.py``, which needs no widget.
    """
    assert generate_button(at).disabled, "the interface still offered to generate"
    assert doubles.attempts == 0
    assert doubles.searches == []
    assert at.session_state["reports"] == {}


# ------------------------------------------------- A. nothing is sent before the gates pass


def test_the_question_box_clamps_to_the_configured_limit(hosted):
    """How an over-long question is actually prevented today: Streamlit clamps the widget
    to ``max_chars`` on the server, so the app's own length check never sees one through
    the form. That check is a backstop for a request built another way, and
    ``tests/test_research_controller.py`` exercises it directly."""
    at = app()
    limit = hosting().config.max_question_chars
    box = next(t for t in at.text_area if t.label == "Research question")
    assert box.max_chars == limit

    ask(at, "x" * (limit + 50))
    report = shown(at)

    assert report is not None, "the clamped question should still have generated a report"
    assert len(report.question) <= limit, "a question longer than the limit was submitted"
    assert hosted.attempts == 1
    assert hosting().gate.active == 0, "the generation slot was not released"


def test_a_hosted_session_that_has_not_accepted_the_terms_sends_nothing(hosted):
    at = app()
    ask(at, SUGGESTION, terms=False)

    assert hosted.attempts == 0
    assert hosted.searches == []
    assert hosting().budget.used == 0
    assert at.session_state["reports"] == {}


def test_personal_mode_without_a_key_offers_no_generation_and_sends_nothing(doubles):
    at = app("personal")
    assert_generation_unavailable(at, doubles)
    assert doubles.personal == [], "a personal provider was built without a key"
    assert at.session_state["personal_key"] is None


def test_a_synthetic_fixture_is_refused_before_any_provider_or_search(doubles, registry):
    _reg, ids = registry
    at = app()
    at.selectbox[0].set_value(ids["signed_tokens_only"]).run()
    ask(at)

    assert doubles.attempts == 0
    assert doubles.searches == []
    assert at.session_state["reports"] == {}


def test_an_exhausted_daily_budget_never_reaches_the_provider(monkeypatch, hosted):
    monkeypatch.setenv(limits.ENV_SHARED_DAILY, "0")
    resources.hosting.clear()
    at = app()

    assert_generation_unavailable(at, hosted)
    assert hosting().budget.remaining == 0


def test_an_exhausted_session_allowance_refuses_a_fresh_report(monkeypatch, hosted):
    monkeypatch.setenv(limits.ENV_SESSION_SHARED, "1")
    resources.hosting.clear()
    at = app()
    ask(at, OWN_QUESTION)
    assert shown(at) is not None
    assert hosted.attempts == 1
    assert at.session_state["shared_reports_used"] == 1

    assert generate_button(at).disabled, "the allowance did not withdraw generation"
    assert hosted.attempts == 1, "the session allowance did not stop a second generation"
    assert at.session_state["shared_reports_used"] == 1


def test_a_busy_generation_slot_refuses_without_sending(hosted):
    at = app()
    assert hosting().gate.try_acquire(), "the gate should be free at the start of a test"
    try:
        ask(at, OWN_QUESTION)
        assert hosted.attempts == 0
        assert hosted.searches == []
        assert at.session_state["reports"] == {}
    finally:
        hosting().gate.release()


def test_the_administrator_switch_stops_every_key(monkeypatch, doubles):
    monkeypatch.setenv(limits.ENV_DISABLE_ALL, "1")
    at = app()
    assert_generation_unavailable(at, doubles)

    at.query_params["mode"] = "personal"
    at.run()
    assert generate_button(at).disabled, "the switch left personal generation available"


# ------------------------------------------------- B. reuse never costs a fresh generation


def test_a_session_report_is_reused_without_a_second_outbound_attempt(doubles):
    at = app()
    ask(at)
    first = shown(at)
    assert first is not None
    assert doubles.attempts == 1

    ask(at)  # the same question and settings
    assert shown(at) is first
    assert doubles.attempts == 1, "an existing session report was regenerated"


def test_explicit_regeneration_replaces_the_session_report_and_is_charged(doubles):
    at = app()
    ask(at)
    first = shown(at)
    assert doubles.attempts == 1

    ask(at, regenerate=True)
    second = shown(at)
    assert second is not first
    assert doubles.attempts == 2
    assert len(at.session_state["reports"]) == 1, "a fresh report replaces the old one"


def test_a_cached_suggestion_serves_a_second_visitor_without_charging_the_budget(hosted):
    """A shared-cache hit consumes no budget, no session allowance and no attempt."""
    first = app()
    ask(first, SUGGESTION)
    assert shown(first) is not None
    assert hosted.attempts == 1
    spent = hosting().budget.used
    assert spent >= 1

    second = app()  # a different browser session, the same process
    ask(second, SUGGESTION)
    served = shown(second)

    assert served is not None, "the cached report was not served"
    assert hosted.attempts == 1, "a cached report cost an outbound attempt"
    assert hosting().budget.used == spent, "a cached report cost daily budget"
    assert second.session_state["shared_reports_used"] == 0
    key = second.session_state["current"]["live"]
    assert key in second.session_state["served"], "no cache-serving record was kept"


def test_the_session_allowance_is_charged_only_on_a_hosted_deployment(doubles):
    at = app()
    ask(at)
    assert doubles.attempts == 1
    assert at.session_state["shared_reports_used"] == 0, "a local install has no allowance"


# ------------------------------------------------- C. accounting, retries and cleanup


def test_every_outbound_attempt_is_counted_including_a_retry_after_invalid_output(doubles):
    """The pipeline re-asks once after unusable structured output; both attempts count."""
    doubles.responses = ["not json at all", "still not json"]
    at = app()
    ask(at)

    report = shown(at)
    assert report is not None and report.status == "invalid_output"
    assert doubles.attempts == 2, "the retry was not counted as a separate attempt"


def test_a_provider_that_cannot_be_built_charges_no_generation_and_runs_no_search(doubles):
    doubles.provider_error = LLMError("the provider could not be built in this test")
    at = app()
    before = at.session_state["generation_count"]
    ask(at)

    assert at.session_state["generation_count"] == before, "a failed setup counted a generation"
    assert doubles.searches == [], "retrieval ran after the provider failed to build"
    assert at.session_state["reports"] == {}


def test_a_personal_provider_is_closed_after_a_successful_request(doubles):
    at = app("personal")
    next(t for t in at.text_input if t.label == "Your Gemini API key").input("AIza" + "p" * 35)
    next(b for b in at.button if b.label == "Use this key for this session").click().run()
    ask(at)

    assert shown(at, "personal") is not None
    assert len(doubles.personal) == 1
    assert doubles.personal[0].closed == 1, "the personal provider was not closed"
    assert doubles.providers == [], "a personal request used the shared provider"


def test_a_personal_provider_is_closed_when_a_later_resource_fails(doubles):
    """The provider exists before the embedder is built, so it must be closed anyway."""
    doubles.embedder_error = RuntimeError("the embedding model could not be loaded")
    at = app("personal")
    next(t for t in at.text_input if t.label == "Your Gemini API key").input("AIza" + "q" * 35)
    next(b for b in at.button if b.label == "Use this key for this session").click().run()
    ask(at)

    assert len(doubles.personal) == 1
    assert doubles.personal[0].closed == 1, "a provider built before the failure stayed open"
    assert doubles.personal[0].calls == [], "a request was sent despite the resource failure"
    assert at.session_state["reports"] == {}


# ------------------------------------------------- D. what the session holds about a report


def test_a_stored_report_records_the_prediction_digest_it_was_made_for(doubles):
    at = app()
    ask(at)
    key = at.session_state["current"]["live"]
    digest = resources.selection(None, None, False).cache_digest()

    assert at.session_state["report_digest"][key] == digest
    assert at.session_state["reports"][key] is shown(at)
    assert at.session_state["show_intro"] is False


def test_clearing_reports_empties_reports_pointers_digests_and_serving_records(doubles):
    at = app()
    ask(at)
    assert at.session_state["reports"]
    at.run()  # the sidebar button appears on the run after a report exists

    # A failure record for some earlier request, to pin which slices the button clears.
    at.session_state["failures"]["an-earlier-request"] = access.FailureRecord(None, "kept", None)
    next(b for b in at.button if b.key == "clear_reports").click().run()
    assert not at.exception

    assert at.session_state["reports"] == {}
    assert at.session_state["current"] == {}
    assert at.session_state["report_digest"] == {}
    assert at.session_state["served"] == {}
    # Existing behaviour, recorded rather than endorsed: failure records are not cleared.
    # Nothing shows them once the pointers are gone. See docs/phase7b/limitations.md.
    assert "an-earlier-request" in at.session_state["failures"]


def test_clearing_reports_leaves_the_shared_cache_and_the_usage_counters_alone(hosted):
    at = app()
    ask(at, SUGGESTION)
    spent, used = hosting().budget.used, at.session_state["shared_reports_used"]
    cached = len(hosting().cache)
    assert cached >= 1 and spent >= 1 and used == 1
    at.run()  # the sidebar button appears on the run after a report exists

    next(b for b in at.button if b.key == "clear_reports").click().run()
    assert not at.exception

    assert at.session_state["reports"] == {}
    assert len(hosting().cache) == cached, "clearing a session emptied the shared cache"
    assert hosting().budget.used == spent, "clearing a session refunded the daily budget"
    assert at.session_state["shared_reports_used"] == used


def test_one_session_cannot_read_or_repoint_another_sessions_reports(doubles):
    a, b = app(), app()
    ask(a)
    key = a.session_state["current"]["live"]
    assert a.session_state["reports"][key] is not None

    assert b.session_state["reports"] == {}, "a new session started with another's reports"
    assert b.session_state["current"] == {}
    assert key not in b.session_state["reports"]

    # B generating its own report leaves A's pointer and report untouched.
    ask(b)
    assert b.session_state["current"]["live"] == key, "the request key is content-addressed"
    assert b.session_state["reports"][key] is not a.session_state["reports"][key]
    assert a.session_state["current"]["live"] == key
