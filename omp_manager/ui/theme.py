"""Semantic dark theme palette and widget style tokens for OMP Provider Manager."""

from __future__ import annotations

import customtkinter as ctk

# Surface and background tokens
APP_BG = "#16161E"
SURFACE = "#1F2335"
SURFACE_RAISED = "#24283B"
SURFACE_ACTIVE = "#2A2F45"
BORDER = "#414868"

# Typography colors
TEXT = "#C0CAF5"
TEXT_MUTED = "#A9B1D6"
TEXT_DIM = "#565F89"

# Interactive and semantic tokens
ACCENT = "#7AA2F7"
ACCENT_STRONG = "#BB9AF7"
SUCCESS = "#9ECE6A"
WARNING = "#E0AF68"
ERROR = "#F7768E"
INFO = "#2AC3DE"

# Draft and editing pulse tokens
PULSE_PURPLE_A = "#BB9AF7"
PULSE_PURPLE_B = "#9D7CD8"
PULSE_PURPLE_BG_A = "#2D1E4E"
PULSE_PURPLE_BG_B = "#1F2335"

# Fonts
FONT_FAMILY = "Segoe UI"
FONT_MONO_FAMILY = "Consolas"


def font_title() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold")


def font_heading() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold")


def font_body() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=12)


def font_bold() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold")


def font_small() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=11)


def font_mono() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_MONO_FAMILY, size=11)


def apply_theme() -> None:
    """Set global CustomTkinter appearance mode to dark."""
    ctk.set_appearance_mode("Dark")
