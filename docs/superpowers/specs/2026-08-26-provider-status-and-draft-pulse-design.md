# Provider Status Indicators, Pulsing Draft Animation, and Real-Time Preview Design

## Overview
This design improves the visual clarity and user experience of the OMP Provider Manager desktop app, addressing user confusion when managing multiple providers and drafting new ones (such as `gateway-merge`).

## Key Requirements & Features

### 1. Distinct Saved Provider Indicators
- Every saved provider in the left sidebar displays a clear checkmark indicator: `✓  <provider_id>`.
- Visual styling for saved providers:
  - Default: Dark raised background (`SURFACE_RAISED`), border in `BORDER`, text in `TEXT` with green `✓`.
  - Selected for inspection: Highlighted with `SURFACE_ACTIVE` and `ACCENT` border.

### 2. Pulsing Purple Animation for Active Draft / Editing
- When clicking `+ Add Provider` or drafting a new provider:
  - All existing saved providers remain visible at the top of the sidebar.
  - A draft item appears at the bottom with label: `⚡ <draft_id> (Drafting...)`.
  - The draft item has a **pulsing purple animation** (smoothly cycling border and background between `#BB9AF7` / `#2D1E4E` and `#7AA2F7` / `#1F2335` every 500ms).
  - Editing the `Provider ID` entry field dynamically updates the draft item label without rebuilding the widget tree or interrupting focus.
- When modifying an already saved provider, the item displays `✏️  <provider_id> (Editing)` with pulsing highlight until saved or cancelled.
- Animation loop automatically stops when the draft is saved, cancelled, or when the application closes.

### 3. Real-Time YAML Preview of Appended Drafts
- The Safe YAML Preview on the right reflects all saved providers plus the active draft in real-time.
- If the draft's ID is empty or being typed, a fallback preview identifier (e.g. `draft-provider` or current input) is maintained to avoid malformed preview.
- All credential references are properly sanitized in the preview.

### 4. Clear Save Validation Feedback
- If a user attempts to save with missing fields (e.g., `Base URL` empty, or `API Key Environment Variable` missing when Auth Mode is `apiKey`):
  - A clear warning dialog / status highlights the exact missing fields so the user immediately understands why `gateway-merge` or any provider cannot yet be saved.

## Architecture & Component Changes

- **`omp_manager/ui/theme.py`**:
  - Add color tokens for draft pulse: `PULSE_PURPLE_A = "#BB9AF7"`, `PULSE_PURPLE_B = "#7AA2F7"`, `PULSE_PURPLE_BG = "#2D1E4E"`.
- **`omp_manager/ui/app.py`**:
  - Add `_pulse_timer` management and `_tick_pulse()` animation loop.
  - Update `_refresh_provider_list()` to render `✓` icons for saved providers and manage the draft/editing button.
  - Update `_save_current()` to show a clear warning popup when validation fails.
  - Ensure real-time preview updates in `_mark_dirty()` include the active draft alongside saved providers.
- **`omp_manager/ui/preview.py`**:
  - Ensure `preview_yaml` gracefully handles candidate providers with empty or in-progress IDs.
- **`tests/test_ui_helpers.py`**:
  - Add tests for provider label formatting, draft previewing, and validation error messages.
