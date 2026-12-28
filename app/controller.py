"""The research controller: who decides to generate a report, and what comes back.

Phase 7B moves the orchestration that used to sit in the middle of
``app/streamlit_app.py`` — the gate order, the cache lookups, the generation slot, the
provider lifecycle, the request accounting and the failure handling — behind one callable
object. The interface keeps layout, widgets, progress presentation and rendering.

**Nothing here imports Streamlit.** The controller takes its dependencies explicitly: a
verified :class:`~src.pipelines.prediction_selection.PredictionSelection`, the process-wide
:class:`app.limits.Hosting`, the live status, the resource factories and a
:class:`app.report_store.ReportStore`. It touches no global session state: what it needs
from the session arrives as a :class:`SessionState` adapter over that session's own
mapping. So it is callable from a test, a script or a future non-Streamlit front end, and
``tests/test_research_controller.py`` drives it with no app running at all.

What it deliberately does **not** do: decide anything about layout, disable a widget, open a
status box, show an error, or rerun the script. Those are the interface's, and the result
object says what the interface should do about each outcome.

The order of the gates is the application's, unchanged, and is recorded step by step in
``docs/phase7b/architecture.md``. Every one of them runs before anything is sent.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping, MutableMapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Protocol

from app import access, diagnostics, hosting_mode, limits, report_store, terms
from app.access import EXAMPLE, LIVE, LOCAL, PERSONAL  # noqa: F401  (re-exported for callers)
from src.models.api_errors import redact
from src.models.llm import GENERATION_DEADLINE_S, LLMError
from src.pipelines import research_pipeline
from src.pipelines.research_pipeline import PipelineConfig

#: The generation modes that call the provider, each with its own quota scope.
GENERATING = (LIVE, PERSONAL)

# ----------------------------------------------------------------------------- outcomes

#: A fresh report came back from the pipeline. Its own ``status`` may still be an error:
#: ``llm_error`` and ``invalid_output`` are reports the pipeline produced and the session
#: keeps, and ``failure`` says what went wrong with the provider.
GENERATED = "generated"
#: A report was served from the process-wide shared cache. Nothing was sent.
CACHED = "cached"
#: This app refused before sending anything: a policy gate, not a failure.
REFUSED = "refused"
#: Generation could not run or could not finish, and there is no report at all.
FAILED = "failed"

#: Shown when a labelled synthetic fixture is selected. Its numbers are invented, so there
#: is nothing for the provider to interpret and nothing for the literature to agree with.
SYNTHETIC_REFUSAL = (
    "This is a synthetic test fixture, so no report can be generated for it. Its numbers "
    "are invented: there is nothing for Gemini to interpret and nothing for the literature "
    "to agree or disagree with. Select a real prediction to generate a report."
)
NO_PERSONAL_KEY = "Enter your personal API key first."
LIVE_UNAVAILABLE = "Live mode is not available: {detail}"
UNEXPECTED = "Unexpected error ({kind}): {detail}"


@dataclass(frozen=True)
class ResearchRequest:
    """One request for a report, as the interface received it.

    Holds no credential and no provider: the personal key is read from the session at the
    moment a provider is built and is never copied onto a request or a result.
    """

    question: str
    settings: Mapping[str, Any]
    #: The session's request key for this question, settings and prediction digest.
    key: str
    #: ``access.LIVE`` or ``access.PERSONAL``.
    mode: str
    #: False when the visitor explicitly asked for a fresh report.
    use_cache: bool = True

    @property
    def personal(self) -> bool:
        return self.mode == PERSONAL


@dataclass(frozen=True)
class ResearchResult:
    """What happened, in terms the interface can render without knowing the policy.

    Never holds a credential, a provider instance or an unredacted exception: ``message``
    has already been through ``api_errors.redact`` and ``access.scrub``, and ``failure``
    carries the classification and the allowlisted text only.
    """

    kind: str
    report: Any | None = None
    key: str | None = None
    #: Set only for :data:`CACHED`: how the served report should be labelled.
    serving: Any | None = None
    #: A refusal by this app's own limits, to be drawn as a failure panel.
    notice: access.Notice | None = None
    #: A plain message to show when there is no notice, with how to show it.
    message: str | None = None
    icon: str | None = None
    severity: str = "error"  # "error" | "warning"
    #: Set when a generated report's status is ``llm_error``.
    failure: access.FailureRecord | None = None
    #: Outbound provider attempts this request made, retries included.
    requests_sent: int = 0
    #: The interface should drop the personal key: the provider rejected it.
    clear_personal_key: bool = False
    #: The interface should rerun, to redraw with a new limit or pause in force.
    rerun: bool = False

    @property
    def status(self) -> str | None:
        return getattr(self.report, "status", None)

    @property
    def ok(self) -> bool:
        """A report a reader can use: complete, or honestly short of evidence."""
        return self.status in ("complete", "insufficient_evidence")


# ----------------------------------------------------------------------------- the session


class SessionState:
    """The session-owned counters, pauses, terms acceptance and key the controller reads.

    A view over one session's own mapping, like :class:`app.report_store.SessionReportStore`
    and for the same reason: Streamlit's session state is a ``MutableMapping`` and so is a
    plain ``dict``. The controller never reaches for a global.
    """

    def __init__(self, state: MutableMapping[str, Any]) -> None:
        self._state = state
        state.setdefault("generation_count", 0)
        state.setdefault("shared_reports_used", 0)
        state.setdefault("personal_key", None)
        state.setdefault("shared_pause_key", None)
        if not isinstance(state.get("pauses"), dict):
            state["pauses"] = {}

    # -- terms -------------------------------------------------------------------
    def may_generate(self, hosted: bool) -> bool:
        return terms.may_generate(self._state, hosted)

    # -- the visitor's own key -----------------------------------------------------
    @property
    def has_personal_key(self) -> bool:
        return self._state.get("personal_key") is not None

    def reveal_personal_key(self) -> str | None:
        """The key's value, for the one provider this request builds. Never stored."""
        key = self._state.get("personal_key")
        return key.reveal() if key is not None else None

    # -- counters ------------------------------------------------------------------
    @property
    def shared_reports_used(self) -> int:
        return int(self._state.get("shared_reports_used", 0))

    def charge_session_allowance(self) -> None:
        self._state["shared_reports_used"] = self.shared_reports_used + 1

    def count_generation(self) -> None:
        self._state["generation_count"] = int(self._state.get("generation_count", 0)) + 1

    # -- pauses --------------------------------------------------------------------
    @property
    def pauses(self) -> dict:
        return self._state["pauses"]

    def record_personal_pause(self, pause: access.Pause) -> None:
        self._state["pauses"][access.PERSONAL_SCOPE] = pause

    @property
    def shared_pause_key(self) -> str | None:
        return self._state.get("shared_pause_key")

    def record_shared_pause_key(self, key: str) -> None:
        self._state["shared_pause_key"] = key


# ----------------------------------------------------------------------------- progress


class ProgressSink(Protocol):
    """Where generation progress goes. The Streamlit implementation opens a status box.

    ``start`` is called once generation is actually about to run — after the provider and
    the retrieval resources exist, so a setup failure never opens a progress box, which is
    what the application has always done.
    """

    def start(self) -> None: ...

    def progress(self, stage: str) -> None: ...

    def event(self, kind: str, info: Mapping[str, Any]) -> None: ...

    def finish(self, status: str, ok: bool) -> None: ...


class NullSink:
    """Reports nothing. The default, so the controller runs with no interface at all."""

    def start(self) -> None:
        pass

    def progress(self, stage: str) -> None:
        pass

    def event(self, kind: str, info: Mapping[str, Any]) -> None:
        pass

    def finish(self, status: str, ok: bool) -> None:
        pass


# ----------------------------------------------------------------------------- resources


@dataclass(frozen=True)
class Resources:
    """How the controller builds what a request needs, injected rather than imported.

    ``app/resources.py`` imports Streamlit for its ``@st.cache_resource`` singletons; the
    controller does not import it, so the interface passes these in. Tests pass doubles,
    which is why the controller's own tests need no application running.
    """

    provider: Callable[[str, str], Any]
    personal_provider: Callable[[str, str], Any]
    embedder: Callable[[str], Any]
    index: Callable[[str], Any]
    #: Values to scrub from anything built out of an exception: the server's own key, and
    #: any other secret the process holds.
    secret_values: Callable[[], Sequence[str]]
    #: The index version recorded in the cache identity.
    index_version: Callable[[], str]


@dataclass(frozen=True)
class Policy:
    """What this deployment allows, read fresh on every call rather than captured once.

    The administrator switches are callables because they are read on every run *and*
    before every outbound attempt, so flipping one acts at once.
    """

    hosted: bool
    shared_off: Callable[[], bool]
    all_off: Callable[[], bool]
    #: The predefined suggested questions; only these are ever cached.
    suggestions: tuple[tuple[str, str], ...]
    #: The browser's time zone, for a notice that shows a local reset time. ``None`` when
    #: it is unknown, which the notices handle.
    browser_timezone: Callable[[], str | None] = lambda: None
    #: The whole report's time for the provider, shared by retries.
    deadline_s: float | None = GENERATION_DEADLINE_S


# ----------------------------------------------------------------------------- controller


@dataclass
class ResearchController:
    """Coordinates one session's report generation against one verified prediction.

    ``selection`` must already be verified: the controller does not re-verify an artifact,
    because verification happens once per run at the top of the interface and failing it
    stops the page. What the controller does guarantee is that the *digest* of that
    verified selection is recorded with every report it stores.
    """

    selection: Any
    hosting: limits.Hosting
    status: Any
    store: report_store.ReportStore
    session: SessionState
    resources: Resources
    policy: Policy
    #: Set when the current prediction is a labelled synthetic fixture. Read from the
    #: selection; kept as a field so a test can state it directly.
    _meter_factory: Callable[[str], Any] = field(default=None, repr=False)

    # -- identity ------------------------------------------------------------------

    @property
    def digest(self) -> str:
        """The verified prediction digest every report this controller stores is bound to."""
        return self.selection.cache_digest()

    def pipeline_config(self, settings: Mapping[str, Any]) -> PipelineConfig:
        return PipelineConfig(
            k=settings["k"],
            fetch=settings["fetch"],
            key_source=settings["key_source"],
            max_output_tokens=self.hosting.config.max_output_tokens,
            # The reference prediction keeps the released v2 prompt; an imported artifact
            # gets the context-aware variant, which also changes the cache identity.
            prompt_variant=self.selection.prompt_variant,
        )

    def cache_identity(
        self, question: str, settings: Mapping[str, Any]
    ) -> limits.CacheIdentity | None:
        """The identity this request would be cached under, or ``None`` when it may not be:
        only a predefined suggested question, with the approved settings, on the shared key.
        """
        config = self.pipeline_config(settings)
        # Read the prompt identity off the config's own variant rather than the module
        # default, so a cached report can never be served across prompt versions.
        variant = research_pipeline.resolve_prompt_variant(config.prompt_variant)
        return limits.cache_identity(
            question=question,
            settings=settings,
            suggestions=self.policy.suggestions,
            provenance=self.selection.provenance,
            selection=self.selection,
            prompt_version=variant["version"],
            prompt_sha256=variant["template_sha256"](),
            pipeline_config=config,
            embedding_model=self.status.index_model,
            index_version=self.resources.index_version(),
            gemini_model=settings["model"],
        )

    # -- cache ---------------------------------------------------------------------

    def serve_cached(self, identity: limits.CacheIdentity | None, key: str) -> Any | None:
        """Store a cached report under ``key`` and return its serving record, or ``None``.

        No slot, no budget, no session allowance: a cache hit sends nothing.
        """
        hit = self.hosting.cache.get(identity) if identity is not None else None
        if hit is None:
            return None
        cached, serving = hit
        self.store.save(
            report_store.StoredReport(key=key, report=cached, digest=self.digest, serving=serving)
        )
        self.store.set_current(LIVE, key)
        return serving

    # -- this app's own limits -------------------------------------------------------

    def personal_blocker(self) -> access.Notice | None:
        """The only app limit on a personal key besides the shared concurrency slot."""
        if self.policy.all_off():
            return access.hosting_notice("all_disabled", hosted=self.policy.hosted)
        return None

    def shared_blocker(self) -> access.Notice | None:
        """This app's own limits on the server's key, checked before anything is sent.

        The administrator switches apply everywhere. The daily budget and the per-session
        allowance protect a hosted deployment's shared key; on a local install the key is
        the researcher's own and only their provider's quota applies.
        """
        cfg = self.hosting.config
        if self.policy.all_off():
            return access.hosting_notice("all_disabled", hosted=self.policy.hosted)
        if self.policy.shared_off():
            return access.hosting_notice("kill_switch", hosted=self.policy.hosted)
        if not self.policy.hosted:
            return None
        if self.hosting.budget.remaining <= 0:
            return access.hosting_notice(
                "budget",
                limit=cfg.shared_daily_requests,
                resets_at=self.hosting.budget.resets_at(),
                browser_tz=self.policy.browser_timezone(),
            )
        if self.session.shared_reports_used >= cfg.session_shared_reports:
            return access.hosting_notice("session", limit=cfg.session_shared_reports)
        return None

    def blocker_for(self, mode: str) -> access.Notice | None:
        return self.personal_blocker() if mode == PERSONAL else self.shared_blocker()

    def shared_pause(self) -> access.Pause | None:
        failure = self.hosting.shared_pause.current()
        if failure is None:
            return None
        return access.Pause(
            until=failure.resets_at, key=self.session.shared_pause_key, failure=failure
        )

    def question_too_long(self, question: str) -> access.Notice | None:
        """The server's own length check, independent of any widget limit."""
        limit = self.hosting.config.max_question_chars
        if len(question.strip()) > limit:
            return access.hosting_notice("too_long", limit=limit)
        return None

    # -- the run ---------------------------------------------------------------------

    def run(self, request: ResearchRequest, sink: ProgressSink | None = None) -> ResearchResult:
        """Generate one report, or say why not. The order of the gates is the application's.

        None of the gates sends anything. A cached report for a suggested question is
        served at once unless a fresh one was asked for; otherwise this app's limits — the
        administrator switches, the daily budget, the per-session allowance — and the
        process-wide concurrency slot must allow a fresh generation. A fresh report asked
        for in place of a cached one goes through exactly the same limits. The slot is
        released however this returns.

        The live mode uses the shared, process-wide provider, with a guard that charges the
        daily budget before every outbound attempt, retries included. The personal mode
        builds a provider for this one request from the session's key and **closes** it when
        the request ends, on every path; it is never cached and never used for another
        session or another mode. A failed personal request is reported as such: nothing
        retries it with the shared key. Every message built from an exception is redacted,
        and in the personal mode the key's own value is scrubbed as well, whatever its shape.
        """
        sink = sink or NullSink()
        personal = request.personal

        # 1. A labelled fixture's numbers are invented. The pipeline refuses this too
        #    (SyntheticPredictionError), which is the real enforcement; this is the message
        #    a person should see instead of a traceback.
        if self.selection.synthetic:
            return ResearchResult(
                kind=REFUSED, key=request.key, message=SYNTHETIC_REFUSAL, icon=":material/science:"
            )
        # 2. Hosted: TERMS_OF_USE.md accepted first, checked on the server.
        if not self.session.may_generate(self.policy.hosted):
            return ResearchResult(
                kind=REFUSED,
                key=request.key,
                message=terms.NOT_ACCEPTED,
                icon=":material/gavel:",
                severity="warning",
            )
        # 3. A personal request needs this session's own key.
        if personal and not self.session.has_personal_key:
            return ResearchResult(
                kind=REFUSED, key=request.key, message=NO_PERSONAL_KEY, icon=":material/key_off:"
            )
        # 4. The length check the widget's own limit usually prevents reaching.
        too_long = self.question_too_long(request.question)
        if too_long is not None:
            return ResearchResult(kind=REFUSED, key=request.key, notice=too_long)

        # 5-6. The cache, for an eligible request only.
        identity = None if personal else self.cache_identity(request.question, request.settings)
        if request.use_cache:
            serving = self.serve_cached(identity, request.key)
            if serving is not None:
                return ResearchResult(
                    kind=CACHED,
                    report=self.store.load(request.key).report,
                    key=request.key,
                    serving=serving,
                )
        # 7-9. This app's own limits.
        blocker = self.blocker_for(request.mode)
        if blocker is not None:
            return ResearchResult(kind=REFUSED, key=request.key, notice=blocker)

        # 10. The process-wide concurrency slot, released however this block exits.
        with self.hosting.gate.slot() as got:
            if not got:
                return ResearchResult(
                    kind=REFUSED,
                    key=request.key,
                    notice=access.hosting_notice("busy", hosted=self.policy.hosted),
                )
            # 11. Filled by another visitor while this one waited for the slot.
            if request.use_cache:
                serving = self.serve_cached(identity, request.key)
                if serving is not None:
                    return ResearchResult(
                        kind=CACHED,
                        report=self.store.load(request.key).report,
                        key=request.key,
                        serving=serving,
                    )
            if not personal and self.policy.hosted:  # a hosted limit only
                self.session.charge_session_allowance()
            self.store.forget_serving(request.key)  # a fresh report replaces a cached one
            if personal:
                guard = self.hosting.personal_attempt_guard(self.policy.all_off)
            else:
                guard = self.hosting.shared_attempt_guard(
                    self.policy.shared_off, self.policy.all_off, count_budget=self.policy.hosted
                )
            secret = self.session.reveal_personal_key() if personal else None
            opened: list = []  # this call's personal provider, local to this call only
            try:
                outcome, llm = self._generate(request, secret, opened, guard, sink)
            finally:
                for provider_ in opened:  # closed on success and on every failure path
                    provider_.close()
                opened.clear()
                del secret

        if outcome.kind == FAILED:
            return outcome
        # 16. The report is this session's, bound to the digest it was made for.
        report = outcome.report
        self.store.save(
            report_store.StoredReport(key=request.key, report=report, digest=self.digest)
        )
        self.store.set_current(request.mode, request.key)
        if identity is not None:
            self.hosting.cache.put(identity, report)  # refuses anything not clean or complete
        # 17. Failure recording and quota pauses.
        return self._record_failure(request, outcome, llm)

    # -- internals ---------------------------------------------------------------------

    def _record_failure(
        self, request: ResearchRequest, outcome: ResearchResult, llm: Any
    ) -> ResearchResult:
        """Step 17: what a returned ``llm_error`` report does to this session."""
        report = outcome.report
        if report.status != "llm_error":
            # That may have been the last allowed request: the interface should redraw with
            # generation unavailable.
            rerun = self.blocker_for(request.mode) is not None
            return ResearchResult(
                kind=GENERATED,
                report=report,
                key=request.key,
                requests_sent=outcome.requests_sent,
                rerun=rerun,
            )
        record = access.FailureRecord(llm.failure, llm.error_message, llm.hosting_limit)
        self.store.record_failure(request.key, record)
        result = ResearchResult(
            kind=GENERATED,
            report=report,
            key=request.key,
            failure=record,
            requests_sent=outcome.requests_sent,
        )
        if request.personal and llm.failure is not None and llm.failure.kind == "auth":
            # A rejected key is useless; do not keep holding it.
            return _with(result, clear_personal_key=True, rerun=True)
        if request.personal:
            pause = access.pause_for(llm.failure, request.key)
            if pause is not None:  # established daily exhaustion only
                self.session.record_personal_pause(pause)
                return _with(result, rerun=True)
        elif self.hosting.shared_pause.record(llm.failure):  # every session sees it
            self.session.record_shared_pause_key(request.key)
            return _with(result, rerun=True)
        if llm.hosting_limit:
            return _with(result, rerun=True)
        if self.blocker_for(request.mode) is not None:
            return _with(result, rerun=True)
        return result

    def _safe(self, e: BaseException, secret: str | None) -> str:
        text = redact(e, 300)
        for value in self.resources.secret_values():  # the server's own key and HF token
            text = access.scrub(text, value)
        return access.scrub(text, secret)

    def _generate(
        self,
        request: ResearchRequest,
        secret: str | None,
        opened: list,
        guard: Callable[[], None],
        sink: ProgressSink,
    ) -> tuple[ResearchResult, Any]:
        """Build the provider, run the pipeline, and report what came back.

        A personal provider is appended to ``opened`` the moment it exists, so the caller
        closes it whatever happens next — including a resource that fails to build after it.
        """
        status = self.status
        personal = request.personal
        try:
            if personal:
                inner = self.resources.personal_provider(status.personal_model, secret)
                opened.append(inner)
            else:
                inner = self.resources.provider(status.provider, status.model)
            # Per request, so a failure recorded here belongs to this session only.
            llm = access.FailureRecorder(inner, secret, guard, deadline_s=self.policy.deadline_s)
            del inner
            if status.runtime:  # no index on disk: a fresh in-memory one, never saved
                handle = None
                emb = self.resources.embedder(status.index_model)
            else:
                handle = self.resources.index(str(status.index_path))
                emb = self.resources.embedder(handle.store.model_id)
        except (LLMError, ValueError) as e:
            return ResearchResult(
                kind=FAILED,
                key=request.key,
                message=LIVE_UNAVAILABLE.format(detail=self._safe(e, secret)),
            ), None
        except Exception as e:  # missing packages, gated model access, network, memory
            model_id = status.index_model or "the embedding model"
            message = hosting_mode.resource_problem(
                e, model_id, self.resources.secret_values(), hosted=self.policy.hosted
            )
            return ResearchResult(
                kind=FAILED,
                key=request.key,
                message=access.scrub(message, secret),
                icon=":material/cloud_off:",
            ), None

        self.session.count_generation()
        meter = self._meter(request.settings.get("key_source") or "unknown")
        sink.start()

        def progress(stage: str) -> None:
            sink.progress(stage)

        def on_event(kind: str, info: Mapping[str, Any]) -> None:
            meter.stage("gemini" if kind in ("gemini_request", "generating") else kind)
            sink.event(kind, info)

        sent = [0]

        def count_request() -> None:  # every outbound attempt, retries included
            sent[0] += 1
            meter.gemini_requests = sent[0]
            on_event("gemini_request", {"request": sent[0]})

        llm.add_before_attempt(count_request)

        try:
            report = self._run_pipeline(request, llm, emb, handle, progress, on_event)
        except Exception as e:  # the pipeline handles API errors itself; this is a backstop
            meter.finish("error")
            sink.finish("error", ok=False)
            return ResearchResult(
                kind=FAILED,
                key=request.key,
                message=UNEXPECTED.format(kind=type(e).__name__, detail=self._safe(e, secret)),
                requests_sent=sent[0],
            ), None
        meter.finish(report.status)
        llm.forget()
        if report.generation is not None and report.generation.error:
            report.generation.error = access.scrub(report.generation.error, secret)
        ok = report.status in ("complete", "insufficient_evidence")
        sink.finish(report.status, ok=ok)
        out = ResearchResult(kind=GENERATED, report=report, key=request.key, requests_sent=sent[0])
        return out, llm

    def _run_pipeline(self, request, llm, emb, handle, progress, on_event):
        """The existing pipeline, called exactly as the application called it."""
        selection = self.selection
        common = dict(
            predictions=selection.predictions,
            provenance=selection.provenance,
            context=selection.context,
            vocabulary=selection.vocabulary,
            prediction_limitations=(
                None if selection.origin == "reference" else selection.limitations
            ),
            synthetic=selection.synthetic,
            embedder=emb,
            provider=llm,
            config=self.pipeline_config(request.settings),
            progress=progress,
            events=on_event,
        )
        # Reached through the module, not a name bound at import, so a test that replaces
        # research_pipeline.run_research reaches the controller as it reached the script.
        run_research = research_pipeline.run_research
        if self.status.runtime:
            return run_research(
                request.question,
                store=hosting_mode.runtime_store(emb),
                search_fn=hosting_mode.bounded_search(),
                **common,
            )
        with handle.lock:
            # Without "save", work on a copy so the cached index stays as it is on disk.
            save = request.settings["save"]
            store = handle.store if save else copy.deepcopy(handle.store)
            report = run_research(request.question, store=store, **common)
            if save and report.retrieval.added_to_index:
                store.save(handle.path)
            return report

    def _meter(self, key_source: str):
        if self._meter_factory is not None:
            return self._meter_factory(key_source)
        return diagnostics.ReportMeter(diagnostics.next_report_no(), key_source)


def _with(result: ResearchResult, **changes: Any) -> ResearchResult:
    """``result`` with ``changes`` applied."""
    return replace(result, **changes)
