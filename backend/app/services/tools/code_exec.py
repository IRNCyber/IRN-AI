from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass

from app.core.config import settings


@dataclass(frozen=True)
class ExecResult:
    stdout: str
    stderr: str
    exit_code: int


def run_python(code: str, timeout_s: int = 5) -> ExecResult:
    if not settings.code_exec_enabled:
        raise PermissionError("Code execution is disabled. Set CODE_EXEC_ENABLED=true to enable.")

    proc = subprocess.run(
        [sys.executable, "-I", "-c", code],
        capture_output=True,
        text=True,
        timeout=timeout_s,
        check=False,
    )
    return ExecResult(stdout=proc.stdout, stderr=proc.stderr, exit_code=proc.returncode)

