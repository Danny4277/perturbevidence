"""PerturbEvidence: Streamlit front end for the literature-grounded research pipeline.

    streamlit run app/streamlit_app.py

Four access modes: a historical example report (offline, no API key), live reports with
the Gemini key configured on the server, live reports with a visitor's own key held for
their browser session only, and local installation instructions. CellGemma predictions
are precomputed; questions never create new predictions. Deep links:
``?mode=example|live|personal|local`` and ``?tab=Report|Publications|Prediction|Provenance``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import (  # noqa: E402
    access,
    content,
    controller,
    diagnostics,
    hosting_mode,
    limits,
    report_store,
    resources,
    styles,
    terms,
    views,
)
from app import view_models as vm  # noqa: E402
from src.pipelines.prediction_selection import (  # noqa: E402
    REFERENCE_ID,
    PredictionSelectionError,
    available_selections,
)

EXAMPLE, LIVE, PERSONAL, LOCAL = access.EXAMPLE, access.LIVE, access.PERSONAL, access.LOCAL
GENERATING = (LIVE, PERSONAL)  # the modes that call Gemini, each with its own quota scope
HOSTED = resources.hosted()  # environment or a top-level Streamlit secret
TABS = ["Report", "Publications", "Prediction", "Provenance"]
DEFAULT_QUESTION = content.SUGGESTED_QUESTIONS[0][1]

st.set_page_config(
    page_title=f"{content.PRODUCT_NAME} — {content.TAGLINE}",
    page_icon=str(Path(__file__).parent / "assets" / "favicon.png"),
    layout="wide",
)
styles.apply()
state = st.session_state
# This session's reports, and everything kept about them: the request-keyed reports
# themselves, the display pointer per generation mode, the verified prediction digest each
# report was made for, its failure record and its cache-serving record. The store is a view
# over this session's own state under the same keys the app has always used, so a session's
# lifetime, isolation and clearing behaviour are unchanged (app/report_store.py).
store = report_store.SessionReportStore(state)
state.setdefault("generation_count", 0)  # LLM pipeline runs started in this session
state.setdefault("question_text", DEFAULT_QUESTION)
state.setdefault("question_nonce", 0)  # bumped to re-seed the input with a suggestion
state.setdefault("show_intro", True)
# Which prediction this session is about: None means the committed reference prediction.
# Only a local install with a registry can change it; the hosted app never reads it.
state.setdefault("prediction_id", None)
# The visitor's own key: an access.PersonalKey, in this session's memory and nowhere else.
state.setdefault("personal_key", None)
state.setdefault("key_nonce", 0)  # bumped to give the key form a fresh, empty widget
# Personal-key daily pause, this session only. The shared key's pause is process-wide
# (limits.SharedPause), because every visitor uses the same shared project.
state.setdefault("pauses", {})
state.setdefault("shared_pause_key", None)  # request key, when this session hit it
state.setdefault("shared_reports_used", 0)  # fresh shared-key generations this session

params = st.query_params


def use_suggestion(question: str) -> None:
    """Put a suggested question in the input. Never calls Gemini.

    A form widget keeps its own value once created, so the key is re-seeded to make
    the box show the suggestion.
    """
    state.question_text = question
    state.question_nonce += 1


def switch_mode(mode_id: str) -> None:
    state.mode = mode_id


def forget_personal_key() -> None:
    """Drop the key from the session: the application reference, any key-field widget state,
    and the personal quota pause (it belonged to that key's project). The shared key's pause
    is untouched."""
    state.personal_key = None
    for name in [k for k in state if str(k).startswith(access.KEY_WIDGET_PREFIX)]:
        try:
            del state[name]
        except Exception:  # a widget being drawn this run; the nonce below retires it
            state[name] = ""
    state.pauses.pop(access.PERSONAL_SCOPE, None)
    state.key_nonce += 1


secrets = resources.secrets


def shared_off() -> bool:
    """Administrator switch: no fresh shared-key reports. Read on every run and before
    every shared-key attempt, so it acts at once."""
    return limits.switch_on(limits.ENV_DISABLE_SHARED, os.environ, secrets())


def all_off() -> bool:
    """Administrator switch: no fresh reports at all, shared or personal. Read on every run
    and before every attempt with either key. Cached reports and the example still open."""
    return limits.switch_on(limits.ENV_DISABLE_ALL, os.environ, secrets())


def browser_timezone() -> str | None:
    try:
        return st.context.timezone
    except Exception:  # older Streamlit, or no browser (tests)
        return None


# ----------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown(f"### {content.PRODUCT_NAME}")
    st.caption(content.TAGLINE)
    mode = st.radio(
        "Mode",
        access.MODE_IDS,
        index=access.MODE_IDS.index(access.mode_from_param(params.get("mode"))),
        format_func=lambda m: access.mode_label(m, HOSTED),
        key="mode",
        help="The example needs no API key, network or model download. A personal API key "
        "is held for this browser session only.",
    )
    resources.started()  # one startup metrics line per process
    status = resources.live_status()
    hosting = resources.hosting()
    CFG = hosting.config
    st.divider()
    st.markdown("**Live setup**")
    st.caption(f"LLM: {status.provider} · `{status.model}`")
    if status.provider == "gemini":
        found = "detected" if status.key_present else "not found"
        if HOSTED:
            st.caption(f"Server API key (shared): {found}")
        else:
            st.caption(f"{access.LOCAL_KEY_SOURCE}: {found}")
    st.caption(f"Personal key: {'set for this session' if state.personal_key else 'not set'}")
    if HOSTED:
        st.caption(
            f"Shared key today: {hosting.budget.remaining} of {CFG.shared_daily_requests} "
            "requests left (this app's budget)"
        )
    if status.runtime:
        st.caption(f"Index: built for each report from Europe PMC · `{status.index_model}`")
    else:
        st.caption(
            f"Index: {status.index_size} papers · `{status.index_model or 'none'}`"
            if status.index_present
            else "Index: not found"
        )
    if resources.diagnostics_enabled():
        with st.expander("Diagnostics (deployment testing)", icon=":material/monitoring:"):
            st.caption(
                "Process figures only: no question, report, key or visitor information. "
                "Shown while BIOCOPILOT_DIAGNOSTICS is on."
            )
            st.json(diagnostics.snapshot(), expanded=True)
            if diagnostics.RECENT:
                st.markdown("**Recent fresh reports (this process)**")
                st.dataframe(list(diagnostics.RECENT), hide_index=True)
    with st.expander("Advanced settings", icon=":material/tune:"):
        st.caption("Defaults suit most questions. These apply to live reports only.")
        k = st.slider(
            "Abstracts given to the LLM",
            4,
            20,
            12,
            key="k",
            disabled=mode not in GENERATING,
            help="How many of the highest-ranked papers are put in the prompt.",
        )
        fetch = st.toggle(
            "Search Europe PMC for new papers",
            value=True,
            key="fetch",
            disabled=mode not in GENERATING or status.runtime,
            help="Always on here: this app keeps no index between reports."
            if status.runtime
            else "Off: only papers already in the local index are considered.",
        )
        save = st.toggle(
            "Save new papers to the shared index",
            value=False,
            key="save",
            disabled=mode not in GENERATING or not fetch or status.runtime,
            help="Not available here: this app keeps nothing between reports."
            if status.runtime
            else "Off: new papers are used for this report only and the index on disk is "
            "unchanged.",
        )
    if store.list() and st.button(
        "Clear generated reports", icon=":material/delete:", key="clear_reports"
    ):
        store.clear()
        st.rerun()

# ----------------------------------------------------------------------------- header
# Which prediction this page is about. The hosted app is fixed to its approved reference
# prediction and shows no selector; a local install may point BIOCOPILOT_REGISTRY at a
# registry of its own artifacts. A selection that fails to load is reported and the page
# stays on the prediction it already had: it never becomes MYC/K562 by default.
REGISTRY_ROOT = None if HOSTED else resources.registry_root()
# Engineering-test state only, and impossible while hosted: lets a synthetic fixture be
# selected so the integration can be shown working on a second prediction. Every such
# prediction is labelled a fixture wherever it appears.
ALLOW_SYNTHETIC = bool(REGISTRY_ROOT) and resources.allow_synthetic_predictions()
# The selected id is honoured whether or not a registry is configured now. Ignoring it when
# the registry configuration has gone would put the reference prediction's heading over a
# session that asked about an imported one: the selection must fail instead, and
# ``select_prediction`` refuses an artifact id with no registry to verify it against.
_wanted = state.prediction_id
# Re-verified on every run, not once per session: an artifact that was valid when it was
# selected and has since been deleted, edited or unregistered must fail here.
selection_error = None
try:
    selection = resources.selection(_wanted, REGISTRY_ROOT, ALLOW_SYNTHETIC)
except PredictionSelectionError as e:
    # No fallback. Falling back to the reference prediction would leave the page working,
    # which is the problem: the visitor asked about one experiment and would be reading
    # another one's heading. The page stops instead, says what failed, and offers the
    # selector so a valid prediction can be chosen.
    selection, selection_error = None, str(e)
predictions = selection.predictions if selection else None
provenance = selection.provenance if selection else None
views.header()

if selection_error is not None:
    # Nothing below this point may run: no report, no tabs, no downloads, no generation.
    # Nothing is current either: with no verified prediction there is nothing for a report
    # pointer to be about, so it is dropped rather than left aimed at the last one.
    store.clear_current()
    st.error(
        f"**{state.prediction_id or 'The selected prediction'}** could not be verified, so "
        f"it is not selected and no report is shown for it.\n\n{selection_error}",
        icon=":material/block:",
    )
    st.caption(
        "Nothing has been substituted for it: a report about another prediction would be "
        "about another experiment. Choose a prediction that verifies to continue."
    )
    # The ordinary selector's widget value is stale now and would reset itself to the first
    # entry, which is the reference prediction: a silent substitution. A separate picker
    # that starts on a placeholder is used instead, and the failed id stays on the page.
    state.pop("prediction_choice", None)
    chosen = views.prediction_recovery_selector(
        available_selections(REGISTRY_ROOT, allow_synthetic=ALLOW_SYNTHETIC),
        state.prediction_id,
    )
    if chosen is not None:
        state.prediction_id = None if chosen == REFERENCE_ID else chosen
        store.clear_current()
        state.pop("prediction_recovery", None)
        st.rerun()
    views.about()
    views.terms_of_use()
    st.stop()

# The prediction that was actually verified on this run. The report pointer is checked
# against it, not against the id it was selected by: an artifact re-registered under the
# same id with different biology, a different model revision or different provenance has a
# different digest, and a report generated under the old one is dropped from view rather
# than shown under the new one's banner.
DIGEST = selection.cache_digest()
store.invalidate_stale_pointers(DIGEST)

_shown = store.current(mode)
report = _shown.report if _shown is not None else None
showing_report = report is not None or mode == EXAMPLE
# The personal-key and install modes put their own panel first: the page has to change
# visibly when one is picked, not below a screen of onboarding.
focused = mode == LOCAL
if mode in (PERSONAL, LOCAL):
    st.subheader(access.mode_label(mode, HOSTED))
if focused:
    views.local_install_panel()
    st.divider()
elif mode == PERSONAL:
    key_error = state.pop("key_error", None)
    if key_error:
        st.error(key_error, icon=":material/key_off:")
    submitted = views.personal_key_panel(
        has_key=state.personal_key is not None,
        problems=status.personal_problems,
        form_nonce=state.key_nonce,
        on_remove=forget_personal_key,
    )
    if submitted is not None:
        new_key, problem = access.check_key(submitted)
        del submitted  # the raw text is not kept past this point
        if new_key is None:
            state.key_error = problem  # shown once, above a fresh, empty field
            state.key_nonce += 1
        else:
            forget_personal_key()  # a new key is a new project: no inherited pause
            state.personal_key = new_key
        st.rerun()
    st.divider()
elif not showing_report or state.show_intro:
    views.intro()
    views.mode_cards(HOSTED)
views.how_it_works(expanded=not showing_report and mode not in (PERSONAL, LOCAL))
if REGISTRY_ROOT:
    chosen = views.prediction_selector(
        available_selections(REGISTRY_ROOT, allow_synthetic=ALLOW_SYNTHETIC),
        selection.prediction_id,
        selection.describe(),
    )
    if chosen is not None and chosen != selection.prediction_id:
        # A new prediction is a new subject. Reports already generated keep their own
        # context and stay in the session, but none of them is shown under the new
        # prediction's banner: the current pointer is dropped rather than relabelled.
        state.prediction_id = chosen
        store.clear_current()
        state.show_intro = True
        st.rerun()
views.prediction_banner(selection.context, provenance, selection=selection)


# The research controller owns the orchestration: the gate order, the cache lookups, the
# generation slot, the provider lifecycle, the request accounting and the failure handling.
# It is built fresh on every run against the prediction verified above, and it imports no
# Streamlit: everything it needs from this process arrives here (app/controller.py). What
# stays on this side is the interface's own work -- the status box, the panels, the
# messages, forgetting a rejected key and rerunning the script.
CONTROLLER = controller.ResearchController(
    selection=selection,
    hosting=hosting,
    status=status,
    store=store,
    session=controller.SessionState(state),
    resources=controller.Resources(
        provider=resources.provider,
        personal_provider=resources.personal_provider,
        embedder=resources.embedder,
        index=resources.index,
        secret_values=resources.secret_values,
        index_version=lambda: resources.index_version(status.index_path, status.runtime),
    ),
    policy=controller.Policy(
        hosted=HOSTED,
        shared_off=shared_off,
        all_off=all_off,
        suggestions=content.SUGGESTED_QUESTIONS,
        browser_timezone=browser_timezone,
    ),
)


class StatusSink:
    """Generation progress, drawn as Streamlit's own status box.

    Opened when generation actually begins, so a provider or embedding model that cannot
    be built shows its error in the page with no progress box above it, as before. The box
    stays entered until ``close``, so anything the interface draws about the result lands
    inside it, which is where an unexpected pipeline error has always appeared.
    """

    def __init__(self) -> None:
        self.box = None

    def start(self) -> None:
        self.box = st.status("Generating report…", expanded=True)
        self.box.__enter__()

    def _say(self, label: str) -> None:
        if label and self.box is not None:
            self.box.update(label=label)
            self.box.write(label)

    def progress(self, stage: str) -> None:
        self._say(vm.STAGE_LABELS.get(stage, stage))

    def event(self, kind: str, info: dict) -> None:
        self._say(vm.event_label(kind, info))

    def finish(self, report_status: str, ok: bool) -> None:
        if self.box is None:
            return
        if report_status == "error":  # the pipeline raised; no report status to show
            self.box.update(label="Report generation failed", state="error")
            return
        self.box.update(
            label=f"Report ready: {report_status.replace('_', ' ')}",
            state="complete" if ok else "error",
            expanded=False,
        )

    def close(self) -> None:
        if self.box is not None:
            self.box.__exit__(None, None, None)
            self.box = None


def identity_for(question: str, settings: dict) -> limits.CacheIdentity | None:
    """The cache identity of this request, or ``None`` when it may not be cached: only a
    predefined suggested question, with the approved settings, on the hosted shared key."""
    return CONTROLLER.cache_identity(question, settings)


def serve_cached(question: str, settings: dict) -> bool:
    """Show a cached report if there is one. No slot, no budget, no session count.

    The question and the settings are passed, not a cache identity: the controller derives
    the identity and the request key from its own verified selection, so this cannot ask
    for one prediction's cached report while another prediction is selected.
    """
    if CONTROLLER.serve_cached(question, settings) is None:
        return False
    state.show_intro = False
    return True


def personal_blocker() -> access.Notice | None:
    return CONTROLLER.personal_blocker()


def shared_blocker() -> access.Notice | None:
    return CONTROLLER.shared_blocker()


def shared_pause() -> access.Pause | None:
    return CONTROLLER.shared_pause()


def generate(question: str, settings: dict, gen_mode: str, use_cache: bool = True) -> None:
    """Ask the controller for one report, and draw whatever came back.

    Every decision about whether to generate, what to send and what to record belongs to
    the controller; the order of its gates is documented there and in
    ``docs/phase7b/architecture.md``. This function renders the outcome.

    The request is built by the controller, so the key always describes this question,
    these settings and the prediction verified on this run.
    """
    request = CONTROLLER.build_request(question, settings, gen_mode, use_cache=use_cache)
    sink = StatusSink()
    try:
        show_result(CONTROLLER.run(request, sink), gen_mode)
    finally:
        sink.close()


def show_result(result: controller.ResearchResult, gen_mode: str) -> None:
    """Draw a result: a refusal panel, a plain message, or nothing when a report is ready.

    A ready report is not drawn here. It is in the session now, and the tabs below render
    whatever the current pointer names, which is what they have always done.
    """
    if result.kind in (controller.GENERATED, controller.CACHED):
        state.show_intro = False
    if result.notice is not None:
        views.failure_panel(result.notice, HOSTED, switch_mode, gen_mode)
    elif result.message:
        say = st.warning if result.severity == "warning" else st.error
        if result.icon:
            say(result.message, icon=result.icon)
        else:
            say(result.message)
    if result.clear_personal_key:
        forget_personal_key()  # a rejected key is useless; do not keep holding it
    if result.rerun:
        st.rerun()  # redraw with a new limit, a pause or a cleared key in force


def failure_notice(record: access.FailureRecord, personal: bool) -> access.Notice:
    if record.hosting_limit:
        return access.hosting_notice(
            record.hosting_limit,
            limit=CFG.shared_daily_requests,
            resets_at=hosting.budget.resets_at(),
            browser_tz=browser_timezone(),
            hosted=HOSTED,
        )
    return access.quota_notice(
        record.failure,
        hosted=HOSTED,
        browser_tz=browser_timezone(),
        message=record.message,
        personal=personal,
    )


def _current_failure_is(kind: str, gen_mode: str) -> bool:
    """True when the report on show already explains this hosting limit (no duplicate)."""
    shown = store.current(gen_mode)
    record = shown.failure if shown is not None else None
    return bool(record and record.hosting_limit and f"hosting_{record.hosting_limit}" == kind)


def _offer_cached_reports() -> None:
    """While fresh shared-key reports are unavailable, cached suggested questions still
    open: they make no Gemini request."""
    defaults = {
        **limits.APPROVED_SETTINGS,
        # From the controller, which is the single authority on the model a request may
        # name: a settings dict whose model disagreed with the configured one would be
        # refused, and must never be used to look an identity up either.
        "model": CONTROLLER.requested_model(LIVE),
        "key_source": access.key_source(LIVE, HOSTED),
    }
    available = []
    for label, text in content.SUGGESTED_QUESTIONS:
        identity = identity_for(text, defaults)
        if identity is not None and hosting.cache.contains(identity):
            available.append((label, text))
    if not available:
        return
    st.markdown("**Cached reports you can still open**")
    st.caption("Generated earlier for the suggested questions; opening one sends nothing.")
    for label, text in available:
        if st.button(f"Open cached report: {label}", key=f"cached_{label}"):
            if serve_cached(text, defaults):
                st.rerun()


# ----------------------------------------------------------------------------- body
extra_md = ""
if mode == EXAMPLE and selection.origin != "reference":
    # The historical example is a real report about the reference prediction. Showing it
    # under another prediction's banner would put one experiment's report beside another
    # experiment's heading, which is the relabelling this phase exists to prevent. It is
    # not re-captioned and not hidden from history: it is simply not this prediction's.
    report = None
    st.info(
        "The offline historical example is a recorded report about the reference "
        f"prediction. It is not shown while **{selection.label}** is selected; switch back "
        "to the reference prediction to read it.",
        icon=":material/history:",
    )
elif mode == EXAMPLE:
    example = resources.example()
    views.example_banner(example)
    st.text_area("Research question (as recorded)", example.report.question, disabled=True)
    report = example.report
    extra_md = (
        f"> {example.title}. {example.description}\n>\n"
        + "\n".join(f"> Annotation ({a.date}): {a.text}" for a in example.annotations)
        + "\n\n"
    )
elif focused:
    report = None  # its panel is drawn above; no report tabs in this mode
else:
    personal = mode == PERSONAL
    ready = status.personal_ready and state.personal_key is not None if personal else status.ready
    # Re-evaluated on every run: a Gemini daily pause covers this mode's quota scope only
    # and ends at the scheduled reset — per session for a personal key, process-wide for the
    # shared one. This app's own limits apply to the shared key only. Other modes, existing
    # reports, cached reports and downloads stay available.
    if personal:
        pause = access.active_pause(state.pauses, access.PERSONAL_SCOPE)
    else:
        pause = shared_pause()
    paused = pause is not None
    if paused:
        blocker = None
    else:
        blocker = personal_blocker() if personal else shared_blocker()
    if not personal:  # the personal panel above already lists what is missing
        for problem in status.problems:
            st.warning(problem, icon=":material/key_off:")
    # Shown unless the report on screen is the very failure that caused it (its own panel
    # already explains it). Another session's pause has no key here, so it always shows.
    if paused and (pause.key is None or store.current_key(mode) != pause.key):
        notice = access.quota_notice(
            pause.failure, hosted=HOSTED, browser_tz=browser_timezone(), personal=personal
        )
        views.failure_panel(notice, HOSTED, switch_mode, mode)
    elif blocker is not None and not _current_failure_is(blocker.kind, mode):
        views.failure_panel(blocker, HOSTED, switch_mode, mode)
    if not personal and (paused or blocker is not None):
        _offer_cached_reports()
    blocked = paused or blocker is not None
    if terms.required(HOSTED) and ready and not blocked:
        views.terms_acceptance(state)
    if not HOSTED and not personal:
        st.info(access.LOCAL_USAGE_NOTE, icon=":material/account_balance_wallet:")
    st.caption(content.DO_NOT_SUBMIT)
    st.markdown("**Suggested questions**")
    st.caption("These fill in the box below. Nothing is sent until you press Generate report.")
    cols = st.columns(len(content.SUGGESTED_QUESTIONS))
    for col, (label, text) in zip(cols, content.SUGGESTED_QUESTIONS, strict=True):
        col.button(
            label,
            key=f"suggest_{label}",
            on_click=use_suggestion,
            args=(text,),
            width="stretch",
            disabled=not ready or blocked,
        )
    with st.form("question"):
        question = st.text_area(
            "Research question",
            value=state.question_text,
            key=f"question_input_{state.question_nonce}",
            height=100,
            max_chars=CFG.max_question_chars,
        )
        c1, c2 = st.columns([1, 1])
        submitted = c1.form_submit_button(
            "Generate report", type="primary", disabled=not ready or blocked
        )
        regenerate = c2.checkbox(
            "Generate a fresh report",
            key="regenerate",
            help="Skip any report already shown in this session or cached for a suggested "
            "question. A fresh report counts against the same limits as any other.",
        )
    # Enforced on the server: whatever the widgets or session state say, k stays in range
    # and, on the hosted app, search stays on and index saving off.
    # Runtime retrieval (hosted, or local by choice) also forces search on and saving off.
    settings = hosting_mode.enforce_settings(
        {"k": k, "fetch": fetch, "save": save}, HOSTED or status.runtime
    )
    settings = {
        **settings,
        "model": CONTROLLER.requested_model(mode),
        # Which key, never the key: also keeps shared and personal reports apart.
        "key_source": access.key_source(mode, HOSTED),
    }
    if submitted and len(question.strip()) > CFG.max_question_chars:
        # Rejected before any cache lookup, slot or API call.
        views.failure_panel(
            access.hosting_notice("too_long", limit=CFG.max_question_chars),
            HOSTED,
            switch_mode,
            mode,
        )
    elif submitted and question.strip():
        # The prediction digest is part of the key: two experiments that share a question
        # and settings must not share a session slot, a failure record or a served marker.
        key = CONTROLLER.canonical_key(question.strip(), settings)
        if store.contains(key) and not regenerate:
            store.set_current(mode, key)
            st.toast("Showing the report already generated for this question and settings.")
        else:
            generate(question.strip(), settings, mode, use_cache=not regenerate)
    elif submitted:
        st.warning("Enter a research question first.")
    current = store.current_key(mode)
    _record = store.load(current)
    report = _record.report if _record is not None else None
    if report is None and ready and not blocked:
        st.caption("Ask a question to generate a report. Each report makes one Gemini request.")
        if HOSTED:
            st.caption(
                "On this hosted app a new report takes several minutes: about a hundred "
                "abstracts are searched for on Europe PMC and embedded on a shared CPU, "
                "Gemini then writes the report, and the first report after the app wakes "
                "also downloads the embedding model. How long it takes depends on Europe "
                "PMC and Gemini being available; if a literature search fails, the report "
                "says so. Cached suggested questions open at once."
            )
        elif status.runtime:
            st.caption(
                "A new report takes a few minutes: up to about a hundred abstracts are "
                "searched for on Europe PMC and embedded with EmbeddingGemma on this "
                "computer, then Gemini writes the report. The first report also downloads "
                "the embedding model. Times and paper counts vary with Europe PMC and Gemini."
            )
    elif personal and state.personal_key is None and status.personal_ready:
        st.caption("Enter your personal API key above to generate a report.")
    if report is not None and report.status == "llm_error" and _record.failure is not None:
        views.failure_panel(failure_notice(_record.failure, personal), HOSTED, switch_mode, mode)

if report is not None:
    # The record behind whatever is on show, for its cache-serving caption. In the example
    # mode there is no session record at all: the historical report is a committed file.
    shown_record = store.current(mode)
    default_tab = params.get("tab") if params.get("tab") in TABS else "Report"
    t_report, t_pubs, t_pred, t_prov = st.tabs(TABS, default=default_tab)
    with t_report:
        views.report_tab(
            report, extra_md, served=shown_record.serving if shown_record is not None else None
        )
    with t_pubs:
        views.publications_tab(report)
    with t_pred:
        # The report, this tab, the provenance tab and the downloads all describe the same
        # prediction: the session key carries the prediction digest, so a report generated
        # for another prediction cannot be the current one here. This stays as a last check
        # against the files on disk having changed under a report already in the session.
        if not vm.same_tokens(report.model_predictions, predictions):
            st.warning(
                "This report's tokens differ from the prediction currently selected. The "
                "report is shown as generated; the tab below describes the selection."
            )
        views.prediction_tab(predictions, selection)
    with t_prov:
        views.provenance_tab(report)

views.about()
views.terms_of_use()
