from omp_manager.models import ModelEntry
from omp_manager.ui.model_dialog import ModelDialog


def test_parse_positive_validates_integers():
    dialog = object.__new__(ModelDialog)
    assert dialog._parse_positive("4096", "Context window") == 4096
    assert dialog._parse_positive("", "Context window") is None
    assert dialog._parse_positive("   ", "Context window") is None
    assert dialog._parse_positive("abc", "Context window") is False
    assert dialog._parse_positive("-10", "Context window") is False
    assert dialog._parse_positive("0", "Context window") is False


def test_dialog_accept_validation_logic():
    dialog = object.__new__(ModelDialog)
    dialog._existing_ids = {"existing-id"}
    dialog._error_msg = ""

    def mock_show_error(msg):
        dialog._error_msg = msg

    dialog._show_error = mock_show_error

    # Empty ID fails
    dialog.id_var = type("Var", (), {"get": lambda self: "  "})()
    dialog._accept()
    assert "Model ID is required" in dialog._error_msg

    # Duplicate ID fails
    dialog.id_var = type("Var", (), {"get": lambda self: "existing-id"})()
    dialog._accept()
    assert "already used" in dialog._error_msg


def test_model_dialog_saves_reasoning_and_image_checkboxes():
    dialog = object.__new__(ModelDialog)
    dialog._existing_ids = set()
    dialog.id_var = type("Var", (), {"get": lambda self: "my-reasoning-model"})()
    dialog.name_var = type("Var", (), {"get": lambda self: "My Reasoning Model"})()
    dialog.context_var = type("Var", (), {"get": lambda self: "128000"})()
    dialog.max_tokens_var = type("Var", (), {"get": lambda self: "8192"})()
    dialog.reasoning_var = type("Var", (), {"get": lambda self: True})()
    dialog.images_var = type("Var", (), {"get": lambda self: True})()
    dialog._extra = {}
    dialog.destroy = lambda: None

    dialog._accept()
    assert dialog.result is not None
    assert dialog.result.id == "my-reasoning-model"
    assert dialog.result.supports_reasoning is True
    assert dialog.result.supports_images is True

