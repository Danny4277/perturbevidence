# ruff: noqa: F811  (the offline fixture is imported from test_research_controller)
"""Phase 7B: the controller produces the report the pipeline produces.

The orchestration moved; the pipeline did not. These tests drive the real
``run_research`` twice over identical deterministic fixtures — once directly, as the
pipeline's own callers do, and once through ``ResearchController.run`` — and compare the
two reports field by field.

Only genuinely nondeterministic fields are normalized, and :data:`NORMALIZED` is the whole
list — the report's own ``created_at`` and ``generation.latency_s``. Each is normalized **by
its exact schema path**, not by deleting every field of that name at any depth, so a
same-named field elsewhere in the report is still compared.

``generation.returned_model_version`` is deliberately *not* normalized. An earlier round
removed it on the grounds that each mock instance reports its own model identity; that was
false — the mock's default is deterministic and both sides returned ``mock-model``, so the
exemption hid any difference in the model a report says answered it. It is now compared,
asserted by value, and a test demonstrates that changing only that field makes the
comparison fail.

A provider-call count alone proves nothing here: every comparison asserts the report's
actual status and contents as well.
"""

from __future__ import annotations

import copy
import hashlib
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import (  # noqa: E402
    controller,
    hosting_mode,
    limits,
    resources,  # noqa: E402
)
from src.models.embeddings import HashingEmbedder  # noqa: E402  # noqa: E402
from src.pipelines import research_pipeline  # noqa: E402
from src.pipelines.prediction_selection import REFERENCE_ID, select_prediction  # noqa: E402
from src.retrieval.europe_pmc import Paper  # noqa: E402
from src.retrieval.vector_store import VectorStore  # noqa: E402
from tests.test_phase6b_app import CORPUS, _responder  # noqa: E402
from tests.test_research_controller import (  # noqa: E402
    QUESTION,
    Doubles,
    build,
    llm_failure,
    offline,  # noqa: F401  (fixture)
)

#: The only fields normalized before comparison, by exact schema path, and why. Each is a
#: field the report actually carries, checked below, so this list cannot go stale quietly.
NORMALIZED = {
    ("created_at",): "wall-clock time the report was assembled",
    ("generation", "latency_s"): "elapsed provider time",
}


def normalize(value):
    """``value`` with each :data:`NORMALIZED` path removed, and nothing else.

    Paths, not names: a ``created_at`` nested inside the evidence or the provenance is a
    different field from the report's own and stays in the comparison.
    """
    out = copy.deepcopy(value)
    for path in NORMALIZED:
        node = out
        for step in path[:-1]:
            if not isinstance(node, dict):
                node = None
                break
            node = node.get(step)
        if isinstance(node, dict):
            node.pop(path[-1], None)
    return out


def as_dict(report) -> dict:
    return normalize(report.model_dump(mode="json"))


def run_directly(
    settings: dict | None = None,
    *,
    question: str = QUESTION,
    papers=CORPUS,
    responder=None,
    responses=None,
    returns_model=None,
):
    """The pipeline as its own callers invoke it, with the same doubles and fixtures."""
    settings = settings if settings is not None else build().settings()
    selection = select_prediction(REFERENCE_ID)
    provider = Doubles(
        responder=responder, responses=responses, papers=papers, returns_model=returns_model
    )._make()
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


def run_through_controller(
    settings_over=None,
    *,
    question=QUESTION,
    papers=CORPUS,
    responder=None,
    responses=None,
    returns_model=None,
):
    harness = build(
        doubles=Doubles(
            responder=responder, responses=responses, papers=papers, returns_model=returns_model
        )
    )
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


def test_every_normalized_path_is_one_the_report_actually_carries():
    """The normalization list is small and must stay honest: a path listed here that the
    schema no longer has would silently hide nothing, and one it does have that is not
    listed would make the comparisons above fail rather than pass quietly."""
    raw = run_through_controller()[0].report.model_dump(mode="json")

    for path in NORMALIZED:
        node = raw
        for step in path[:-1]:
            assert isinstance(node, dict) and step in node, f"no such path: {path}"
            node = node[step]
        assert path[-1] in node, f"the report does not carry {path}"
    assert len(NORMALIZED) == 2, "the documented normalization list changed"


def test_normalizing_removes_those_paths_and_nothing_else():
    report = run_through_controller()[0].report
    raw = report.model_dump(mode="json")
    stripped = normalize(raw)

    assert "created_at" in raw and "created_at" not in stripped
    assert "latency_s" in raw["generation"]
    assert "latency_s" not in stripped["generation"]
    # Compared, not normalized: the model that actually answered is part of the report.
    assert stripped["generation"]["returned_model_version"] == "mock-model"
    # Everything else survives, including the fields the comparisons rely on.
    for key in ("status", "evidence", "provenance", "retrieval", "validation", "limitations"):
        assert raw[key] == stripped[key]


def test_normalizing_is_by_path_and_leaves_same_named_fields_elsewhere():
    """A recursive deletion by name would also strip a ``created_at`` nested in the
    evidence or the provenance, which are fields the comparison must actually check."""
    stripped = normalize(
        {
            "created_at": "the report's own",
            "generation": {"latency_s": 1.0, "returned_model_version": "m"},
            "evidence": [{"created_at": "a publication's", "evidence_id": "E1"}],
            "provenance": {"created_at": "the artifact's"},
        }
    )

    assert "created_at" not in stripped
    assert "latency_s" not in stripped["generation"]
    assert stripped["generation"]["returned_model_version"] == "m"
    assert stripped["evidence"] == [{"created_at": "a publication's", "evidence_id": "E1"}]
    assert stripped["provenance"] == {"created_at": "the artifact's"}


def test_a_successful_generation_reports_the_model_that_answered_on_both_paths():
    """``returned_model_version`` is asserted by value, not normalized away."""
    direct, _ = run_directly()
    through, _ = run_through_controller()

    assert direct.generation.returned_model_version == "mock-model"
    assert through.report.generation.returned_model_version == "mock-model"
    assert through.report.generation.requested_model == direct.generation.requested_model


def test_a_path_with_no_response_reports_no_returned_model_version():
    """A provider failure never produced a response, so there is no model to name. The
    field must be absent on both paths rather than quietly carrying the requested one."""
    error = llm_failure("503-unavailable.json")
    direct, _ = run_directly(responses=[error])
    through, _ = run_through_controller(responses=[error])

    assert direct.status == "llm_error"
    assert through.report.status == "llm_error"
    assert direct.generation.returned_model_version is None
    assert through.report.generation.returned_model_version is None
    assert through.report.generation.requested_model is not None, (
        "the model that was asked for is still recorded"
    )


def test_a_provider_that_reports_a_different_model_is_compared_not_normalized():
    """A provider may answer with a model other than the one requested — a server-side
    alias or a silent upgrade. That difference is exactly what a reader needs to see, so
    the parity comparison carries it through rather than normalizing it away."""
    served = "mock-model-001-server-side"
    direct, _ = run_directly(returns_model=served)
    through, _ = run_through_controller(returns_model=served)

    assert direct.generation.returned_model_version == served
    assert direct.generation.requested_model != served, (
        "the test provider must report something other than the model requested"
    )
    assert through.report.generation.returned_model_version == served
    assert normalize(direct.model_dump(mode="json")) == normalize(
        through.report.model_dump(mode="json")
    )


def test_changing_only_the_returned_model_version_fails_the_comparison():
    """The guard on the exemption that was removed this round. With
    ``returned_model_version`` normalized away, this comparison passed."""
    direct, _ = run_directly()
    through, _ = run_through_controller()
    a = normalize(direct.model_dump(mode="json"))
    b = normalize(through.report.model_dump(mode="json"))
    assert a == b, "the two paths must agree before this test perturbs one of them"

    b["generation"]["returned_model_version"] = "some-other-model"
    assert a != b, "a changed returned model version did not fail the comparison"


# ------------------------------------------------- the local index execution branch


def _local_index(tmp_path, papers=CORPUS):
    """A throwaway on-disk index, built here and discarded with ``tmp_path``.

    The repository's own index is never opened, let alone written: every test below works
    on a copy made in a temporary directory for that test alone.
    """
    embedder = HashingEmbedder(256)
    store = VectorStore(embedder.model_id, embedder.dim)
    store.add_papers(list(papers), embedder)
    store.save(tmp_path)
    return tmp_path


def _local_harness(tmp_path, offline, monkeypatch, *, papers=CORPUS, **kw):
    """A controller on the local-index branch: an index on disk, not the runtime store.

    The index branch calls the pipeline without a ``search_fn``, so the pipeline's own
    default is used; it is replaced here with the same offline corpus, and nothing leaves
    this process.
    """
    harness = build(**kw)
    # ``run_research``'s ``search_fn`` default is the real Europe PMC function, captured
    # when the pipeline module was defined, so replacing the module attribute would not
    # reach it. The offline corpus is injected as the argument instead. The controller
    # reads ``run_research`` off the module on every call, so this is what it reaches.
    original = research_pipeline.run_research
    monkeypatch.setattr(
        research_pipeline,
        "run_research",
        lambda *a, **kw_: original(*a, **{"search_fn": harness.doubles.search, **kw_}),
    )
    # The harness's status is a plain namespace, so the branch is selected directly: an
    # index on disk rather than a fresh in-memory one.
    harness.controller.status.runtime = False
    harness.controller.status.index_path = _local_index(tmp_path, papers)
    harness.controller.resources = replace(
        harness.controller.resources,
        index=lambda path: resources.IndexHandle(store=VectorStore.load(path), path=Path(path)),
        embedder=lambda model_id: HashingEmbedder(256),
    )
    offline["search"] = harness.doubles.search
    return harness


#: A paper the fixture index does not hold, so a run that retrieves it really does change
#: the store it is working on. Without one, "the index was not written" proves nothing:
#: there was nothing to write.
FRESH = Paper(
    id="99",
    source="MED",
    pmid="99",
    title="A further MYC and K562 study",
    abstract="MYC knockdown in K562 cells altered erythroid genes in a later study.",
)


def _digest(path: Path) -> dict[str, str]:
    """Every file in the index directory, by content, so any write at all is visible."""
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(Path(path).iterdir())
        if p.is_file()
    }


def test_the_local_index_branch_reaches_the_same_report_as_the_pipeline(
    tmp_path, offline, monkeypatch
):
    """Parity for the branch that reads an index from disk, not the runtime store."""
    # An empty index, so both runs start from the same state and the comparison is about
    # the orchestration rather than about what each fixture happened to hold already.
    harness = _local_harness(tmp_path / "idx", offline, monkeypatch, papers=[])

    result = harness.run()
    direct, _ = run_directly(harness.settings())

    assert result.status == "complete"
    assert normalize(result.report.model_dump(mode="json")) == normalize(
        direct.model_dump(mode="json")
    )


def test_with_saving_disabled_the_local_index_on_disk_is_untouched(tmp_path, offline, monkeypatch):
    """The default: ``save`` is off, so the run works on an independent copy and the
    cached source index is left exactly as it was, byte for byte.

    The retrieval is given a paper the index does not hold, so the run genuinely adds to
    the copy it is working on. Otherwise an unchanged index would prove only that there was
    nothing to add.
    """
    path = tmp_path / "idx"
    harness = _local_harness(path, offline, monkeypatch)
    harness.doubles.papers = [*CORPUS, FRESH]
    before = _digest(path)
    assert before, "the fixture index must actually have files to compare"
    size_before = len(VectorStore.load(str(path)).papers)

    result = harness.run("A different MYC question about K562 erythroid genes?", save=False)

    assert result.status == "complete"
    assert result.report.retrieval.added_to_index == 1, (
        "the run added nothing, so an untouched index proves nothing"
    )
    assert _digest(path) == before, "a run with saving disabled wrote to the index on disk"
    assert len(VectorStore.load(str(path)).papers) == size_before, (
        "the index on disk gained the paper the working copy added"
    )


def test_working_on_a_copy_leaves_the_cached_source_index_object_unchanged(
    tmp_path, offline, monkeypatch
):
    """The handle is cached across runs, so the in-memory store must not be mutated either:
    the next run has to start from the same index this one did."""
    path = tmp_path / "idx"
    harness = _local_harness(path, offline, monkeypatch)
    harness.doubles.papers = [*CORPUS, FRESH]
    handle = resources.IndexHandle(store=VectorStore.load(str(path)), path=path)
    harness.controller.resources = replace(harness.controller.resources, index=lambda _p: handle)
    before = len(handle.store.papers)

    result = harness.run("A different MYC question about K562 erythroid genes?", save=False)

    assert result.report.retrieval.added_to_index == 1, (
        "the run added nothing to its working copy, so an unchanged source proves nothing"
    )
    assert len(handle.store.papers) == before, (
        "the cached source index was mutated by a run with saving disabled"
    )


def test_the_local_index_branch_holds_the_handles_lock_while_it_runs(
    tmp_path, offline, monkeypatch
):
    """One index, one writer: the existing lock is taken for the whole retrieval and
    generation, not just the save."""
    path = tmp_path / "idx"
    harness = _local_harness(path, offline, monkeypatch)
    handle = resources.IndexHandle(store=VectorStore.load(str(path)), path=path)
    harness.controller.resources = replace(harness.controller.resources, index=lambda _p: handle)
    held: list[bool] = []
    inner = research_pipeline.run_research  # already the offline-corpus wrapper

    def watching(*a, **kw):
        held.append(handle.lock.locked())
        return inner(*a, **kw)

    monkeypatch.setattr(research_pipeline, "run_research", watching)
    result = harness.run(save=False)

    assert result.status == "complete"
    assert held == [True], "the index lock was not held while the pipeline ran"


def test_saving_writes_the_index_only_where_it_is_permitted_and_needed(
    tmp_path, offline, monkeypatch
):
    """Saving happens only when this deployment permits it *and* the run actually added
    something. A hosted deployment never permits it, which
    ``tests/test_hosting_mode.py`` covers; here the local install is the subject."""
    path = tmp_path / "idx"
    harness = _local_harness(path, offline, monkeypatch)
    before = _digest(path)

    # Permitted, but the fixture corpus is already in the index: nothing was added.
    result = harness.run(save=True)
    assert result.status == "complete"
    assert result.report.retrieval.added_to_index == 0
    assert _digest(path) == before, "the index was rewritten though nothing was added"

    # Permitted and something new to add: now it is written. The addition is required, not
    # tolerated: a conditional assertion here would pass on a run that added nothing.
    harness.doubles.papers = [*CORPUS, FRESH]
    size_before = len(VectorStore.load(str(path)).papers)
    result = harness.run("A different MYC question about K562 erythroid genes?", save=True)

    assert result.status == "complete"
    assert result.report.retrieval.added_to_index == 1, "the fresh paper was not added"
    assert _digest(path) != before, "an addition was not written to the index"
    reloaded = VectorStore.load(str(path))
    assert len(reloaded.papers) == size_before + 1, "the index on disk did not grow by one"
    assert any(getattr(p, "pmid", None) == FRESH.pmid for p in reloaded.papers), (
        "the fresh paper is not in the index that was written to disk"
    )
