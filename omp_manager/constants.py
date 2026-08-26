"""Shared V1 configuration constants."""

SUPPORTED_APIS = (
    "openai-completions",
    "openai-responses",
    "openai-codex-responses",
    "anthropic-messages",
    "google-generative-ai",
)
AUTH_MODES = ("apiKey", "none")
DEFAULT_TIMEOUT_SECONDS = 15.0
OMP_CLI_TIMEOUT_SECONDS = 10.0
