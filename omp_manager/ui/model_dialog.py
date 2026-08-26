"""Modal dialog for manual model metadata editing using CustomTkinter."""

from __future__ import annotations

import customtkinter as ctk

from ..models import ModelEntry
from . import theme


class ModelDialog(ctk.CTkToplevel):
    """Create or edit one explicit OMP model entry."""

    def __init__(
        self,
        master: ctk.CTk | ctk.CTkToplevel | None,
        model: ModelEntry | None = None,
        existing_ids: set[str] | None = None,
    ) -> None:
        super().__init__(master)
        self.title("Edit Model" if model and model.id else "Add Model")
        self.geometry("500x440")
        self.resizable(False, False)
        self.configure(fg_color=theme.APP_BG)
        
        if master is not None:
            self.transient(master)
        self.grab_set()

        self.result: ModelEntry | None = None
        self._existing_ids = existing_ids or set()
        model = model or ModelEntry(id="")

        self.id_var = ctk.StringVar(value=model.id)
        self.name_var = ctk.StringVar(value=model.name)
        self.context_var = ctk.StringVar(
            value="" if model.context_window is None else str(model.context_window)
        )
        self.max_tokens_var = ctk.StringVar(
            value="" if model.max_tokens is None else str(model.max_tokens)
        )
        self.reasoning_var = ctk.BooleanVar(value=bool(getattr(model, "supports_reasoning", False)))
        self.images_var = ctk.BooleanVar(value=bool(getattr(model, "supports_images", False)))
        self._extra = dict(model.extra)

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._cancel)

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        card = ctk.CTkFrame(
            self,
            fg_color=theme.SURFACE,
            corner_radius=8,
            border_width=1,
            border_color=theme.BORDER,
        )
        card.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        card.columnconfigure(1, weight=1)

        fields = (
            ("Model ID *", self.id_var, "e.g. gpt-4o"),
            ("Name", self.name_var, "Display name"),
            ("Context window", self.context_var, "e.g. 128000"),
            ("Max tokens", self.max_tokens_var, "e.g. 4096"),
        )

        for row, (label, variable, placeholder) in enumerate(fields):
            ctk.CTkLabel(
                card,
                text=label,
                font=theme.font_body(),
                text_color=theme.TEXT,
                anchor="w",
            ).grid(row=row, column=0, sticky="w", padx=14, pady=8)

            ctk.CTkEntry(
                card,
                textvariable=variable,
                placeholder_text=placeholder,
                font=theme.font_body(),
                fg_color=theme.SURFACE_RAISED,
                border_color=theme.BORDER,
                text_color=theme.TEXT,
                placeholder_text_color=theme.TEXT_DIM,
            ).grid(row=row, column=1, sticky="ew", padx=14, pady=8)

        cap_frame = ctk.CTkFrame(card, fg_color="transparent")
        cap_frame.grid(row=len(fields), column=0, columnspan=2, sticky="ew", padx=14, pady=(4, 6))

        ctk.CTkLabel(
            cap_frame,
            text="Capabilities",
            font=theme.font_small(),
            text_color=theme.TEXT_DIM,
            anchor="w",
        ).pack(anchor="w", pady=(0, 2))

        ctk.CTkCheckBox(
            cap_frame,
            text="🧠 Reasoning / Thinking (supportsReasoning)",
            variable=self.reasoning_var,
            font=theme.font_body(),
            text_color=theme.TEXT,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_STRONG,
            border_color=theme.BORDER,
        ).pack(anchor="w", pady=2)

        ctk.CTkCheckBox(
            cap_frame,
            text="🖼️ Image / Vision (supportsImages)",
            variable=self.images_var,
            font=theme.font_body(),
            text_color=theme.TEXT,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_STRONG,
            border_color=theme.BORDER,
        ).pack(anchor="w", pady=2)

        self.error_label = ctk.CTkLabel(
            card,
            text="",
            font=theme.font_small(),
            text_color=theme.ERROR,
            anchor="w",
        )
        self.error_label.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="ew", padx=14, pady=(2, 0))

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.grid(row=len(fields) + 2, column=0, columnspan=2, sticky="e", padx=14, pady=12)

        ctk.CTkButton(
            buttons,
            text="Cancel",
            font=theme.font_body(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            border_width=1,
            border_color=theme.BORDER,
            text_color=theme.TEXT_MUTED,
            width=90,
            command=self._cancel,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            buttons,
            text="Save Model",
            font=theme.font_bold(),
            fg_color=theme.ACCENT_STRONG,
            hover_color=theme.ACCENT,
            text_color="#FFFFFF",
            width=100,
            command=self._accept,
        ).pack(side="right")

    def _show_error(self, message: str) -> None:
        if hasattr(self, "error_label"):
            self.error_label.configure(text=message)

    def _accept(self) -> None:
        model_id = self.id_var.get().strip()
        if not model_id:
            self._show_error("Model ID is required")
            return
        if model_id in self._existing_ids:
            self._show_error(f"Model ID '{model_id}' is already used")
            return
        context_window = self._parse_positive(self.context_var.get(), "Context window")
        if context_window is False:
            return
        max_tokens = self._parse_positive(self.max_tokens_var.get(), "Max tokens")
        if max_tokens is False:
            return

        self.result = ModelEntry(
            id=model_id,
            name=self.name_var.get().strip() or model_id,
            context_window=context_window,
            max_tokens=max_tokens,
            supports_reasoning=self.reasoning_var.get(),
            supports_images=self.images_var.get(),
            extra=self._extra,
        )
        self.destroy()

    def _parse_positive(self, raw: str, label: str) -> int | None | bool:
        clean = raw.strip()
        if not clean:
            return None
        try:
            value = int(clean)
        except ValueError:
            self._show_error(f"{label} must be a positive integer")
            return False
        if value <= 0:
            self._show_error(f"{label} must be a positive integer")
            return False
        return value

    def _cancel(self) -> None:
        self.result = None
        self.destroy()

    @classmethod
    def show(
        cls,
        master: ctk.CTk | ctk.CTkToplevel | None,
        model: ModelEntry | None = None,
        existing_ids: set[str] | None = None,
    ) -> ModelEntry | None:
        dialog = cls(master, model=model, existing_ids=existing_ids)
        if master is not None:
            master.wait_window(dialog)
        return dialog.result
