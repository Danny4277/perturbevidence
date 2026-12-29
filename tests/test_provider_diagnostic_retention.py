"""Phase 7B.1: an application provider keeps no classified failure diagnostic.

``GeminiProvider.last_failure`` is written on every failed call and is not cleared by a
later successful one. That is right for a standalone caller -- the CLI's
``--show-error-detail`` reads it after the run -- and wrong for the application, whose
shared provider is built once per process by ``st.cache_resource`` and reused by every
session. The classification kept there is the provider's own: it has been through
``redact``, but not through ``app.access.FailureRecorder``, which sanitizes a *copy*. So the
original, including a credential fragment the application would have dropped, could sit on
a shared object and outlive both the request and the session that caused it.

The correction is one keyword-only argument, ``retain_last_failure``, defaulting to the
behaviour that was there before, with both application factories passing ``False``.

Everything here is offline: the real :class:`~src.models.llm.GeminiProvider` over an
injected fake client, no SDK, no transport, no network and no real credential. Every key
and marker is a fabricated string.
"""

import copy
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import access, resources  # noqa: E402
from src.models.api_errors import MAX_MESSAGE  # noqa: E402
from src.models.llm import GeminiProvider, LLMError, MockLLMProvider  # noqa: E402
from src.retrieval import europe_pmc  # noqa: E402
from tests import netguard  # noqa: E402
from tests.test_api_errors import load  # noqa: E402
from tests.test_personal_key import fixture_papers  # noqa: E402

#: A fabricated value of no recognised credential shape, long enough to be cut across the
#: classifier's own 200-character bound and leave a beginning behind.
MARKER = "SYNTHSECRETabcdefghijklmnopqrstu"
#: Written immediately before the marker, so a short beginning of it can be told apart
#: from a coincidence. Only an opening frame: a cut through the credential removes
#: everything after the surviving characters (see Phase 7B finding 15).
OPEN_FRAME = "ZQXJV"
#: A fabricated key, shaped like Gemini's but not one.
FAKE_KEY = "AIzaSyFAKEfakeFAKEfakeFAKEfakeFAKEfake00"

CLASSIFIED = [
    pytest.param("real", "400-api-key-invalid.json", 400, "auth", id="http-400"),
    pytest.param("synthetic", "429-daily-quota-failure.json", 429, "daily_quota", id="http-429"),
]


class ApiError(Exception):
    """An SDK-shaped error carrying a committed fixture body. Never leaves this process."""

    def __init__(self, code: int, body: dict) -> None:
        error = body.get("error", body)
        super().__init__(error.get("message", "error"))
        self.code = code
        self.status = error.get("status")
        self.message = error.get("message")
        self.details = body


def body_with_marker(kind: str, name: str, prefix_len: int = 4) -> dict:
    """The fixture, with its message padded so the classifier's bound cuts through the
    marker and leaves exactly ``prefix_len`` characters of it in ``ApiFailure.detail``."""
    body = copy.deepcopy(load(kind, name))
    padding = MAX_MESSAGE - len(OPEN_FRAME) - prefix_len
    assert padding >= 0
    body["error"]["message"] = "p" * padding + OPEN_FRAME + MARKER + " trailing upstream detail"
    return body


class FakeGenaiClient:
    """An offline stand-in for ``genai.Client``: raises or answers from a script."""

    def __init__(self, script=()) -> None:
        self.script = list(script)
        self.calls = 0
        self.closed = False
        outer = self

        class _Models:
            def generate_content(self, **_kwargs):
                outer.calls += 1
                item = outer.script.pop(0) if outer.script else '{"ok": true}'
                if isinstance(item, BaseException):
                    raise item
                return _Response(item)

        self.models = _Models()

    def close(self) -> None:
        self.closed = True


class _Response:
    def __init__(self, text: str) -> None:
        self.text = text
        self.candidates: list = []
        self.model_version = "gemini-offline-fake"
        self.usage_metadata = None


def generate(target):
    """One structured generation through the real signature."""
    return target.generate_json(
        system="system", prompt="prompt", schema={"type": "object"}, temperature=0.0
    )


def build(script=(), **kwargs) -> GeminiProvider:
    return GeminiProvider(model_id="gemini-offline-fake", client=FakeGenaiClient(script), **kwargs)


def failing(kind: str, name: str, code: int, prefix_len: int = 4) -> ApiError:
    return ApiError(code, body_with_marker(kind, name, prefix_len))


# --- the positive control: the diagnostic really was retained ----------------------


@pytest.mark.parametrize(("kind", "name", "code", "failure_kind"), CLASSIFIED)
def test_a_default_provider_retains_the_classified_diagnostic(kind, name, code, failure_kind):
    """Positive control, and the compatibility guarantee in one.

    Without the new argument the behaviour is exactly what it was: the classification is
    kept, it is the same object the ``LLMError`` carries, and its ``detail`` holds the
    marker fragment the classifier's own bound left behind. This is what a standalone
    caller reads, and it is what used to sit on the application's shared provider.
    """
    provider = build([failing(kind, name, code)], max_retries=0)

    with pytest.raises(LLMError) as raised:
        generate(provider)

    assert provider.last_failure is not None, "the default no longer retains a failure"
    assert provider.last_failure is raised.value.failure, "a different object was kept"
    assert provider.last_failure.kind == failure_kind
    assert provider.last_failure.http_status == code
    fragment = OPEN_FRAME + MARKER[:4]
    assert fragment in (provider.last_failure.detail or ""), (
        "the fixture does not actually leave a marker fragment in detail — "
        "the control proves nothing"
    )


def test_a_default_provider_still_retains_across_a_later_success():
    """The other half of the control: a success does not clear what a failure left."""
    provider = build(
        [failing("synthetic", "429-daily-quota-failure.json", 429), '{"ok": true}'],
        max_retries=0,
    )
    with pytest.raises(LLMError):
        generate(provider)
    kept = provider.last_failure
    assert kept is not None

    response = generate(provider)

    assert response.text == '{"ok": true}', "the second request did not succeed"
    assert provider.last_failure is kept, "the default no longer survives a success"


# --- retention disabled -------------------------------------------------------------


@pytest.mark.parametrize(("kind", "name", "code", "failure_kind"), CLASSIFIED)
def test_a_failure_leaves_nothing_behind_when_retention_is_off(kind, name, code, failure_kind):
    """The correction, against the same two classified failures as the control."""
    provider = build([failing(kind, name, code)], max_retries=0, retain_last_failure=False)

    with pytest.raises(LLMError) as raised:
        generate(provider)

    assert provider.last_failure is None, "a classified failure was retained"
    # Nothing about the classification itself changed: it reaches the caller in full.
    failure = raised.value.failure
    assert failure is not None and failure.kind == failure_kind
    assert failure.http_status == code
    assert OPEN_FRAME + MARKER[:4] in (failure.detail or ""), (
        "the raised failure lost the diagnostic the caller is entitled to"
    )
    assert raised.value.retryable == (failure.retryable and failure.kind not in ("auth",))


def test_retention_stays_off_through_transient_failures_and_retries():
    """Never assigned, not even briefly: the attribute is read after every attempt."""
    transient = failing("synthetic", "503-unavailable.json", 503)
    client = FakeGenaiClient([transient, transient, '{"ok": true}'])
    seen = []

    def watch(delay: float) -> None:
        seen.append(provider.last_failure)

    provider = GeminiProvider(
        model_id="gemini-offline-fake",
        client=client,
        max_retries=3,
        sleep=watch,
        retain_last_failure=False,
    )

    response = generate(provider)

    assert client.calls == 3, "the transient failures were not retried"
    assert response.text == '{"ok": true}'
    assert seen == [None, None], f"the failure was assigned between retries: {seen}"
    assert provider.last_failure is None


def test_retention_stays_off_when_a_failure_is_followed_by_a_success():
    provider = build(
        [failing("synthetic", "429-daily-quota-failure.json", 429), '{"ok": true}'],
        max_retries=0,
        retain_last_failure=False,
    )
    with pytest.raises(LLMError):
        generate(provider)
    assert provider.last_failure is None

    response = generate(provider)

    assert response.text == '{"ok": true}'
    assert provider.last_failure is None, "a success revealed a retained failure"


def test_retention_stays_off_across_several_sequential_failures():
    """What a shared provider actually sees: many requests, many failures, one object."""
    script = [
        failing("real", "400-api-key-invalid.json", 400),
        failing("synthetic", "429-daily-quota-failure.json", 429),
        failing("synthetic", "402-billing.json", 402),
        failing("synthetic", "429-bare.json", 429),
    ]
    provider = build([], max_retries=0, retain_last_failure=False)
    kinds = []
    for error in script:
        provider._client = FakeGenaiClient([error])
        with pytest.raises(LLMError) as raised:
            generate(provider)
        kinds.append(raised.value.failure.kind)
        assert provider.last_failure is None, f"{raised.value.failure.kind} was retained"

    assert len(set(kinds)) > 1, "the fixtures did not exercise different classifications"


def test_the_marker_is_absent_from_every_attribute_of_a_non_retaining_provider():
    """Finding 11's and 14's concern, applied to the provider object itself: after a
    shortened classified failure, nothing reachable on the provider holds the marker."""
    provider = build(
        [failing("synthetic", "429-daily-quota-failure.json", 429)],
        max_retries=0,
        retain_last_failure=False,
    )
    with pytest.raises(LLMError):
        generate(provider)

    held = []
    for name, value in vars(provider).items():
        if name == "_client":  # the test's own fake, which holds the script it was given
            continue
        text = repr(value)
        if MARKER[:4] in text or OPEN_FRAME in text:
            held.append(name)
    assert held == [], f"the marker is reachable on the provider through {held}"
    assert provider.last_failure is None


# --- the application's own factories ---------------------------------------------------


class _OfflineProvider(GeminiProvider):
    """The real provider over a fake client, recording how the factory built it."""

    built: list[dict] = []

    def __init__(self, *args, **kwargs):
        _OfflineProvider.built.append(
            {
                "retain_last_failure": kwargs.get("retain_last_failure", "ABSENT"),
                "key_source": "explicit" if kwargs.get("api_key") else "environment",
            }
        )
        kwargs.pop("api_key", None)
        kwargs.pop("client", None)
        super().__init__(*args, client=FakeGenaiClient(), **kwargs)


@pytest.fixture
def offline_factory(monkeypatch):
    """Point both application factories at the real provider over a fake client."""
    _OfflineProvider.built = []
    monkeypatch.setattr("app.resources.GeminiProvider", _OfflineProvider)
    resources.provider.clear()
    yield _OfflineProvider
    resources.provider.clear()


@pytest.mark.parametrize("has_key", [True, False], ids=["explicit-key", "environment-key"])
def test_the_shared_factory_disables_retention_on_both_construction_paths(
    offline_factory, monkeypatch, has_key
):
    """Both branches of ``resources.provider``: a configured key and the environment's."""
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("app.resources.secrets", dict)
    if has_key:
        monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)

    provider = resources.provider("gemini", "gemini-offline-fake")

    assert offline_factory.built == [
        {"retain_last_failure": False, "key_source": "explicit" if has_key else "environment"}
    ], "the shared factory did not disable retention on this construction path"

    provider._client = FakeGenaiClient([failing("real", "400-api-key-invalid.json", 400)])
    with pytest.raises(LLMError):
        generate(provider)
    assert provider.last_failure is None


def test_the_personal_factory_disables_retention_and_still_closes_the_provider(
    offline_factory,
):
    provider = resources.personal_provider("gemini-offline-fake", FAKE_KEY)

    assert offline_factory.built == [{"retain_last_failure": False, "key_source": "explicit"}], (
        "the personal factory did not disable retention"
    )
    client = provider._client

    provider._client = FakeGenaiClient([failing("real", "400-api-key-invalid.json", 400)])
    with pytest.raises(LLMError):
        generate(provider)
    assert provider.last_failure is None

    # Closure is unchanged: the reference is dropped and a closed provider refuses
    # further work. (Ownership itself is not exercised here: this harness injects the
    # client, so ``_owns_client`` is False and ``close`` has nothing of its own to shut.
    # ``tests/test_personal_key.py`` covers the owned-client case over a mock transport.)
    provider._client = client
    assert provider._owns_client is False, "the harness unexpectedly owns its client"
    provider.close()
    assert provider._client is None, "close no longer drops the client"
    with pytest.raises(LLMError, match="closed"):
        generate(provider)


def test_the_shared_provider_is_still_reused_across_independent_sessions(
    offline_factory, monkeypatch
):
    """Caching is untouched -- which is why retention had to be disabled at construction
    rather than cleared after a request."""
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    monkeypatch.setattr("app.resources.secrets", dict)

    first = resources.provider("gemini", "gemini-offline-fake")
    second = resources.provider("gemini", "gemini-offline-fake")

    assert first is second, "the shared provider is no longer process-cached"
    assert len(offline_factory.built) == 1, "the provider was rebuilt per lookup"

    # One session's failure leaves nothing for the next session to read.
    first._client = FakeGenaiClient([failing("synthetic", "429-daily-quota-failure.json", 429)])
    with pytest.raises(LLMError):
        generate(first)
    assert second.last_failure is None, "a second session could read the first's failure"


# --- the factory contract, whatever the name's spelling -------------------------------


@pytest.fixture
def offline_everywhere(monkeypatch):
    """The real provider over a fake client, wherever either module constructs one.

    ``resources.provider`` builds a Gemini provider itself for the exact name ``"gemini"``
    and otherwise delegates to ``get_provider``, which lowercases the name and resolves an
    empty one from the environment -- so the delegating path reaches a real Gemini provider
    too. Both are patched here, and the argument each was given is recorded.
    """
    built: list[dict] = []

    class Offline(GeminiProvider):
        def __init__(self, *args, **kwargs):
            built.append(
                {
                    "retain_last_failure": kwargs.get("retain_last_failure", "ABSENT"),
                    "key_source": "explicit" if kwargs.get("api_key") else "environment",
                }
            )
            kwargs.pop("api_key", None)
            kwargs.pop("client", None)
            super().__init__(*args, client=FakeGenaiClient(), **kwargs)

    monkeypatch.setattr("app.resources.GeminiProvider", Offline)
    monkeypatch.setattr("src.models.llm.GeminiProvider", Offline)
    monkeypatch.setattr("app.resources.secrets", dict)
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    monkeypatch.setenv("BIOCOPILOT_LLM_PROVIDER", "gemini")
    resources.provider.clear()
    yield built
    resources.provider.clear()


@pytest.mark.parametrize(
    "name",
    ["gemini", "Gemini", "GEMINI", ""],
    ids=["lowercase", "mixed-case", "uppercase", "empty-resolves-to-gemini"],
)
def test_every_accepted_gemini_spelling_disables_retention(offline_everywhere, name):
    """Correction 1. Reproduced on the previous commit: ``"gemini"`` gave 0/62 retained
    diagnostics across 31 truncation positions and two classified fixtures, while
    ``"Gemini"``, ``"GEMINI"`` and ``""`` each gave 62/62 -- the exact-name check ran before
    the delegation that accepts those spellings. The UI normalizes the name before calling
    the factory, so this was a factory-contract gap with no production exposure.

    The invariant has no spelling in it: every provider an application factory builds has
    retention disabled.
    """
    retained = []
    for kind, fixture, code in (
        ("real", "400-api-key-invalid.json", 400),
        ("synthetic", "429-daily-quota-failure.json", 429),
    ):
        for prefix_len in range(1, 32):
            resources.provider.clear()
            provider = resources.provider(name, "gemini-offline-fake")
            assert isinstance(provider, GeminiProvider), "not a Gemini provider at all"

            # Terminal classified failure, then a later successful request.
            provider._client = FakeGenaiClient([failing(kind, fixture, code, prefix_len)])
            with pytest.raises(LLMError):
                generate(provider)
            assert provider.last_failure is None, (
                f"{name!r} retained a {code} diagnostic after the failure"
            )
            provider._client = FakeGenaiClient(['{"ok": true}'])
            generate(provider)

            fragment = OPEN_FRAME + MARKER[:prefix_len]
            if provider.last_failure is not None and fragment in (
                provider.last_failure.detail or ""
            ):
                retained.append((code, prefix_len))

    assert retained == [], f"{name!r} retained diagnostics at {retained}"
    assert built_flags(offline_everywhere) == {False}, (
        f"{name!r} built a provider with retain_last_failure={built_flags(offline_everywhere)}"
    )


def built_flags(built: list[dict]) -> set:
    return {entry["retain_last_failure"] for entry in built}


def test_retention_stays_off_through_retries_on_a_factory_provider(offline_everywhere):
    """The same invariant during retries, not only after a terminal failure."""
    provider = resources.provider("Gemini", "gemini-offline-fake")
    transient = failing("synthetic", "503-unavailable.json", 503)
    provider._client = FakeGenaiClient([transient, transient, '{"ok": true}'])
    provider.max_retries = 3
    seen = []
    provider._sleep = lambda _delay: seen.append(provider.last_failure)

    response = generate(provider)

    assert provider._client.calls == 3, "the transient failures were not retried"
    assert response.text == '{"ok": true}'
    assert seen == [None, None], f"a failure was visible between retries: {seen}"
    assert provider.last_failure is None


@pytest.mark.parametrize(
    ("name", "configured"),
    [("mock", "gemini"), ("", "mock")],
    ids=["explicit-mock", "empty-resolves-to-mock"],
)
def test_the_factory_still_returns_the_mock_provider(
    offline_everywhere, monkeypatch, name, configured
):
    """The mock provider has no ``last_failure`` and is unaffected: the argument reaches
    ``get_provider``, which forwards it only when it builds a Gemini provider."""
    monkeypatch.setenv("BIOCOPILOT_LLM_PROVIDER", configured)
    resources.provider.clear()

    provider = resources.provider(name, "mock-model")

    assert isinstance(provider, MockLLMProvider), f"got a {type(provider).__name__}"
    assert provider.name == "mock"
    assert not hasattr(provider, "last_failure"), "the mock grew a retention attribute"
    assert offline_everywhere == [], "a Gemini provider was built for the mock"


def test_the_factory_still_rejects_an_unknown_provider(offline_everywhere):
    """Name validation is unchanged, and happens before anything is constructed."""
    with pytest.raises(ValueError, match="unknown LLM provider"):
        resources.provider("not-a-provider", "whatever")
    assert offline_everywhere == [], "a provider was built for an unknown name"


def test_standalone_get_provider_still_retains_by_default(monkeypatch):
    """The other side of correction 1: ``get_provider`` keeps its default for everyone
    else. The CLI is the caller this protects; its behaviour is tested through ``main()``
    further down."""
    import src.models.llm as llm

    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    captured: list[dict] = []

    class Offline(GeminiProvider):
        def __init__(self, *args, **kwargs):
            captured.append(dict(kwargs))
            kwargs.pop("client", None)
            super().__init__(*args, client=FakeGenaiClient(), **kwargs)

    monkeypatch.setattr("src.models.llm.GeminiProvider", Offline)

    default = llm.get_provider("gemini", "gemini-offline-fake")
    assert captured[-1].get("retain_last_failure", True) is True
    assert default._retain_last_failure is True, "the standalone default changed"

    default._client = FakeGenaiClient([failing("real", "400-api-key-invalid.json", 400)])
    with pytest.raises(LLMError):
        generate(default)
    assert default.last_failure is not None, "the standalone default stopped retaining"
    assert OPEN_FRAME + MARKER[:4] in (default.last_failure.detail or "")

    # And an explicit False is honoured through the same entry point.
    off = llm.get_provider("gemini", "gemini-offline-fake", retain_last_failure=False)
    assert off._retain_last_failure is False
    off._client = FakeGenaiClient([failing("real", "400-api-key-invalid.json", 400)])
    with pytest.raises(LLMError):
        generate(off)
    assert off.last_failure is None


def test_a_directly_constructed_provider_still_retains_by_default():
    """And a provider built with no factory at all is untouched."""
    provider = build([failing("real", "400-api-key-invalid.json", 400)], max_retries=0)
    with pytest.raises(LLMError):
        generate(provider)
    assert provider.last_failure is not None


# --- what still reads a classification ------------------------------------------------


@pytest.mark.parametrize(("kind", "name", "code", "failure_kind"), CLASSIFIED)
def test_the_classification_still_reaches_the_failure_recorder(kind, name, code, failure_kind):
    """The application's own path: ``FailureRecorder`` sees the full classification and
    sanitizes its own copy, with nothing left on the provider for anyone else."""
    provider = build([failing(kind, name, code)], max_retries=0, retain_last_failure=False)
    recorder = access.FailureRecorder(provider, secret=MARKER)

    with pytest.raises(LLMError) as raised:
        recorder.generate_json(
            system="system", prompt="prompt", schema={"type": "object"}, temperature=0.0
        )

    recorded = recorder.failure
    assert recorded is not None, "the recorder saw no failure"
    assert recorded.kind == failure_kind
    assert recorded.http_status == code
    assert recorded.retryable == raised.value.failure.retryable
    assert recorded.resets_at == raised.value.failure.resets_at
    if failure_kind == "daily_quota":
        assert recorded.shows_reset_time, "the quota reset information was lost"
    # Phase 7B finding 14: the shortened diagnostic is dropped from the recorder's copy.
    assert recorded.detail is None, "the recorder kept a shortened diagnostic"
    assert MARKER not in (recorded.message or "")
    assert OPEN_FRAME + MARKER[:4] not in (recorded.message or "")
    assert provider.last_failure is None, "the provider kept the original"


@pytest.fixture
def cli_environment(monkeypatch, tmp_path):
    """A local CLI run: runtime retrieval, the offline embedder, every socket refused.

    Only the SDK's client factory is replaced, so ``get_provider`` and
    :class:`~src.models.llm.GeminiProvider` are the real ones the CLI builds. The
    ``genai.Client`` it would construct becomes a :class:`FakeGenaiClient` that raises one
    classified failure carrying a synthetic marker.
    """
    netguard.install(monkeypatch)
    monkeypatch.setattr(europe_pmc, "search", lambda *a, **kw: fixture_papers())
    for name in ("BIOCOPILOT_HOSTED", "GOOGLE_API_KEY", "HF_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)  # fabricated; restored after the test
    monkeypatch.setenv("BIOCOPILOT_RETRIEVAL", "runtime")
    monkeypatch.setenv("BIOCOPILOT_EMBEDDING_MODEL", "hashing-256")
    monkeypatch.setenv("BIOCOPILOT_INDEX", str(tmp_path / "index"))
    monkeypatch.delenv("BIOCOPILOT_LLM_PROVIDER", raising=False)

    from google import genai

    failure = failing("synthetic", "429-daily-quota-failure.json", 429)
    monkeypatch.setattr(genai, "Client", lambda **_kw: FakeGenaiClient([failure]))

    # The real factory, wrapped only to keep a handle on what the CLI built.
    from scripts import research_report

    built: list = []
    real_get_provider = research_report.get_provider

    def recording_get_provider(*args, **kwargs):
        provider = real_get_provider(*args, **kwargs)
        built.append((provider, args, kwargs))
        return provider

    monkeypatch.setattr(research_report, "get_provider", recording_get_provider)
    return built


def _run_cli(tmp_path, *extra: str) -> int:
    from scripts import research_report

    return research_report.main(
        ["--provider", "gemini", "--out", str(tmp_path / "reports"), *extra]
    )


@pytest.mark.parametrize("show_detail", [False, True], ids=["without-flag", "with-flag"])
def test_the_cli_prints_the_upstream_diagnostic_only_when_asked(
    cli_environment, tmp_path, capsys, show_detail
):
    """Phase 7B.1: the behaviour the default retention exists for, through ``main()``.

    The CLI is the caller that reads ``last_failure``, so this drives the real entry point
    over an offline client rather than reading the script's text: a version of this test
    that only matched source strings passed with the diagnostic output disabled entirely.
    """
    code = _run_cli(tmp_path, *(["--show-error-detail"] if show_detail else []))

    captured = capsys.readouterr()
    fragment = OPEN_FRAME + MARKER[:4]

    # The provider the CLI built is a real Gemini provider, from the real factory, with the
    # default retention, and it is the one that took the failure.
    assert cli_environment, "the CLI never built a provider"
    provider, args, kwargs = cli_environment[0]
    assert isinstance(provider, GeminiProvider), f"the CLI built a {type(provider).__name__}"
    assert provider.name == "gemini"
    assert "retain_last_failure" not in kwargs, "the CLI no longer uses the default"
    assert provider._retain_last_failure is True, "the CLI's provider stopped retaining"
    assert provider.last_failure is not None, (
        "the provider took no failure: this test did not reach the CLI's failure path"
    )
    assert provider.last_failure.kind == "daily_quota"
    assert fragment in (provider.last_failure.detail or ""), (
        "the fixture left no marker in the diagnostic: the assertions below prove nothing"
    )

    # The CLI reached its failure-handling path and reports the generation error.
    assert code == 1, f"expected the failure exit status, got {code}"
    assert "error:" in captured.out, "the CLI printed no generation error"

    if show_detail:
        assert fragment in captured.err, "--show-error-detail printed no upstream detail"
        assert "upstream detail (local only)" in captured.err
    else:
        assert fragment not in captured.err, "the diagnostic was printed without the flag"

    # Either way it stays out of stdout and out of both written reports.
    assert fragment not in captured.out, "the diagnostic reached stdout"
    written = sorted((tmp_path / "reports").glob("report_*"))
    assert len(written) == 2, f"expected a .json and a .md, got {[p.name for p in written]}"
    for path in written:
        assert fragment not in path.read_text(encoding="utf-8"), (
            f"the diagnostic reached {path.name}"
        )


def test_the_cli_diagnostic_test_notices_when_the_output_is_removed(
    cli_environment, tmp_path, capsys, monkeypatch
):
    """The negative control for the test above.

    ``scripts/research_report.py`` is not modified. Its printing is suppressed here by
    replacing the stream it writes the diagnostic to, which is the one thing the assertion
    with the flag depends on -- so if that assertion could pass without the CLI's output,
    this test would fail.
    """
    import sys

    class _Sink:
        """Accepts stderr writes and drops them."""

        def write(self, _text: str) -> int:
            return 0

        def flush(self) -> None:
            return None

    monkeypatch.setattr(sys, "stderr", _Sink())
    code = _run_cli(tmp_path, "--show-error-detail")
    monkeypatch.undo()

    captured = capsys.readouterr()
    fragment = OPEN_FRAME + MARKER[:4]
    assert code == 1, "the run did not reach the failure path"
    assert cli_environment[0][0].last_failure is not None, "the provider took no failure"
    assert fragment not in captured.err, (
        "the diagnostic still reached stderr with the output suppressed — "
        "the test above would pass whatever the CLI does"
    )
