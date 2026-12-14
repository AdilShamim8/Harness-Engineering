"""Tests for the hosted provider's request. No network is used: the opener
that sends a request is replaced by a recorder."""

import io
import json
import urllib.request

import pytest

from harness.providers import HostedProvider


class Recorder:
    """Stands in for urllib.request.urlopen and keeps what it was asked to send."""

    def __init__(self) -> None:
        self.requests = []
        self.timeouts = []
        self.error = None

    def __call__(self, request, timeout=None):
        self.requests.append(request)
        self.timeouts.append(timeout)
        if self.error is not None:
            raise self.error
        body = {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 3, "completion_tokens": 1}}
        return io.BytesIO(json.dumps(body).encode("utf-8"))


@pytest.fixture()
def network(monkeypatch):
    monkeypatch.setenv("HARNESS_ALLOW_NETWORK", "1")
    monkeypatch.delenv("HARNESS_API_KEY", raising=False)
    recorder = Recorder()
    monkeypatch.setattr(urllib.request, "urlopen", recorder)
    return recorder


def provider(**options):
    return HostedProvider(base_url="https://example.invalid/v1", model_name="m", **options)


def test_the_api_key_from_the_environment_is_sent_as_a_bearer_token(network, monkeypatch):
    monkeypatch.setenv("HARNESS_API_KEY", "example-key-value")
    response = provider().complete([{"role": "user", "content": "hi"}])
    request = network.requests[0]
    assert request.get_header("Authorization") == "Bearer example-key-value"
    assert request.full_url == "https://example.invalid/v1/chat/completions"
    assert response.text == "ok" and response.usage.total == 4


def test_without_an_api_key_no_authorization_header_is_sent(network):
    provider().complete([])
    assert network.requests[0].get_header("Authorization") is None


def test_the_key_is_never_kept_on_the_provider_object(network, monkeypatch):
    monkeypatch.setenv("HARNESS_API_KEY", "example-key-value")
    hosted = provider()
    hosted.complete([])
    assert "example-key-value" not in repr(hosted)
    assert not any("example-key-value" in str(value) for value in vars(hosted).values())


def test_the_network_timeout_is_configurable_and_bounds_only_the_wait(network):
    assert provider().timeout == 60.0
    network.error = TimeoutError("timed out")  # the server may still finish the request
    with pytest.raises(TimeoutError, match="timed out"):
        provider(timeout=2.5).complete([])
    assert network.timeouts == [2.5]
