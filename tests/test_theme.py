from omp_manager.ui import theme


def test_theme_tokens_are_defined_with_expected_hex_values():
    assert theme.APP_BG == "#16161E"
    assert theme.SURFACE == "#1F2335"
    assert theme.SURFACE_RAISED == "#24283B"
    assert theme.SURFACE_ACTIVE == "#2A2F45"
    assert theme.BORDER == "#414868"
    assert theme.TEXT == "#C0CAF5"
    assert theme.TEXT_MUTED == "#A9B1D6"
    assert theme.TEXT_DIM == "#565F89"
    assert theme.ACCENT == "#7AA2F7"
    assert theme.ACCENT_STRONG == "#BB9AF7"
    assert theme.SUCCESS == "#9ECE6A"
    assert theme.WARNING == "#E0AF68"
    assert theme.ERROR == "#F7768E"
    assert theme.INFO == "#2AC3DE"


def test_apply_theme_configures_dark_mode():
    theme.apply_theme()
    import customtkinter
    assert customtkinter.get_appearance_mode() == "Dark"
