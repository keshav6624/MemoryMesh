"""Offline transport doubles for hybrid provider routing."""

import asyncio
import json
from time import monotonic
from types import SimpleNamespace

import httpx
import pytest
from groq import NotFoundError, RateLimitError

from app.core.config import Settings
from app.core.errors import ApiError
from app.intelligence import provider as module
from app.intelligence.provider import Provider
from app.intelligence.tasks import Proposals

pytestmark = pytest.mark.anyio
OWNER = dict(owner="workspace-1", ip="127.0.0.1")
PAYLOAD = json.dumps({"claims": [], "warnings": []})
GROQ = "openai/gpt-oss-20b"
LOCAL = "llama3.2:3b"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def transport(monkeypatch):
    calls = []
    state = dict(groq=PAYLOAD, ollama=PAYLOAD)

    class GroqDouble:
        def __init__(self, **options):
            assert options["api_key"] == "fixture-key"
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def create(self, **payload):
            calls.append(("groq", payload))
            value = state["groq"]
            if isinstance(value, Exception):
                raise value
            if callable(value):
                await value()
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=value))],
                usage=SimpleNamespace(
                    model_dump=lambda: {"prompt_tokens": 13, "completion_tokens": 4}
                ),
            )

    async def post(self, url, json):
        calls.append(("ollama", json))
        assert url == "http://127.0.0.1:11434/api/chat"
        value = state["ollama"]
        if isinstance(value, Exception):
            raise value
        return httpx.Response(
            200,
            json={"message": {"content": value}, "prompt_eval_count": 24, "eval_count": 8},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(module, "AsyncGroq", GroqDouble)
    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    return state, calls


def hybrid(*, key="fixture-key", fallback=True):
    return Provider(
        Settings(
            _env_file=None, llm_provider="groq", groq_api_key=key, llm_fallback_enabled=fallback
        )
    )


async def run(provider, consent=True, **options):
    return await provider.structured(
        "Test", {"text": "Synthetic"}, Proposals, consent=consent, **OWNER, **options
    )


async def test_failed_cloud_evidence_repair_uses_local_with_shared_quota(transport):
    from app.intelligence.tasks import extract

    state, calls = transport
    text = "Provider routing uses Python."
    claim = dict(
        entity="Provider routing",
        predicate="uses_runtime",
        value="Python",
        context={"environment": "global"},
        valid_from=None,
        valid_to=None,
        intent="ASSERT",
        evidence_quote=text,
    )
    state["groq"] = json.dumps({"claims": [{**claim, "value": "Ruby"}], "warnings": []})
    state["ollama"] = json.dumps({"claims": [claim], "warnings": []})
    provider = hybrid()
    result = await extract(provider, text, dict(consent=True, **OWNER), "2026-12-02T00:00:00Z")
    assert [kind for kind, _ in calls] == ["groq", "groq", "ollama"]
    assert len(provider.requests) == 3
    assert result["claims"][0]["value"] == "Python"
    assert result["provider"] == "ollama"
    assert result["fallback_reason"] == "INVALID_PROPOSAL"
    assert len(result["provider_attempts"]) == 3


async def test_groq_primary_only_and_schema_mode(transport):
    _, calls = transport
    provider = hybrid()
    assert provider.last_successful_provider is None
    parsed, meta = await run(provider)
    assert parsed.claims == []
    assert len(calls) == 1 and calls[0][0] == "groq"
    sent = calls[0][1]
    assert sent["model"] == GROQ
    assert sent["response_format"]["type"] == "json_schema"
    assert sent["response_format"]["json_schema"]["strict"] is False
    assert (meta["provider"], meta["model"], meta["fallback_reason"]) == ("groq", GROQ, None)
    assert provider.last_successful_provider == "groq"
    assert [route["status"] for route in provider.details()] == ["ready", "not_initialized"]


@pytest.mark.parametrize(
    "failure,reason",
    [
        (httpx.ReadTimeout("test"), "PROVIDER_TIMEOUT"),
        (
            RateLimitError(
                "test",
                response=httpx.Response(429, request=httpx.Request("POST", "https://example.test")),
                body=None,
            ),
            "PROVIDER_RATE_LIMIT",
        ),
        ('{"claims": "invalid"}', "INVALID_PROVIDER_OUTPUT"),
    ],
)
async def test_groq_errors_fall_back_and_record_each_model(transport, failure, reason):
    state, calls = transport
    state["groq"] = failure
    provider = hybrid()
    records = []
    parsed, meta = await run(provider, record_route=lambda *row: records.append(row))
    assert parsed.claims == []
    assert [(provider, call["model"]) for provider, call in calls] == [
        ("groq", GROQ),
        ("ollama", LOCAL),
    ]
    assert meta["provider"] == "ollama" and meta["fallback_reason"] == reason
    assert meta["usage"] == {"prompt_eval_count": 24, "eval_count": 8}
    assert meta["duration_ms"] >= 0 and len(meta["provider_attempts"]) == 2
    assert [(row[1], row[5], row[6]) for row in records] == [
        (GROQ, "groq", None),
        (LOCAL, "ollama", reason),
    ]
    assert records[-1][2] == meta["usage"]
    assert [route["status"] for route in provider.details()] == ["unavailable", "ready"]


@pytest.mark.parametrize(
    "key,consent,reason",
    [("fixture-key", False, "CLOUD_CONSENT_REQUIRED"), ("", True, "GROQ_UNCONFIGURED")],
)
async def test_no_cloud_request_when_consent_or_credentials_missing(
    transport, key, consent, reason
):
    _, calls = transport
    provider = hybrid(key=key)
    _, meta = await run(provider, consent=consent)
    assert [kind for kind, _ in calls] == ["ollama"]
    assert meta["fallback_reason"] == reason
    assert len(provider.requests) == 1
    assert provider.details()[0]["status"] == ("not_initialized" if key else "unconfigured")


async def test_both_providers_unavailable(transport):
    state, calls = transport
    state.update(groq=httpx.ReadTimeout("test"), ollama=httpx.ConnectError("test"))
    provider = hybrid()
    with pytest.raises(ApiError, match="Local fallback unavailable") as err:
        await run(provider)
    assert err.value.status == 503 and err.value.code == "PROVIDERS_UNAVAILABLE"
    assert len(calls) == 2 and provider.health() == "unavailable"


async def test_groq_only_failure_and_missing_configuration(transport):
    state, calls = transport
    with pytest.raises(ApiError) as err:
        await run(hybrid(key="", fallback=False))
    assert err.value.code == "GROQ_UNCONFIGURED" and not calls
    state["groq"] = httpx.ReadTimeout("test")
    with pytest.raises(ApiError) as err:
        await run(hybrid(fallback=False))
    assert err.value.code == "PROVIDER_TIMEOUT"
    assert [kind for kind, _ in calls] == ["groq"]


async def test_groq_model_unavailable_is_reported_and_routes_locally(transport):
    state, calls = transport
    state["groq"] = NotFoundError(
        "model unavailable",
        response=httpx.Response(404, request=httpx.Request("POST", "https://example.test")),
        body=None,
    )
    _, meta = await run(hybrid())
    assert meta["fallback_reason"] == "MODEL_UNAVAILABLE"
    assert [kind for kind, _ in calls] == ["groq", "ollama"]


async def test_fallback_uses_same_workspace_and_ip_quota(transport):
    state, calls = transport
    state["groq"] = httpx.ReadTimeout("test")
    provider = hybrid()
    # Alternating matches on owner or IP share one quota without double counting.
    provider.requests.extend(
        (monotonic(), OWNER["owner"] if i % 2 else "other", OWNER["ip"] if not i % 2 else "other")
        for i in range(9)
    )
    with pytest.raises(ApiError) as err:
        await run(provider)
    assert err.value.status == 429 and err.value.code == "INFERENCE_LIMIT"
    assert [kind for kind, _ in calls] == ["groq"] and len(provider.requests) == 10
    with pytest.raises(ApiError) as err:
        await run(provider, consent=False)
    assert err.value.code == "INFERENCE_LIMIT" and len(calls) == 1


async def test_shared_time_budget_leaves_no_fallback_after_primary_expires(transport):
    state, calls = transport

    async def slow():
        await asyncio.sleep(10)

    state["groq"] = slow
    provider = hybrid()
    provider.timeout = 0.01
    with pytest.raises(ApiError) as err:
        await run(provider)
    assert err.value.code == "INFERENCE_TIMEOUT"
    assert [kind for kind, _ in calls] == ["groq"] and provider.details()[0][
        "status"
    ] == "unavailable"


@pytest.mark.parametrize("mode", ["ollama", "disabled"])
async def test_local_and_disabled_modes_ignore_hybrid_toggle(transport, mode):
    _, calls = transport
    provider = Provider(Settings(_env_file=None, llm_provider=mode, llm_fallback_enabled=True))
    if mode == "ollama":
        _, meta = await run(provider, consent=False)
        assert meta["model"] == LOCAL and [kind for kind, _ in calls] == ["ollama"]
    else:
        with pytest.raises(ApiError) as err:
            await run(provider, consent=False)
        assert err.value.code == "PROVIDER_UNAVAILABLE"
        assert not calls and provider.health() == "disabled"
