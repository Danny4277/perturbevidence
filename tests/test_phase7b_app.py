# ruff: noqa: F811  (the harness fixtures are imported from test_phase7b_characterization)
"""Phase 7B: the application on top of the controller, through Streamlit's AppTest.

The characterization tests in ``tests/test_phase7b_characterization.py`` pinned the gate
order and the accounting before anything moved; these check what the *interface* still does
now that the orchestration sits behind ``app/controller.py`` — that a report reaches the
right tab, survives a rerun, cannot appear under another prediction's banner, and stays in
the session that made it. The harness is that file's, reused rather than copied.

Credentials used here are deliberately fake markers. No request leaves this process.
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import access, controller, report_store, resources  # noqa: E402
from src.models.api_errors import classify, redact  # noqa: E402
from src.models.llm import GeminiProvider, LLMError  # noqa: E402
from tests.test_api_errors import APIError, load  # noqa: E402
from tests.test_phase7b_characterization import (  # noqa: E402,F401  (fixtures)
    OWN_QUESTION,
    SUGGESTION,
    app,
    ask,
    doubles,
    generate_button,
    hosted,
    registry,
    shown,
)
from tests.test_research_controller import (  # noqa: E402
    OPEN_FRAME,
    UPSTREAM_MARKER,
    FakeGenaiClient,
    llm_failure,
    upstream_text,
)

#: Shaped like a Gemini key, but fabricated and used only against offline doubles.
FAKE_KEY = "AIza" + "FAKEfake" * 4 + "00"
#: A secret with no recognisable shape, to check that scrubbing is not format-bound.
ODD_SECRET = "correct horse battery staple"


def enter_key(at, value: str = FAKE_KEY):
    next(t for t in at.text_input if t.label == "Your Gemini API key").input(value)
    next(b for b in at.button if b.label == "Use this key for this session").click().run()
    assert not at.exception, at.exception
    return at


def page_text(at) -> str:
    """Everything the page rendered, as one string: markdown, captions, errors, JSON."""
    parts = []
    for group in (at.markdown, at.caption, at.error, at.warning, at.info, at.success):
        parts += [str(getattr(e, "value", "")) for e in group]
    parts += [str(getattr(e, "body", "")) for e in at.json] if hasattr(at, "json") else []
    return "\n".join(parts)


def views_json(at, mode: str = "live") -> str:
    from app import views

    key = at.session_state["current"][mode]
    return views.export_json(at.session_state["reports"][key], at.session_state["served"].get(key))


def exports(at, mode: str = "live") -> str:
    """Both download payloads, built exactly as the download buttons build them.

    **The mode matters.** A caller that leaves it at the default while the report is in
    the personal mode gets no report at all, and an empty string contains no credential,
    so a sanitization test would pass without having inspected anything. This refuses to
    return an empty payload instead: a surface that does not exist is a broken test, not
    a clean one.
    """
    from app import views

    key = at.session_state["current"].get(mode)
    assert key is not None, (
        f"no current report in the {mode!r} mode: there is nothing to export, and an "
        f"empty export is not evidence of anything"
    )
    report = at.session_state["reports"][key]
    served = at.session_state["served"].get(key)
    payloads = [views.export_markdown(report, "", served), views.export_json(report, served)]
    assert all(p.strip() for p in payloads), f"an export in the {mode!r} mode came out empty"
    json.loads(payloads[1])  # parseable, so what is compared below is real content
    return "\n".join(payloads)


# ------------------------------------------------------------- 1. reports reach the page


def test_the_historical_example_still_renders_without_any_provider(doubles):
    at = app("example")
    text = page_text(at)

    assert doubles.providers == [] and doubles.personal == []
    assert text.strip(), "the example mode rendered nothing"
    assert at.tabs, "the report tabs are missing"


def test_a_generated_report_reaches_the_report_tab(doubles):
    at = app()
    ask(at)
    report = shown(at)
    assert report is not None and report.status == "complete"

    at.run()  # the ordinary rerun that follows, with the report already in the session
    text = page_text(at)
    assert report.summary in text, "the report's own summary is not on the page"
    assert shown(at) is report


def test_the_publications_tab_shows_the_reports_own_evidence(doubles):
    at = app()
    ask(at)
    report = shown(at)
    at.run()

    text = page_text(at) + exports(at)
    titles = {e.title for e in report.evidence if getattr(e, "title", None)}
    assert titles, "the generated report carries no titled evidence"
    assert any(title in text for title in titles)


def test_a_report_survives_an_ordinary_rerun_without_regenerating(doubles):
    at = app()
    ask(at)
    report = shown(at)
    assert doubles.attempts == 1

    for _ in range(3):
        at.run()
        assert not at.exception

    assert shown(at) is report, "a rerun lost the report"
    assert doubles.attempts == 1, "a rerun regenerated the report"


def test_both_exports_carry_the_generated_report(doubles):
    at = app()
    ask(at)
    report = shown(at)
    at.run()

    payloads = exports(at)
    assert report.summary in payloads, "an export lost the report"
    assert report.question in payloads
    assert json.loads(views_json(at))["question"] == report.question


# ------------------------------------------------------------- 2. fresh generation


def test_asking_the_same_question_again_reuses_the_session_report(doubles):
    at = app()
    ask(at)
    first = shown(at)
    ask(at)
    assert shown(at) is first
    assert doubles.attempts == 1


def test_an_explicit_fresh_report_replaces_the_previous_one(doubles):
    at = app()
    ask(at)
    first = shown(at)
    ask(at, regenerate=True)
    second = shown(at)

    assert second is not first
    assert doubles.attempts == 2
    assert list(at.session_state["reports"]) == [at.session_state["current"]["live"]]


# ------------------------------------------------------------- 3. prediction identity


def test_switching_predictions_cannot_display_the_other_predictions_report(doubles, registry):
    _reg, ids = registry
    at = app()
    ask(at)
    reference_report = shown(at)
    assert reference_report is not None

    at.selectbox[0].set_value(ids["import_double_a"]).run()
    assert not at.exception
    assert shown(at) is None, "another prediction's report was shown under this banner"
    assert reference_report in at.session_state["reports"].values(), (
        "the earlier report should stay in the session, just not on show"
    )
    text = page_text(at)
    assert reference_report.summary not in text


def test_a_report_made_for_a_replaced_artifact_stops_being_current(doubles):
    """The store's digest check, exercised through the running application."""
    at = app()
    ask(at)
    key = at.session_state["current"]["live"]
    assert at.session_state["report_digest"][key]

    at.session_state["report_digest"][key] = "a-digest-from-another-artifact"
    at.run()

    assert at.session_state["current"] == {}, "a stale pointer survived verification"
    assert key in at.session_state["reports"]


def test_a_prediction_that_cannot_be_verified_stops_the_application(doubles, monkeypatch):
    from src.pipelines.prediction_selection import PredictionSelectionError

    at = app()
    ask(at)
    assert shown(at) is not None

    def refuse(*a, **k):
        raise PredictionSelectionError("the artifact's checksum does not match its manifest")

    monkeypatch.setattr(resources, "selection", refuse)
    at.run()

    assert not at.exception, "verification failure should stop the page, not crash it"
    assert at.session_state["current"] == {}, "a report stayed current with no verified artifact"
    assert any("could not be verified" in e.value for e in at.error)
    assert not at.tabs, "the report tabs rendered with no verified prediction"


# ------------------------------------------------------------- 4. the personal key


def test_a_personal_provider_failure_never_falls_back_to_another_provider(doubles):
    doubles.responses = [LLMError("the personal provider refused this request")]
    at = app("personal")
    enter_key(at)
    ask(at)

    assert len(doubles.personal) == 1
    assert doubles.providers == [], "a failed personal request used the shared provider"
    assert doubles.personal[0].closed == 1


def test_a_personal_report_stays_under_the_personal_mode_pointer(doubles):
    at = app("personal")
    enter_key(at)
    ask(at)

    assert shown(at, "personal") is not None
    assert shown(at, "live") is None, "a personal report was shown as a shared one"


# ------------------------------------------------------------- 5. clearing and isolation


def test_clearing_reports_behaves_as_before(doubles):
    at = app()
    ask(at)
    assert at.session_state["reports"]
    at.run()

    next(b for b in at.button if b.key == "clear_reports").click().run()
    assert not at.exception
    assert at.session_state["reports"] == {}
    assert at.session_state["current"] == {}
    assert at.session_state["served"] == {}
    assert at.session_state["report_digest"] == {}
    assert shown(at) is None


def test_a_new_session_cannot_reach_another_sessions_private_reports(doubles):
    first = app()
    ask(first)
    report = shown(first)
    key = first.session_state["current"]["live"]

    second = app()
    assert second.session_state["reports"] == {}
    assert second.session_state["current"] == {}
    assert report.summary not in page_text(second)
    assert key not in second.session_state["reports"]


def test_a_personal_key_never_crosses_sessions(doubles):
    first = app("personal")
    enter_key(first)
    assert first.session_state["personal_key"] is not None

    second = app("personal")
    assert second.session_state["personal_key"] is None
    assert generate_button(second).disabled


# ------------------------------------------------------------- 6. credentials and privacy


def _surfaces(at, mode, caplog, capsys) -> list[str]:
    """Every surface a credential could reach, for the report on show in ``mode``.

    The exports are included only when a report exists to export. An unexpected exception
    is refused by the controller before any report is stored, so on that path there is no
    export at all -- and an empty export is never evidence of sanitization, so the
    caller's own assertion that no report was stored is what covers it.
    """
    out = [
        page_text(at),
        repr(at.session_state["reports"]),
        repr(at.session_state["failures"]),
        repr(at.session_state["served"]),
        caplog.text,
        capsys.readouterr().out,
    ]
    if at.session_state["current"].get(mode) is not None:
        out.append(exports(at, mode))
    return out


def test_a_personal_key_quoted_by_a_failure_reaches_no_visible_surface(doubles, caplog, capsys):
    """A credential in the recognised Gemini shape, held only for this session."""
    doubles.responses = [RuntimeError(f"the upstream said: {FAKE_KEY}")]
    at = app("personal")
    enter_key(at)
    ask(at)

    # An unexpected exception is the controller's backstop: it refuses before a report
    # exists, so there is deliberately nothing to export here. The typed-failure path,
    # where a report and both exports really are produced, is covered by
    # ``test_a_typed_provider_failure_leaks_no_personal_key_through_the_app``.
    assert at.session_state["reports"] == {}, "the backstop stored a report"
    for surface in _surfaces(at, "personal", caplog, capsys):
        assert FAKE_KEY not in surface, "a personal key reached a visible surface"


def test_a_formatless_server_secret_quoted_by_a_failure_is_scrubbed_too(
    doubles, monkeypatch, caplog, capsys
):
    """Scrubbing is not format-bound. The key field refuses a value of this shape, so a
    formatless secret can only be the server's own: that is where it is exercised."""
    monkeypatch.setenv("GEMINI_API_KEY", ODD_SECRET)
    assert ODD_SECRET in resources.secret_values()
    doubles.responses = [RuntimeError(f"the upstream said: {ODD_SECRET}")]
    at = app()
    ask(at)

    for surface in _surfaces(at, "live", caplog, capsys):
        assert ODD_SECRET not in surface, "a formatless server secret reached a visible surface"


def test_the_session_never_stores_a_personal_key_in_a_report_or_a_failure(doubles):
    at = app("personal")
    enter_key(at)
    ask(at)

    assert FAKE_KEY not in repr(at.session_state["reports"])
    assert FAKE_KEY not in repr(at.session_state["report_digest"])
    # The personal mode, named: with the default this inspected the live mode, where
    # there is no report, and an empty string contains no key whatever happened.
    assert FAKE_KEY not in exports(at, "personal")
    assert FAKE_KEY not in page_text(at)


def test_a_personal_key_cannot_be_serialised_out_of_the_session(doubles):
    import pickle

    at = app("personal")
    enter_key(at)
    with pytest.raises(TypeError):
        pickle.dumps(at.session_state["personal_key"])


def test_no_report_is_written_to_disk_by_a_whole_generation(doubles, tmp_path, monkeypatch):
    """The store writes nothing; this checks the application around it writes nothing either,
    in a working directory of its own with index saving off."""
    before = {p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts}
    at = app()
    ask(at)
    assert shown(at) is not None

    after = {p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts}
    created = {p for p in after - before if "__pycache__" not in p.parts}
    assert created == set(), f"a generation created files: {sorted(map(str, created))}"


# ------------------------------------------------------------- 7. the wiring itself


def test_the_application_builds_a_controller_and_a_store_over_its_own_session(doubles):
    at = app()
    ask(at)

    assert isinstance(
        report_store.SessionReportStore(dict(at.session_state)), report_store.ReportStore
    )
    # The session still holds exactly the five slices the store owns, under their own names.
    for name in report_store.SESSION_KEYS:
        assert isinstance(at.session_state[name], dict), f"{name} is not a session mapping"


def test_every_outcome_kind_the_interface_renders_is_one_the_controller_defines():
    assert {controller.GENERATED, controller.CACHED, controller.REFUSED, controller.FAILED} == {
        "generated",
        "cached",
        "refused",
        "failed",
    }


def test_a_typed_provider_failure_leaks_no_personal_key_through_the_app(doubles, caplog, capsys):
    """Finding 1, through the running application. A typed ``LLMError`` is the path the
    existing tests missed: the pipeline catches it, copies its text into
    ``generation.error`` **and** into the report's summary, and the summary reaches the
    page and both exports. A ``RuntimeError`` hits the controller's backstop instead.
    """
    failure = llm_failure("503-unavailable.json").failure
    quoted = f"the upstream said: key={FAKE_KEY}"
    doubles.responses = [LLMError(quoted, retryable=True, failure=replace(failure, message=quoted))]
    at = app("personal")
    enter_key(at)
    ask(at)

    key = at.session_state["current"]["personal"]
    report = at.session_state["reports"][key]
    assert doubles.personal, "no personal provider was built: nothing was sanitized"
    assert report.status == "llm_error"
    assert at.session_state["failures"].get(key) is not None, "no failure was recorded"
    # The exports are real: nonempty, parseable, and they carry the failed report.
    payload = exports(at, "personal")
    assert report.summary and report.summary in payload

    for surface in _surfaces(at, "personal", caplog, capsys):
        assert FAKE_KEY not in surface, "a personal key reached a visible surface"


def test_a_typed_provider_failure_leaks_no_server_key_through_the_app(
    doubles, monkeypatch, caplog, capsys
):
    """Finding 1, the server's own credential on the same typed path."""
    monkeypatch.setenv("GEMINI_API_KEY", ODD_SECRET)
    resources.hosting.clear()
    assert ODD_SECRET in resources.secret_values()
    failure = llm_failure("503-unavailable.json").failure
    quoted = f"the upstream said: key={ODD_SECRET}"
    doubles.responses = [LLMError(quoted, retryable=True, failure=replace(failure, message=quoted))]
    at = app("live")
    ask(at)

    key = at.session_state["current"]["live"]
    assert at.session_state["reports"][key].status == "llm_error"
    assert exports(at, "live").strip()

    for surface in _surfaces(at, "live", caplog, capsys):
        assert ODD_SECRET not in surface, "the server's own key reached a visible surface"


def test_a_failed_report_never_enters_the_cache_other_sessions_read(doubles):
    """Finding 1's containment half, asserted through the application."""
    failure = llm_failure("503-unavailable.json").failure
    quoted = f"the upstream said: key={FAKE_KEY}"
    doubles.responses = [LLMError(quoted, retryable=True, failure=replace(failure, message=quoted))]
    at = app("personal")
    enter_key(at)
    ask(at)

    assert at.session_state["reports"], "no report was produced"
    assert len(resources.hosting().cache) == 0, "a failed report entered the shared cache"


# ----------------------------- 9. the corrections of the second Phase 7B review round


#: Long enough that a cut through it leaves an unmistakable fragment, and of no recognised
#: credential shape, so only replacing the known value can remove it.
BOUNDARY_MARKER = "SYNTHSECRETabcdefghijklmnopqrstuv"
#: Enum-shaped, so the classifier keeps it in ``reason`` and ``quota_id``.
STRUCTURED_MARKER = "SYNTHSECRETABCDEFGHIJKLMNOP"


@pytest.mark.parametrize(
    ("label", "padding"),
    [("before the boundary", 100), ("crossing the boundary", 287), ("after the boundary", 320)],
)
def test_a_credential_cut_by_the_length_bound_reaches_no_visible_surface(
    doubles, monkeypatch, caplog, capsys, label, padding
):
    """Through the running application: a configured credential quoted at the point where
    the message is truncated. Before the correction the known values were replaced only
    after the text had been cut, so a credential straddling the bound left a visible
    fragment on the page.
    """
    monkeypatch.setenv("GEMINI_API_KEY", BOUNDARY_MARKER)
    resources.hosting.clear()
    assert BOUNDARY_MARKER in resources.secret_values()
    failure = llm_failure("503-unavailable.json").failure
    quoted = "x" * padding + BOUNDARY_MARKER + " and then some trailing detail"
    doubles.responses = [
        LLMError(quoted, retryable=True, failure=replace(failure, message=quoted, detail=quoted))
    ]
    at = app()
    ask(at)

    key = at.session_state["current"]["live"]
    assert at.session_state["reports"][key].status == "llm_error", "the provider was not reached"
    for surface in _surfaces(at, "live", caplog, capsys):
        assert BOUNDARY_MARKER not in surface, f"{label}: the credential reached a surface"
        assert BOUNDARY_MARKER[:8] not in surface, f"{label}: a fragment reached a surface"


def test_a_stored_failures_structured_fields_hold_no_credential(doubles, monkeypatch):
    """``repr`` hides ``ApiFailure.detail``, so the stored fields are inspected one by one.
    ``reason`` and ``quota_id`` are copied from the error envelope and were never
    sanitized before this round.
    """
    monkeypatch.setenv("GEMINI_API_KEY", STRUCTURED_MARKER)
    resources.hosting.clear()
    body = json.loads(
        json.dumps(load("synthetic", "429-daily-quota-failure.json")).replace(
            "GenerateRequestsPerDayPerProjectPerModel-FreeTier",
            f"GenerateRequestsPerDay-{STRUCTURED_MARKER}",
        )
    )
    body["error"]["details"][1]["reason"] = f"RATE_LIMIT_{STRUCTURED_MARKER}"
    classified = classify(APIError(429, body))
    assert STRUCTURED_MARKER in classified.reason, "the fixture does not carry the marker"
    doubles.responses = [
        LLMError(classified.message, retryable=classified.retryable, failure=classified)
    ]
    at = app()
    ask(at)

    key = at.session_state["current"]["live"]
    stored = at.session_state["failures"][key]
    assert stored is not None, "no failure was recorded"
    recorded = stored.failure
    for field in ("reason", "quota_id", "message", "detail"):
        value = getattr(recorded, field) or ""
        assert STRUCTURED_MARKER not in value, f"the marker survived in the stored {field}"
    # The classification the application acts on is unchanged.
    assert recorded.kind == classified.kind == "daily_quota"
    assert recorded.shows_reset_time, "the reset information was lost"
    assert STRUCTURED_MARKER not in page_text(at)


# ------------------------------ 10. the corrections of the third Phase 7B review round


def test_a_diagnostic_the_provider_shortened_shows_a_safe_message_to_the_researcher(
    doubles, monkeypatch, caplog, capsys
):
    """Finding 11, through the running application and with the **real** provider.

    ``GeminiProvider`` composes its message around a diagnostic it has already bounded to
    160 characters, so a credential across that bound leaves a beginning behind that
    replacing the whole value cannot find. The client here is an offline fake: nothing
    leaves this process and no credential is read. What the researcher is shown instead is
    the application's own fixed description, with no part of the provider's text in it.
    """
    secret = UPSTREAM_MARKER
    monkeypatch.setenv("GEMINI_API_KEY", secret)
    resources.hosting.clear()
    assert secret in resources.secret_values(), "the marker is not the configured value"
    # The padding is computed from the provider's own limit, so exactly fifteen characters
    # of the marker are left on the near side of its cut -- deliberately placed, not hoped
    # for. The positive control below proves they really are in the text it hands over.
    prefix_len = 15
    inner = upstream_text(prefix_len)
    wanted = OPEN_FRAME + secret[:prefix_len]
    received = f"Gemini returned no text (None): {redact(ValueError(inner), 160)}"
    assert received.endswith(wanted + access.TRUNCATION_MARK), (
        "the fixture does not actually cut through the credential"
    )
    clients: list = []

    def provider(name, model):
        client = FakeGenaiClient(inner)
        clients.append(client)
        return GeminiProvider(model_id="gemini-offline-fake", client=client)

    monkeypatch.setattr(resources, "provider", provider)
    at = app()
    ask(at)

    assert clients and clients[0].calls == 1, "the real provider path was not reached"
    key = at.session_state["current"]["live"]
    report = at.session_state["reports"][key]
    assert report.status == "llm_error", "the failure did not actually happen"
    assert at.session_state["failures"][key] is not None, "no failure was recorded"

    # The researcher sees the application's own description, not a cleaned-up fragment.
    error = report.generation.error or ""
    assert error == access.WITHHELD_DIAGNOSTIC, "the provider's own text was kept"
    assert at.session_state["failures"][key].message == access.WITHHELD_DIAGNOSTIC, (
        "the recorded failure message is not the withheld description"
    )
    assert access.WITHHELD_DIAGNOSTIC in page_text(at), "the page says nothing useful"
    assert "ppppp" not in page_text(at), "the shortened diagnostic reached the page"
    payload = exports(at, "live")
    assert access.WITHHELD_DIAGNOSTIC in payload, "the exports lost the withheld description"
    assert report.summary and access.WITHHELD_DIAGNOSTIC in report.summary

    surfaces = [*_surfaces(at, "live", caplog, capsys), error]
    for surface in surfaces:
        assert secret not in surface, "the whole marker reached a visible surface"
        # Only the opening frame: a cut through the credential removes everything after
        # the surviving characters, so a closing frame can never be there to find.
        found = [n for n in range(1, len(secret) + 1) if OPEN_FRAME + secret[:n] in surface]
        assert found == [], f"fragments of lengths {found} reached a visible surface"
