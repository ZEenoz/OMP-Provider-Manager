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
