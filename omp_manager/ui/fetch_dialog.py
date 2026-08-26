"""Modal selection dialog for fetched remote models with live search and fast rendering."""

from __future__ import annotations

import customtkinter as ctk

from ..api_client import RemoteModel
from . import theme

PAGE_SIZE = 35


class FetchDialog(ctk.CTkToplevel):
    """Let users choose which remote models to import with instant search and zero lag."""

    def __init__(self, master: ctk.CTk | ctk.CTkToplevel | None, models: list[RemoteModel]) -> None:
        super().__init__(master)
        self.title("Import Models from Provider")
        self.geometry("720x560")
        self.minsize(580, 420)
        self.configure(fg_color=theme.APP_BG)

        if master is not None:
            self.transient(master)
        self.grab_set()

        self.result: list[RemoteModel] | None = None
        # Sort models alphabetically A-Z by ID (case-insensitive)
        self._models = sorted(models, key=lambda m: (m.id or "").lower())
        self._sort_reverse: bool = False
        # Store selections in a set for O(1) lookups and memory efficiency
        self._selected_ids: set[str] = {m.id for m in self._models}
        self._filtered_models: list[RemoteModel] = list(self._models)
        self._visible_count: int = PAGE_SIZE
        self._checkbox_vars: list[ctk.BooleanVar] = []
        self._rendered_var_map: dict[str, ctk.BooleanVar] = {}
        self._search_timer_id: str | None = None
        self._load_more_btn: ctk.CTkButton | None = None

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._cancel)

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # Header frame
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 6))
        header_frame.columnconfigure(0, weight=1)

        self.header_title = ctk.CTkLabel(
            header_frame,
            text=f"Found {len(self._models)} remote model(s)",
            font=theme.font_heading(),
            text_color=theme.TEXT,
            anchor="w",
        )
        self.header_title.grid(row=0, column=0, sticky="w")

        self.header_subtitle = ctk.CTkLabel(
            header_frame,
            text="Search and select models to import. Existing model configurations will be preserved.",
            font=theme.font_small(),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self.header_subtitle.grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Search Bar & Filter Stats Card
        search_card = ctk.CTkFrame(self, fg_color="transparent")
        search_card.grid(row=1, column=0, sticky="ew", padx=16, pady=(4, 8))
        search_card.columnconfigure(0, weight=1)

        search_input_frame = ctk.CTkFrame(
            search_card,
            fg_color=theme.SURFACE,
            corner_radius=8,
            border_width=1,
            border_color=theme.BORDER,
        )
        search_input_frame.grid(row=0, column=0, sticky="ew")
        search_input_frame.columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        self.search_entry = ctk.CTkEntry(
            search_input_frame,
            textvariable=self.search_var,
            placeholder_text="🔍 Search models by ID or name (e.g. gpt-4o, claude, deepseek, minimax)...",
            font=theme.font_body(),
            fg_color="transparent",
            border_width=0,
            text_color=theme.TEXT,
            placeholder_text_color=theme.TEXT_DIM,
            height=34,
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(10, 4), pady=2)
        self.search_entry.bind("<KeyRelease>", self._on_search_key)

        self.clear_search_btn = ctk.CTkButton(
            search_input_frame,
            text="✕",
            font=theme.font_bold(),
            fg_color="transparent",
            hover_color=theme.SURFACE_ACTIVE,
            text_color=theme.TEXT_MUTED,
            width=28,
            height=28,
            command=self._clear_search,
        )
        self.clear_search_btn.grid(row=0, column=1, padx=(0, 2), pady=2)

        self.sort_btn = ctk.CTkButton(
            search_input_frame,
            text="A-Z ↑",
            font=theme.font_small(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            border_width=1,
            border_color=theme.BORDER,
            text_color=theme.ACCENT,
            width=58,
            height=26,
            command=self._toggle_sort,
        )
        self.sort_btn.grid(row=0, column=2, padx=(2, 6), pady=2)

        self.status_count_label = ctk.CTkLabel(
            search_card,
            text=self._get_status_text(),
            font=theme.font_small(),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self.status_count_label.grid(row=1, column=0, sticky="w", padx=2, pady=(4, 0))

        # Scrollable list card
        self.scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.SURFACE,
            corner_radius=8,
            border_width=1,
            border_color=theme.BORDER,
            scrollbar_button_color=theme.SURFACE_ACTIVE,
            scrollbar_button_hover_color=theme.BORDER,
        )
        self.scroll_frame.grid(row=2, column=0, sticky="nsew", padx=16, pady=4)
        self.scroll_frame.columnconfigure(0, weight=1)

        # Bottom actions
        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=3, column=0, sticky="ew", padx=16, pady=(8, 14))

        self.select_all_btn = ctk.CTkButton(
            action_bar,
            text="Select All",
            font=theme.font_small(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            border_width=1,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
            width=85,
            command=self._select_all_filtered,
        )
        self.select_all_btn.pack(side="left", padx=(0, 6))

        self.clear_btn = ctk.CTkButton(
            action_bar,
            text="Clear All",
            font=theme.font_small(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            border_width=1,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
            width=85,
            command=self._clear_filtered,
        )
        self.clear_btn.pack(side="left")

        ctk.CTkButton(
            action_bar,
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

        self.accept_btn = ctk.CTkButton(
            action_bar,
            text=f"Import Selected ({len(self._selected_ids)})",
            font=theme.font_bold(),
            fg_color=theme.ACCENT_STRONG,
            hover_color=theme.ACCENT,
            text_color="#FFFFFF",
            width=160,
            command=self._accept,
        )
        self.accept_btn.pack(side="right")

        self._render_models_list()

    def _get_status_text(self) -> str:
        total = len(self._models)
        matching = len(self._filtered_models)
        selected_count = len(self._selected_ids)
        sort_order = "Z-A" if getattr(self, "_sort_reverse", False) else "A-Z"
        query = self.search_var.get().strip()
        if query:
            return f"Matching {matching} of {total} model(s) (Sorted {sort_order}) | {selected_count} selected"
        return f"Total {total} model(s) (Sorted {sort_order}) | {selected_count} selected"

    def _update_ui_counts(self) -> None:
        self.status_count_label.configure(text=self._get_status_text())
        self.accept_btn.configure(text=f"Import Selected ({len(self._selected_ids)})")

    def _toggle_sort(self) -> None:
        self._sort_reverse = not self._sort_reverse
        if hasattr(self, "sort_btn"):
            self.sort_btn.configure(text="Z-A ↓" if self._sort_reverse else "A-Z ↑")
        self._apply_search()

    def _on_search_key(self, _event: object = None) -> None:
        if self._search_timer_id is not None:
            try:
                self.after_cancel(self._search_timer_id)
            except Exception:
                pass
            self._search_timer_id = None
        # Debounce for 160ms to let user type smoothly without freezing the UI
        self._search_timer_id = self.after(160, self._apply_search)

    def _clear_search(self) -> None:
        if self._search_timer_id is not None:
            try:
                self.after_cancel(self._search_timer_id)
            except Exception:
                pass
            self._search_timer_id = None
        self.search_var.set("")
        self._apply_search()
        self.search_entry.focus_set()

    def _apply_search(self) -> None:
        self._search_timer_id = None
        query = self.search_var.get().strip().lower()
        if not query:
            base_list = list(self._models)
        else:
            tokens = query.split()
            base_list = [
                m for m in self._models
                if all(
                    t in m.id.lower() or (m.name and t in m.name.lower())
                    for t in tokens
                )
            ]
        self._filtered_models = sorted(
            base_list,
            key=lambda m: (m.id or "").lower(),
            reverse=getattr(self, "_sort_reverse", False),
        )
        self._visible_count = PAGE_SIZE
        self._render_models_list()
        self._update_ui_counts()

    def _render_models_list(self) -> None:
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        self._rendered_var_map.clear()
        self._checkbox_vars.clear()
        self._load_more_btn = None

        if not self._filtered_models:
            empty_lbl = ctk.CTkLabel(
                self.scroll_frame,
                text="No models match your search.\nTry clearing or modifying the search keywords.",
                font=theme.font_body(),
                text_color=theme.TEXT_DIM,
                justify="center",
            )
            empty_lbl.pack(pady=30, fill="x")
            return

        self._render_slice(0, self._visible_count)

    def _render_slice(self, start_idx: int, end_idx: int) -> None:
        slice_models = self._filtered_models[start_idx:end_idx]

        for model in slice_models:
            is_checked = model.id in self._selected_ids
            var = ctk.BooleanVar(value=is_checked)
            self._checkbox_vars.append(var)
            self._rendered_var_map[model.id] = var

            row_card = ctk.CTkFrame(
                self.scroll_frame,
                fg_color=theme.SURFACE_RAISED,
                corner_radius=6,
                border_width=1,
                border_color=theme.BORDER,
            )
            row_card.pack(fill="x", padx=4, pady=3)
            row_card.columnconfigure(1, weight=1)

            chk = ctk.CTkCheckBox(
                row_card,
                text="",
                variable=var,
                width=24,
                checkbox_width=20,
                checkbox_height=20,
                fg_color=theme.ACCENT,
                hover_color=theme.ACCENT_STRONG,
                border_color=theme.BORDER,
                command=lambda m_id=model.id, v=var: self._on_checkbox_toggled(m_id, v),
            )
            chk.grid(row=0, column=0, rowspan=2, padx=(10, 4), pady=6)

            title_lbl = ctk.CTkLabel(
                row_card,
                text=model.id,
                font=theme.font_bold(),
                text_color=theme.TEXT,
                anchor="w",
            )
            title_lbl.grid(row=0, column=1, sticky="w", padx=4, pady=(6, 0))

            meta_parts: list[str] = []
            if model.name and model.name != model.id:
                meta_parts.append(model.name)
            if model.context_window:
                meta_parts.append(f"{model.context_window:,} ctx")
            if model.max_tokens:
                meta_parts.append(f"{model.max_tokens:,} max tokens")
            if getattr(model, "supports_reasoning", False):
                meta_parts.append("🧠 Reasoning")
            if getattr(model, "supports_images", False):
                meta_parts.append("🖼️ Image")

            if meta_parts:
                meta_lbl = ctk.CTkLabel(
                    row_card,
                    text=" • ".join(meta_parts),
                    font=theme.font_small(),
                    text_color=theme.TEXT_MUTED,
                    anchor="w",
                )
                meta_lbl.grid(row=1, column=1, sticky="w", padx=4, pady=(0, 6))

        if len(self._filtered_models) > end_idx:
            remaining = len(self._filtered_models) - end_idx
            btn_frame = ctk.CTkFrame(self.scroll_frame, fg_color="transparent")
            btn_frame.pack(fill="x", pady=(6, 10))
            self._load_more_btn = ctk.CTkButton(
                btn_frame,
                text=f"🔽 Load More (+{min(PAGE_SIZE, remaining)}) • Showing {end_idx} of {len(self._filtered_models)}",
                font=theme.font_small(),
                fg_color=theme.SURFACE,
                hover_color=theme.SURFACE_ACTIVE,
                border_width=1,
                border_color=theme.BORDER,
                text_color=theme.ACCENT,
                height=30,
                command=lambda bf=btn_frame: self._load_more_items(bf),
            )
            self._load_more_btn.pack(fill="x", padx=4)

    def _load_more_items(self, btn_frame: ctk.CTkFrame) -> None:
        try:
            btn_frame.destroy()
        except Exception:
            pass
        old_count = self._visible_count
        self._visible_count += PAGE_SIZE
        self._render_slice(old_count, self._visible_count)

    def _on_checkbox_toggled(self, model_id: str, var: ctk.BooleanVar) -> None:
        if var.get():
            self._selected_ids.add(model_id)
        else:
            self._selected_ids.discard(model_id)
        self._update_ui_counts()

    def _select_all_filtered(self) -> None:
        for model in self._filtered_models:
            self._selected_ids.add(model.id)
            if model.id in self._rendered_var_map:
                self._rendered_var_map[model.id].set(True)
        self._update_ui_counts()

    def _clear_filtered(self) -> None:
        for model in self._filtered_models:
            self._selected_ids.discard(model.id)
            if model.id in self._rendered_var_map:
                self._rendered_var_map[model.id].set(False)
        self._update_ui_counts()

    def _accept(self) -> None:
        if hasattr(self, "_selected_ids"):
            self.result = [m for m in self._models if m.id in self._selected_ids]
        elif hasattr(self, "_checkbox_vars"):
            self.result = [
                model for index, model in enumerate(self._models)
                if index < len(self._checkbox_vars) and self._checkbox_vars[index].get()
            ]
        else:
            self.result = list(self._models)
        self.destroy()

    def _cancel(self) -> None:
        self.result = None
        self.destroy()

    @classmethod
    def show(
        cls,
        master: ctk.CTk | ctk.CTkToplevel | None,
        models: list[RemoteModel],
    ) -> list[RemoteModel] | None:
        dialog = cls(master, models)
        if master is not None:
            master.wait_window(dialog)
        return dialog.result
