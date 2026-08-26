def test_core_modules_are_importable():
    from omp_manager import api_client, cli_validator, config_store, environment_store
    from omp_manager import models, validation, yaml_codec

    assert all(module is not None for module in (
        api_client,
        cli_validator,
        config_store,
        environment_store,
        models,
        validation,
        yaml_codec,
    ))


def test_ui_modules_are_importable():
    from omp_manager.ui import app, fetch_dialog, model_dialog, preview, provider_editor, theme

    assert all(module is not None for module in (
        app,
        fetch_dialog,
        model_dialog,
        preview,
        provider_editor,
        theme,
    ))

