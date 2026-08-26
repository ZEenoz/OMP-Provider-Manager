"""Credential storage abstractions for user environment variables."""

from __future__ import annotations

import ctypes
import os
import re
from typing import Protocol
from ctypes import wintypes


_ENV_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_WM_SETTINGCHANGE = 0x001A
_HWND_BROADCAST = 0xFFFF
_SMTO_ABORTIFHUNG = 0x0002


def is_valid_env_name(name: str) -> bool:
    """Return whether a name follows a conventional environment variable form."""

    return isinstance(name, str) and _ENV_NAME_RE.fullmatch(name.strip()) is not None


class EnvironmentBackend(Protocol):
    """Backend contract used by the UI-facing environment store."""

    persistent: bool

    def get(self, name: str) -> str | None:
        ...

    def set_user(self, name: str, value: str) -> None:
        ...


class EnvironmentStore:
    """Validate and delegate environment-variable operations to a backend."""

    def __init__(self, backend: EnvironmentBackend) -> None:
        self._backend = backend

    @property
    def persistent(self) -> bool:
        return bool(getattr(self._backend, "persistent", False))

    def get(self, name: str) -> str | None:
        if not is_valid_env_name(name):
            return None
        return self._backend.get(name.strip())

    def set_user(self, name: str, value: str) -> None:
        clean_name = name.strip() if isinstance(name, str) else ""
        if not is_valid_env_name(clean_name):
            raise ValueError("invalid environment-variable name")
        if not isinstance(value, str) or not value:
            raise ValueError("environment-variable value is required")
        self._backend.set_user(clean_name, value)


class ProcessEnvironmentBackend:
    """Fallback backend used when the application is not running on Windows."""

    persistent = False

    def get(self, name: str) -> str | None:
        return os.environ.get(name)

    def set_user(self, name: str, value: str) -> None:
        os.environ[name] = value


class WindowsRegistryBackend:
    """Persist user variables in HKCU\\Environment and notify applications."""

    persistent = True

    def get(self, name: str) -> str | None:
        import winreg

        current = os.environ.get(name)
        if current is not None:
            return current
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                value, _value_type = winreg.QueryValueEx(key, name)
        except FileNotFoundError:
            return None
        return value if isinstance(value, str) else None

    def set_user(self, name: str, value: str) -> None:
        import winreg

        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER,
            "Environment",
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
        os.environ[name] = value
        self._broadcast_environment_change()

    @staticmethod
    def _broadcast_environment_change() -> None:
        result = wintypes.DWORD()
        ctypes.windll.user32.SendMessageTimeoutW(
            _HWND_BROADCAST,
            _WM_SETTINGCHANGE,
            0,
            "Environment",
            _SMTO_ABORTIFHUNG,
            5000,
            ctypes.byref(result),
        )


def create_default_environment_store() -> EnvironmentStore:
    """Create the platform-appropriate environment store."""

    backend: EnvironmentBackend
    if os.name == "nt":
        backend = WindowsRegistryBackend()
    else:
        backend = ProcessEnvironmentBackend()
    return EnvironmentStore(backend)
