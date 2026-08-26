from omp_manager.environment_store import EnvironmentStore, is_valid_env_name


class MemoryBackend:
    def __init__(self):
        self.values = {}

    def get(self, name):
        return self.values.get(name)

    def set_user(self, name, value):
        self.values[name] = value


def test_environment_store_delegates_without_exposing_values():
    backend = MemoryBackend()
    store = EnvironmentStore(backend)

    store.set_user("GATEWAY_API_KEY", "secret-value")

    assert store.get("GATEWAY_API_KEY") == "secret-value"
    assert backend.values == {"GATEWAY_API_KEY": "secret-value"}


def test_environment_name_validation_accepts_conventional_names_only():
    assert is_valid_env_name("GATEWAY_API_KEY") is True
    assert is_valid_env_name("_PRIVATE") is True
    assert is_valid_env_name("bad-name") is False
    assert is_valid_env_name("123_KEY") is False
