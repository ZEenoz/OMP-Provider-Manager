from omp_manager.models import Provider
from omp_manager.ui.provider_editor import ProviderEditor


def test_provider_editor_load_and_get_provider():
    # Test logic without showing full window
    editor = object.__new__(ProviderEditor)
    editor._extra = {"extra_key": "val"}
    
    class DummyVar:
        def __init__(self, val=""):
            self.val = val
        def get(self):
            return self.val
        def set(self, val):
            self.val = val

    editor.id_var = DummyVar("test-provider")
    editor.base_url_var = DummyVar("https://api.test.com/v1")
    editor.api_var = DummyVar("openai-completions")
    editor.auth_var = DummyVar("apiKey")
    editor.api_key_ref_var = DummyVar("TEST_API_KEY")
    editor.secret_var = DummyVar("secret123")
    editor.auth_header_var = DummyVar(True)

    provider = editor.get_provider()
    assert provider.id == "test-provider"
    assert provider.base_url == "https://api.test.com/v1"
    assert provider.api_key_ref == "TEST_API_KEY"
    assert provider.auth_header is True
    assert provider.extra == {"extra_key": "val"}

    assert editor.get_secret() == "secret123"
    editor.clear_secret()
    assert editor.get_secret() == ""
