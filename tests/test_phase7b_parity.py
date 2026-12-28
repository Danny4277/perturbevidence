# ruff: noqa: F811  (the offline fixture is imported from test_research_controller)
"""Phase 7B: the controller produces the report the pipeline produces.

The orchestration moved; the pipeline did not. These tests drive the real
``run_research`` twice over identical deterministic fixtures — once directly, as the
pipeline's own callers do, and once through ``ResearchController.run`` — and compare the
two reports field by field.

Only genuinely nondeterministic fields are normalized, and :data:`NORMALIZED` is the whole
list: ``created_at`` (wall-clock), ``latency_s`` and ``seconds`` (elapsed time), and
``returned_model_version`` (each mock provider instance reports its own). Everything else
must match exactly, the evidence ordering and the verified excerpts included.

A provider-call count alone proves nothing here: every comparison asserts the report's
actual status and contents as well.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import controller, hosting_mode, limits  # noqa: E402
from src.models.embeddings import HashingEmbedder  # noqa: E402
from src.pipelines import research_pipeline  # noqa: E402
from src.pipelines.prediction_selection import REFERENCE_ID, select_prediction  # noqa: E402
from tests.test_phase6b_app import CORPUS, _responder  # noqa: E402
from tests.test_research_controller import (  # noqa: E402
    QUESTION,
    Doubles,
    build,
    llm_failure,
    offline,  # noqa: F401  (fixture)
)

#: The only fields normalized before comparison, and why. Nothing else is touched. Each is
#: a field the report actually carries, checked below, so this list cannot go stale quietly.
NORMALIZED = {
    "created_at": "wall-clock time the report was assembled",
    "latency_s": "elapsed provider time",
    "returned_model_version": "each mock provider instance reports its own model id",
}


def normalize(value):
    """``value`` with every :data:`NORMALIZED` key removed, at any depth."""
    if isinstance(value, dict):
        return {k: normalize(v) for k, v in value.items() if k not in NORMALIZED}
    if isinstance(value, list):
        return [normalize(v) for v in value]
    return value


def as_dict(report) -> dict:
    return normalize(report.model_dump(mode="json"))


def run_directly(settings: dict, *, question: str = QUESTION, papers=CORPUS, responder=None):
    """The pipeline as its own callers invoke it, with the same doubles and fixtures."""
    selection = select_prediction(REFERENCE_ID)
    provider = Doubles(responder=responder, papers=papers)._make()
    embedder = HashingEmbedder(256)
    config = research_pipeline.PipelineConfig(
        k=settings["k"],
        fetch=settings["fetch"],
        key_source=settings["key_source"],
        # The controller reads this from the hosting config; both runs must use the same
        # value, or the comparison would be about the limit rather than the orchestration.
        max_output_tokens=limits.LimitsConfig().max_output_tokens,
        prompt_variant=selection.prompt_variant,
    )
    report = research_pipeline.run_research(
        question,
        predictions=selection.predictions,
        provenance=selection.provenance,
        context=selection.context,
        vocabulary=selection.vocabulary,
        prediction_limitations=None,  # the reference prediction carries none
        synthetic=selection.synthetic,
        store=hosting_mode.runtime_store(embedder),
        embedder=embedder,
        provider=provider,
        config=config,
        search_fn=lambda q, **kw: list(papers),
    )
    return report, provider


def run_through_controller(settings_over=None, *, question=QUESTION, papers=CORPUS, responder=None):
    harness = build(doubles=Doubles(responder=responder, papers=papers))
    harness.doubles.papers = list(papers)
    import app.hosting_mode as hm

    original = hm.bounded_search
    hm.bounded_search = lambda *a, **k: lambda q, **kw: list(papers)
    try:
        result = harness.run(question, **(settings_over or {}))
    finally:
        hm.bounded_search = original
    return result, harness


# ----------------------------------------------------------------------------- parity


def test_a_complete_report_is_identical_through_the_controller():
    result, harness = run_through_controller()
    assert result.kind == controller.GENERATED
    assert result.status == "complete", "the controller did not produce a usable report"

    direct, provider = run_directly(harness.settings())
    assert direct.status == "complete"

    through = as_dict(result.report)
    straight = as_dict(direct)
    assert through["status"] == straight["status"] == "complete"
    assert [e["evidence_id"] for e in through["evidence"]] == [
        e["evidence_id"] for e in straight["evidence"]
    ], "the evidence ordering differs"
    assert through["evidence"] == straight["evidence"], "the verified excerpts differ"
    assert through["generation"]["prompt_version"] == straight["generation"]["prompt_version"]
    assert through["generation"]["prompt_sha256"] == straight["generation"]["prompt_sha256"]
    assert through["generation"]["attempts"] == straight["generation"]["attempts"] == 1
    assert through["provenance"] == straight["provenance"], "the prediction identity differs"
    assert through["limitations"] == straight["limitations"]
    assert through["automatic_limitations"] == straight["automatic_limitations"]
    assert through["retrieval"] == straight["retrieval"], "the retrieved paper counts differ"
    assert through["validation"] == straight["validation"]
    assert len(provider.calls) == result.requests_sent == 1
    # Everything else, with only the documented normalizations applied.
    assert through == straight


def test_an_insufficient_evidence_report_is_identical_through_the_controller():
    result, harness = run_through_controller(papers=[])
    assert result.status == "insufficient_evidence"

    direct, _ = run_directly(harness.settings(), papers=[])
    assert direct.status == "insufficient_evidence"
    assert as_dict(result.report) == as_dict(direct)


def test_an_invalid_output_report_is_identical_through_the_controller():
    responder = lambda system, prompt: "not json at all"  # noqa: E731
    result, harness = run_through_controller(responder=responder)
    assert result.status == "invalid_output"
    assert result.requests_sent == 2, "the re-ask was lost"

    direct, provider = run_directly(harness.settings(), responder=responder)
    assert direct.status == "invalid_output"
    assert len(provider.calls) == 2
    assert as_dict(result.report) == as_dict(direct)


def test_a_classified_provider_failure_is_identical_through_the_controller(offline):
    error = llm_failure("503-unavailable.json")

    def refuse(system, prompt):
        raise error

    result, harness = run_through_controller(responder=refuse)
    assert result.status == "llm_error"
    assert result.failure is not None and result.failure.failure.kind == "server"

    direct, _ = run_directly(harness.settings(), responder=refuse)
    assert direct.status == "llm_error"
    assert as_dict(result.report) == as_dict(direct), "the failure report differs"
    assert result.report.generation.error == direct.generation.error


def test_a_retry_that_succeeds_is_identical_through_the_controller():
    def flaky_factory():
        seen = {"n": 0}

        def flaky(system, prompt):
            seen["n"] += 1
            return "not json" if seen["n"] == 1 else _responder(system, prompt)

        return flaky

    result, harness = run_through_controller(responder=flaky_factory())
    assert result.status == "complete"
    assert result.requests_sent == 2

    direct, provider = run_directly(harness.settings(), responder=flaky_factory())
    assert direct.status == "complete"
    assert len(provider.calls) == 2
    assert result.report.generation.attempts == direct.generation.attempts
    assert as_dict(result.report) == as_dict(direct)


def test_every_normalized_field_is_one_the_report_actually_carries():
    """The normalization list is small and must stay honest: a field listed here that the
    schema no longer has would silently hide nothing, and one it does have that is not
    listed would make the comparisons above fail rather than pass quietly."""
    result, _ = run_through_controller()
    present: set[str] = set()

    def walk(value):
        if isinstance(value, dict):
            for key, inner in value.items():
                present.add(key)
                walk(inner)
        elif isinstance(value, list):
            for inner in value:
                walk(inner)

    walk(result.report.model_dump(mode="json"))
    assert set(NORMALIZED) <= present, (
        f"normalized fields the report does not carry: {sorted(set(NORMALIZED) - present)}"
    )
    assert len(NORMALIZED) == 3, "the documented normalization list changed"


def test_normalizing_removes_those_fields_and_nothing_else():
    report = run_through_controller()[0].report
    raw = report.model_dump(mode="json")
    stripped = normalize(raw)

    assert "created_at" in raw and "created_at" not in stripped
    assert "latency_s" in raw["generation"]
    assert "latency_s" not in stripped["generation"]
    assert "returned_model_version" not in stripped["generation"]
    # Everything else survives, including the fields the comparisons rely on.
    for key in ("status", "evidence", "provenance", "retrieval", "validation", "limitations"):
        assert raw[key] == stripped[key]
