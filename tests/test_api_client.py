import pytest

from omp_manager.api_client import ApiClient, ApiClientError, build_models_url
from omp_manager.models import Provider


class FakeResponse:
    def __init__(self, status, body):
        self.status = status
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class FakeTransport:
    def __init__(self, response):
        self.response = response
        self.request = None

    def open(self, request, timeout):
        self.request = request
        return self.response


def test_models_url_preserves_v1_path():
    assert build_models_url("https://api.example.com/v1/") == "https://api.example.com/v1/models"


def test_fetch_models_parses_openai_data_and_bearer_header():
    transport = FakeTransport(FakeResponse(
        200,
        b'{"data":[{"id":"model-a","name":"Model A","contextWindow":8192}]}',
    ))
    client = ApiClient(transport=transport)
    provider = Provider(
        id="gateway",
        base_url="https://api.example.com/v1",
        api_key_ref="GATEWAY_API_KEY",
        auth_header=True,
    )

    models = client.fetch_models(provider, "secret-value")

    assert models[0].id == "model-a"
    assert models[0].name == "Model A"
    assert models[0].context_window == 8192
    assert transport.request.full_url == "https://api.example.com/v1/models"
    assert transport.request.headers["Authorization"] == "Bearer secret-value"


def test_fetch_models_supports_a_bare_list():
    transport = FakeTransport(FakeResponse(200, b'[{"id":"model-a"}]'))

    models = ApiClient(transport=transport).fetch_models(
        Provider(id="local", base_url="http://localhost:1234/v1", auth="none"),
        None,
    )

    assert [(model.id, model.name) for model in models] == [("model-a", "model-a")]


def test_fetch_models_supports_models_key_payload():
    transport = FakeTransport(FakeResponse(200, b'{"models":[{"id":"model-b","name":"Model B"}]}'))

    models = ApiClient(transport=transport).fetch_models(
        Provider(id="local", base_url="http://localhost:1234/v1", auth="none"),
        None,
    )

    assert [(model.id, model.name) for model in models] == [("model-b", "Model B")]



def test_connection_reports_model_count():
    transport = FakeTransport(FakeResponse(200, b'{"data":[{"id":"a"},{"id":"b"}]}'))

    result = ApiClient(transport=transport).test_connection(
        Provider(id="local", base_url="http://localhost:1234/v1", auth="none"),
        None,
    )

    assert result.ok is True
    assert result.status_code == 200
    assert result.model_count == 2
    assert result.elapsed_ms >= 0


def test_http_failure_does_not_include_the_api_key():
    transport = FakeTransport(FakeResponse(401, b"secret-value should not be echoed"))
    provider = Provider(id="gateway", base_url="https://api.example.com/v1", api_key_ref="KEY")

    with pytest.raises(ApiClientError) as error:
        ApiClient(transport=transport).fetch_models(provider, "secret-value")

    assert "secret-value" not in str(error.value)
    assert error.value.status_code == 401


def test_fetch_models_supports_flexible_schemas():
    # String array
    transport1 = FakeTransport(FakeResponse(200, b'["openai/gpt-4o", "anthropic/claude-3-5-sonnet"]'))
    models1 = ApiClient(transport=transport1).fetch_models(
        Provider(id="local", base_url="http://localhost:1234/v1", auth="none"),
        None,
    )
    assert [m.id for m in models1] == ["openai/gpt-4o", "anthropic/claude-3-5-sonnet"]

    # Dict array with name/model instead of id
    transport2 = FakeTransport(FakeResponse(200, b'{"result":[{"model":"gpt-4o","display_name":"GPT-4o"}]}'))
    models2 = ApiClient(transport=transport2).fetch_models(
        Provider(id="local", base_url="http://localhost:1234/v1", auth="none"),
        None,
    )
    assert models2[0].id == "gpt-4o"
    assert models2[0].name == "GPT-4o"
