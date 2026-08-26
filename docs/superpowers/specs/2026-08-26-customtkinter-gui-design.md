# OMP Provider Manager CustomTkinter GUI Design

**Status:** Approved by user on 2026-08-26

## Goal

Replace the existing standard Tkinter/ttk presentation with a cohesive CustomTkinter dark dashboard while preserving the existing Provider Manager workflow and behavior. The interface should feel closer to the supplied rounded-card reference image, but remain a practical desktop tool for editing OMP provider configuration.

## Scope

The redesign includes:

- CustomTkinter as the primary UI toolkit.
- A dark-only visual system with OMP-inspired colors.
- A three-zone desktop layout: provider navigation, provider/model workspace, and persistent YAML preview.
- Rounded cards, layered dark surfaces, clear selected/active states, and a restrained purple/blue accent.
- Clear action hierarchy for save, connection testing, model fetching, key storage, validation, and deletion.
- Empty, dirty, busy/loading, warning, error, and success states that remain readable on the dark palette.
- Scrollable provider, model, and preview regions.
- Updated runtime dependency metadata and UI-focused tests/smoke checks as needed.

The redesign does not add a light theme, change the OMP YAML schema, change API behavior, change backup/atomic-save behavior, change credential handling, or add unrelated product features.

## Visual direction

The mode is **Operate**: the application must prioritize scanability, predictable grouping, and task completion over decorative novelty. The supplied reference contributes the visual language—dark navy canvas, rounded dark cards, luminous accent actions, and generous separation—rather than its finance/login content.

The palette uses the semantic colors documented by OMP's theming reference and adapts them for a desktop surface:

| Token | Value | Use |
| --- | --- | --- |
| `app_bg` | `#16161E` | Window background and lowest surface |
| `surface` | `#1F2335` | Sidebar and primary cards |
| `surface_raised` | `#24283B` | Inputs, selected rows, and nested cards |
| `surface_active` | `#2A2F45` | Hover/focus/active backgrounds |
| `border` | `#414868` | Subtle card and input borders |
| `text` | `#C0CAF5` | Primary text |
| `text_muted` | `#A9B1D6` | Secondary labels and supporting copy |
| `text_dim` | `#565F89` | Hints and low-priority metadata |
| `accent` | `#7AA2F7` | Focus, links, selected navigation, and secondary emphasis |
| `accent_strong` | `#BB9AF7` | Primary buttons and important actions |
| `success` | `#9ECE6A` | Successful save/connection/status |
| `warning` | `#E0AF68` | Warnings and dirty state |
| `error` | `#F7768E` | Destructive/error state |
| `info` | `#2AC3DE` | Informational state and progress |

CustomTkinter buttons use solid colors with deliberate hover colors; it does not require a literal gradient to preserve the reference's accent energy. No decorative illustration or new image asset is needed.

## Layout

The main window keeps a desktop-first minimum size around 1180 x 720 so all three work areas remain useful. The grid gives the center workspace the most width, keeps the provider list stable, and lets the YAML inspector stay visible without competing with the editor.

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ OMP Provider Manager                         models.yml path   status        │
├───────────────┬───────────────────────────────────────┬──────────────────────┤
│ Providers     │ Provider configuration                 │ YAML Preview          │
│               │ ┌───────────────────────────────────┐ │ ┌──────────────────┐ │
│ provider rows │ │ identity + connection fields       │ │ │ safe YAML text    │ │
│               │ │ credentials + key action           │ │ │                  │ │
│ + Add         │ │ save / cancel / test / fetch       │ │ │ Refresh / Validate │ │
│ delete        │ └───────────────────────────────────┘ │ └──────────────────┘ │
│ CLI utility   │ Models  count                 + Add    │                      │
│               │ scrollable model rows with actions    │                      │
├───────────────┴───────────────────────────────────────┴──────────────────────┤
│ target path and latest operation message                                    │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Header

- Shows the product name with a compact OMP accent mark made from text, not an external asset.
- Shows the target path as muted supporting text.
- Shows a compact status/dirty indicator so the user can tell whether changes are saved.

### Provider sidebar

- Uses a CustomTkinter scrollable frame for provider rows.
- Each row displays the provider ID and a selected state using `accent`/`surface_active`.
- The empty state explains that the user can add their first provider.
- Add Provider is the prominent sidebar action; Delete is visually separated as a danger action and is disabled when no saved provider is selected.
- Validate OMP CLI remains available as a lower-priority utility action.

### Provider workspace

- The provider form is a rounded card with a clear title and dirty indicator.
- Fields are grouped by task rather than by the old four-column grid:
  - Identity: Provider ID and Base URL.
  - Protocol: API protocol and Auth mode.
  - Credentials: environment-variable reference, write-only API key field, Store Key action, and bearer-header option.
- Save Provider is the primary action. Test Connection and Fetch Models are grouped as operational secondary actions. Cancel is available but visually quieter.
- Auth mode still controls whether credential fields are enabled.

### Models card

- The card header shows `Models` and the current count, with Add Model at the right.
- Models are rendered as selectable, scrollable rows using CustomTkinter widgets. Each row shows ID as the strongest text and name/metadata as supporting text, with Edit and Delete actions available on selection.
- The empty state explains how to add a model manually or fetch models from the provider.
- Existing metadata-preservation and duplicate-prevention rules remain unchanged.

### YAML inspector

- A persistent rounded card keeps the safe YAML preview visible while editing.
- The preview uses a monospace font, muted syntax-like text, and a CustomTkinter textbox with scrolling.
- Refresh Preview and Validate YAML sit directly below the preview so the user understands their scope.
- API keys remain represented by environment-variable references or `[redacted]`; this UI change must not expose a secret.

### Footer/status

- The footer shows the current target path and latest user-readable operation result.
- Status colors are semantic and paired with text; color alone is never the only signal.

## Component boundaries

Add a small `omp_manager/ui/theme.py` module containing palette tokens, widget defaults, and a single dark appearance setup. The application and UI widgets consume these tokens rather than scattering colors throughout the code.

Refactor the existing UI modules as follows:

- `ui/app.py`: use `customtkinter.CTk`, create the three-zone layout, retain service orchestration, dirty-state flow, async callbacks, and save/delete confirmation behavior.
- `ui/provider_editor.py`: become a CustomTkinter card with the same public callbacks and data methods (`load_provider`, `get_provider`, `get_secret`, `clear_secret`, `set_status`, `set_busy`).
- `ui/model_dialog.py`: become a dark CustomTkinter modal while retaining validation and duplicate checks.
- `ui/fetch_dialog.py`: become a dark CustomTkinter selectable model-import modal.
- `ui/preview.py`: retain pure merge/preview helpers; no visual responsibility is added.
- `main.py`: create the CustomTkinter root through the existing `run()` entry point.

The domain models, YAML codec, validation, config storage, API client, environment store, CLI validator, and public callback/service contracts remain unchanged unless a narrow type/import adjustment is required for the toolkit migration.

## Interaction and state behavior

- Selecting another provider still checks for unsaved changes before switching.
- Save validation still blocks on errors, displays warnings, and only clears the dirty state after a successful atomic save.
- Network and CLI operations still run off the UI thread and disable only the relevant controls while busy.
- Destructive provider/model actions keep confirmation dialogs.
- The app remains keyboard navigable in visual reading order: provider navigation, provider fields, credential actions, provider actions, models, then preview utilities.
- Long provider IDs, model names, and paths are clipped or wrapped without expanding the layout unexpectedly; full values remain available through the underlying fields/table interaction.
- A missing configuration shows a helpful blank state instead of an empty dark surface.

## Testing and verification

Implementation must include:

- A focused test that the UI modules and `main` import with the CustomTkinter dependency present.
- Regression coverage for pure helpers and existing provider/model/preview behavior.
- A full `python -m pytest -q` run.
- `python -m compileall -q .` and an import smoke check.
- A manual desktop smoke check when a Windows display is available: launch, add a keyless provider/model, preview YAML, validate, and close with dirty changes.
- A visual pass over the three primary states: empty configuration, populated provider, and busy/error feedback.

## Acceptance criteria

- The app launches with CustomTkinter in dark appearance only.
- The three-zone layout is readable at the supported minimum window size and scrolls long content correctly.
- All existing provider, model, fetch, test, save, preview, validation, backup, and credential workflows still work.
- The UI visibly follows the approved dark rounded-card direction and OMP-inspired semantic palette.
- No API key value is rendered in the preview, status, error, or persisted provider model.
- Automated tests and import/compile checks pass.

## Sources and constraints

- Visual reference supplied by the user: dark rounded-card dashboard with purple/blue emphasis.
- OMP theme reference: https://github.com/can1357/oh-my-pi/blob/main/docs/theme.md
- The project has no usable Git repository metadata in the supplied workspace, so this spec is saved in the project without a commit; implementation checkpoints will be recorded in the plan and verification output.
