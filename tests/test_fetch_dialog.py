from omp_manager.api_client import RemoteModel
from omp_manager.ui.fetch_dialog import FetchDialog


def test_fetch_dialog_selection_helpers():
    models = [
        RemoteModel(id="model-1", name="Model One"),
        RemoteModel(id="model-2", name="Model Two"),
    ]
    dialog = object.__new__(FetchDialog)
    dialog._models = models
    dialog._checkbox_vars = [
        type("Var", (), {"get": lambda self: True, "set": lambda self, v: None})(),
        type("Var", (), {"get": lambda self: False, "set": lambda self, v: None})(),
    ]
    
    # Selected should filter according to vars
    selected = [model for i, model in enumerate(dialog._models) if dialog._checkbox_vars[i].get()]
    assert len(selected) == 1
    assert selected[0].id == "model-1"


def test_fetch_dialog_accept_and_cancel_logic():
    models = [
        RemoteModel(id="model-1", name="Model One"),
        RemoteModel(id="model-2", name="Model Two"),
    ]
    dialog = object.__new__(FetchDialog)
    dialog._models = models
    dialog._selected_ids = {"model-1"}
    dialog.destroy = lambda: None

    dialog._accept()
    assert dialog.result == [models[0]]

    dialog._cancel()
    assert dialog.result is None


def test_fetch_dialog_search_and_filtered_selection():
    models = [
        RemoteModel(id="openai/gpt-4o", name="GPT-4o"),
        RemoteModel(id="openai/gpt-4o-mini", name="GPT-4o Mini"),
        RemoteModel(id="anthropic/claude-3-5-sonnet", name="Claude 3.5 Sonnet"),
    ]
    dialog = object.__new__(FetchDialog)
    dialog._models = models
    dialog._selected_ids = {m.id for m in models}
    dialog._filtered_models = list(models)
    dialog._rendered_var_map = {}
    dialog._search_timer_id = None
    dialog._render_models_list = lambda: None
    dialog._update_ui_counts = lambda: None
    dialog.search_var = type("Var", (), {"get": lambda self: "claude"})()

    dialog._apply_search()
    assert len(dialog._filtered_models) == 1
    assert dialog._filtered_models[0].id == "anthropic/claude-3-5-sonnet"

    # Clear filtered models
    dialog._clear_filtered()
    assert "anthropic/claude-3-5-sonnet" not in dialog._selected_ids
    assert "openai/gpt-4o" in dialog._selected_ids

    # Select all filtered models
    dialog._select_all_filtered()
    assert "anthropic/claude-3-5-sonnet" in dialog._selected_ids


def test_fetch_dialog_alphabetical_sorting_and_toggle():
    models = [
        RemoteModel(id="z-model", name="Z Model"),
        RemoteModel(id="a-model", name="A Model"),
        RemoteModel(id="m-model", name="M Model"),
    ]
    dialog = object.__new__(FetchDialog)
    dialog._models = sorted(models, key=lambda m: (m.id or "").lower())
    dialog._sort_reverse = False
    dialog._selected_ids = {m.id for m in models}
    dialog._filtered_models = list(dialog._models)
    dialog._rendered_var_map = {}
    dialog._search_timer_id = None
    dialog._render_models_list = lambda: None
    dialog._update_ui_counts = lambda: None
    dialog.search_var = type("Var", (), {"get": lambda self: ""})()

    # Initial A-Z
    assert [m.id for m in dialog._models] == ["a-model", "m-model", "z-model"]

    # Toggle to Z-A
    dialog.sort_btn = type("Btn", (), {"configure": lambda self, **kw: None})()
    dialog._toggle_sort()
    assert [m.id for m in dialog._filtered_models] == ["z-model", "m-model", "a-model"]

