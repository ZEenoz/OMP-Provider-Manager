"""OMP CLI availability validation."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from typing import Callable, Any

from .constants import OMP_CLI_TIMEOUT_SECONDS


@dataclass(frozen=True)
class CliValidationResult:
    """Safe result from checking whether the OMP executable is available."""

    status: str
    message: str
    version_output: str = ""


def validate_omp_cli(
    which: Callable[[str], str | None] = shutil.which,
    runner: Callable[..., Any] = subprocess.run,
    timeout: float = OMP_CLI_TIMEOUT_SECONDS,
) -> CliValidationResult:
    """Locate `omp` and run its version command."""

    executable = which("omp")
    if executable is None:
        return CliValidationResult(
            status="not_found",
            message="OMP CLI was not found in PATH",
        )

    try:
        completed = runner(
            ["omp", "--version"],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return CliValidationResult(
            status="timeout",
            message="OMP CLI version check timed out",
        )
    except OSError:
        return CliValidationResult(
            status="failed",
            message="OMP CLI could not be started",
        )

    stdout = (completed.stdout or "").strip()
    stderr = (completed.stderr or "").strip()
    if completed.returncode == 0:
        return CliValidationResult(
            status="available",
            message="OMP CLI is available",
            version_output=stdout,
        )
    detail = stderr or stdout or "OMP CLI returned a nonzero exit code"
    return CliValidationResult(status="failed", message=detail)
