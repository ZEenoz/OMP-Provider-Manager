from omp_manager.api_client import RemoteModel
from omp_manager.models import AppConfig, ModelEntry, Provider, ValidationIssue
from omp_manager.ui.app import OMPProviderManagerApp
from omp_manager.ui.preview import merge_remote_models, preview_yaml


def test_import_merge_preserves_existing_metadata():
    existing = [ModelEntry(id="same", name="Custom", context_window=1234)]
    remote = [
        RemoteModel(id="same", name="Server Name"),
        RemoteModel(id="new", name="New Model"),
    ]

    merged = merge_remote_models(existing, remote)

    assert [(item.id, item.name) for item in merged] == [
        ("same", "Custom"),
        ("new", "New Model"),
    ]
    assert merged[0].context_window == 1234


def test_preview_contains_environment_reference_not_secret():
    text = preview_yaml(AppConfig(providers=[Provider(
        id="gateway",
        base_url="https://api.example.com/v1",
        api_key_ref="GATEWAY_API_KEY",
        models=[ModelEntry(id="model")],
    )]))

    assert "GATEWAY_API_KEY" in text
    assert "apiKey:" in text
    assert "secret" not in text.lower()


def test_preview_redacts_non_environment_api_key_reference():
    text = preview_yaml(AppConfig(providers=[Provider(
        id="gateway",
        base_url="https://api.example.com/v1",
        api_key_ref="literal-secret-value",
    )]))

    assert "literal-secret-value" not in text
    assert "[redacted]" in text


def test_format_issues_formats_errors_and_warnings():
    issues = [
        ValidationIssue(path="providers[0].id", message="Must not be empty", level="error"),
        ValidationIssue(path="providers[0].base_url", message="Trailing slash omitted", level="warning"),
    ]
    formatted = OMPProviderManagerApp._format_issues(issues)
    assert "ERROR: providers[0].id: Must not be empty" in formatted
    assert "WARNING: providers[0].base_url: Trailing slash omitted" in formatted


def test_config_snapshot_keeps_preview_working_with_stale_provider_index():
    class Editor:
        def get_provider(self):
            return Provider(
                id="GMI Cloud",
                base_url="https://api.gmi-serving.com/v1",
                api_key_ref="gmicloud",
            )

    app = object.__new__(OMPProviderManagerApp)
    app.config = AppConfig()
    app.editor = Editor()
    app._editing_index = 0
    app._has_draft = True
    app._working_models = []

    snapshot = app._config_snapshot()

    assert [provider.id for provider in snapshot.providers] == ["GMI Cloud"]


def test_config_snapshot_ignores_stale_saved_provider_index_without_draft():
    class Editor:
        def get_provider(self):
            return Provider(id="new-provider")

    app = object.__new__(OMPProviderManagerApp)
    app.config = AppConfig()
    app.editor = Editor()
    app._editing_index = 0
    app._has_draft = False
    app._working_models = []

    snapshot = app._config_snapshot()

    assert snapshot.providers == []


def test_first_edit_in_blank_provider_form_marks_a_draft():
    app = object.__new__(OMPProviderManagerApp)
    app._editing_index = None
    app._has_draft = False
    app._dirty = False
    app._update_preview = lambda: None
    app._update_dirty_indicator = lambda: None

    app._mark_dirty()

    assert app._has_draft is True
    assert app._dirty is True


def test_auth_changed_restores_auth_header_when_switching_to_api_key():
    from omp_manager.ui.provider_editor import ProviderEditor

    class DummyVar:
        def __init__(self, val):
            self.val = val
        def get(self):
            return self.val
        def set(self, val):
            self.val = val

    editor = object.__new__(ProviderEditor)
    editor.auth_var = DummyVar("apiKey")
    editor.auth_header_var = DummyVar(False)
    editor._toggle_auth_fields = lambda: None
    editor._changed = lambda: None

    editor._auth_changed()

    assert editor.auth_header_var.get() is True


def test_preview_yaml_with_empty_provider_id_uses_fallback():
    config = AppConfig(providers=[
        Provider(id="", base_url="https://api.openai.com/v1", api="openai-completions", auth="none"),
    ])
    text = preview_yaml(config)
    assert "draft-provider:" in text
    assert "https://api.openai.com/v1" in text


def test_preview_yaml_shows_saved_and_draft_providers():
    config = AppConfig(providers=[
        Provider(id="saved-provider", base_url="https://saved.api.com/v1", api="openai-completions", auth="apiKey", api_key_ref="SAVED_KEY"),
        Provider(id="gateway-merge", base_url="https://merge.api.com/v1", api="openai-completions", auth="apiKey", api_key_ref="MERGE_KEY"),
    ])
    text = preview_yaml(config)
    assert "saved-provider:" in text
    assert "gateway-merge:" in text
    assert "SAVED_KEY" in text
    assert "MERGE_KEY" in text


def test_stop_pulse_is_safe_without_active_timer():
    app = object.__new__(OMPProviderManagerApp)
    app._pulse_timer_id = None
    app._pulse_button = None
    app._stop_pulse()
    assert app._pulse_timer_id is None
    assert app._pulse_button is None


def test_config_snapshot_preserves_all_saved_providers_with_draft():
    class Editor:
        def get_provider(self):
            return Provider(id="gateway-merge", base_url="https://merge.example.com/v1", auth="none")

    app = object.__new__(OMPProviderManagerApp)
    app.config = AppConfig(providers=[
        Provider(id="gmicloud", base_url="https://api.gmicloud.com/v1", auth="none"),
        Provider(id="orcarouter", base_url="https://api.orcarouter.ai/v1", auth="none"),
    ])
    app.editor = Editor()
    app._editing_index = None
    app._has_draft = True
    app._cached_draft = None
    app._working_models = []

    snapshot = app._config_snapshot()
    ids = [p.id for p in snapshot.providers]
    assert ids == ["gmicloud", "orcarouter", "gateway-merge"]


def test_draft_caching_and_switching_preserves_draft_data():
    class Editor:
        def __init__(self):
            self.loaded = None
        def load_provider(self, provider):
            self.loaded = provider
        def get_provider(self):
            return Provider(id="my-draft", base_url="https://draft.example.com/v1", auth="none")
        def get_secret(self):
            return "secret-token"
        def set_title(self, title):
            pass

    editor = Editor()
    app = object.__new__(OMPProviderManagerApp)
    app.config = AppConfig(providers=[
        Provider(id="saved-1", base_url="https://saved1.example.com/v1", auth="none"),
    ])
    app.editor = editor
    app._editing_index = None
    app._has_draft = True
    app._cached_draft = None
    app._cached_draft_models = []
    app._cached_draft_secret = ""
    app._working_models = [ModelEntry(id="draft-model-1")]
    app._stop_pulse = lambda: None
    app._render_models = lambda: None
    app._update_dirty_indicator = lambda: None
    app._select_provider_item = lambda idx: None
    app._update_preview = lambda: None

    # Switch to saved-1
    app._on_provider_clicked(0)
    assert app._cached_draft is not None
    assert app._cached_draft.id == "my-draft"
    assert app._cached_draft_secret == "secret-token"
    assert len(app._cached_draft_models) == 1
    assert app._has_draft is True
    assert app._editing_index == 0

    # Resume draft
    app._refresh_provider_list = lambda idx: None
    app._set_status = lambda msg, col=None: None
    app._resume_draft()
    assert app._editing_index is None
    assert app.editor.loaded.id == "my-draft"
    assert len(app._working_models) == 1


