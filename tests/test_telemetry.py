"""Kestrel telemetry: off by default, and metadata only when it is on."""

import json

import pytest

from src import telemetry
from src.gemini_client import create_gemini_client

SECRET_PROMPT = "confidential retainer clause 7"


@pytest.fixture(autouse=True)
def _fresh_client(monkeypatch):
    monkeypatch.setattr(telemetry, "_kestrel", None)
    monkeypatch.delenv("KESTREL_API_KEY", raising=False)


def test_client_is_untouched_without_an_api_key():
    client = create_gemini_client(api_key="fake-test-key")

    assert telemetry.get_kestrel() is None
    assert "generate_content" not in vars(client.models)
    assert "embed_content" not in vars(client.models)


class _Recorder:
    """Stands in for the Kestrel server."""

    def __init__(self):
        httpx = pytest.importorskip("httpx")
        self.events = []

        def handler(request):
            self.events.append(json.loads(request.content))
            return httpx.Response(201, json={"status": "created", "id": len(self.events)})

        self.http = httpx.Client(transport=httpx.MockTransport(handler))


@pytest.fixture
def recorder(monkeypatch):
    kestrel_client = pytest.importorskip("kestrel_client")
    recorder = _Recorder()
    monkeypatch.setenv("KESTREL_API_KEY", "kst_" + "test_" + "x" * 24)
    client = kestrel_client.KestrelClient(app_name="docmind", http_client=recorder.http)
    monkeypatch.setattr(telemetry, "_kestrel", client)
    recorder.kestrel = client
    yield recorder
    client.close()


def _fake_gemini(generate, embed=None):
    class Models:
        def generate_content(self, *, model, contents, config=None):
            return generate(model, contents)

        def embed_content(self, *, model, contents, config=None):
            return embed(model, contents)

    class Client:
        models = Models()

    return Client()


def test_generation_reports_usage_and_no_prompt_text(recorder):
    response = {
        "usage_metadata": {
            "prompt_token_count": 120,
            "candidates_token_count": 30,
            "thoughts_token_count": 15,
        }
    }
    client = telemetry.instrument(_fake_gemini(lambda model, contents: response))

    assert client.models.generate_content(model="m-1", contents=SECRET_PROMPT) is response
    assert recorder.kestrel.flush()

    (event,) = recorder.events
    assert (event["provider"], event["model"], event["app_name"]) == ("gemini", "m-1", "docmind")
    assert (event["input_tokens"], event["output_tokens"]) == (120, 45)
    assert (event["status"], event["token_source"]) == ("success", "measured")
    assert SECRET_PROMPT not in json.dumps(recorder.events)


def test_api_errors_are_recorded_and_raised_unchanged(recorder):
    class QuotaError(Exception):
        pass

    error = QuotaError(f"429 while answering {SECRET_PROMPT}")

    def fail(model, contents):
        raise error

    client = telemetry.instrument(_fake_gemini(fail))

    with pytest.raises(QuotaError) as raised:
        client.models.generate_content(model="m-1", contents=SECRET_PROMPT)
    assert raised.value is error
    assert recorder.kestrel.flush()

    (event,) = recorder.events
    assert (event["status"], event["error_type"]) == ("error", "QuotaError")
    assert SECRET_PROMPT not in json.dumps(recorder.events)


def test_embeddings_are_marked_as_estimates(recorder):
    client = telemetry.instrument(_fake_gemini(None, embed=lambda model, contents: "vectors"))

    assert client.models.embed_content(model="e-1", contents=["a" * 40, "b" * 40]) == "vectors"
    assert recorder.kestrel.flush()

    (event,) = recorder.events
    assert (event["input_tokens"], event["output_tokens"]) == (20, 0)
    assert event["token_source"] == "estimated"
