# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
"""Language model backends: what answers the tagging prompt."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol, runtime_checkable

from .errors import BackendError


@runtime_checkable
class Backend(Protocol):
    """Anything able to answer a prompt with plain text.

    Implement this protocol to use another model than Codex CLI.
    """

    def complete(self, prompt: str) -> str:
        ...


class CodexBackend:
    """Answers prompts with the OpenAI Codex CLI (``codex exec``).

    Codex CLI must be installed and signed in. Each call runs in a fresh,
    empty temporary directory with a read-only sandbox and without
    persisting the session, so Codex never sees or touches the caller's
    files.

    :param executable: name or path of the Codex executable.
    :param model: model passed to ``codex exec --model``; None uses the
        Codex configuration default.
    :param timeout: seconds to wait for an answer.
    :param extra_args: additional arguments inserted before the prompt.
    """

    def __init__(self, executable: str = "codex", model: str | None = None,
                 timeout: float = 300, extra_args: Sequence[str] = ()):
        self.executable = executable
        self.model = model
        self.timeout = timeout
        self.extra_args = tuple(extra_args)

    def _resolve_executable(self) -> str:
        # shutil.which also resolves Windows launchers (.cmd, .exe).
        path = shutil.which(self.executable)
        if not path:
            raise BackendError(
                f"Codex CLI not found ('{self.executable}'). Install it and sign in: "
                "https://github.com/openai/codex"
            )
        return path

    def complete(self, prompt: str) -> str:
        executable = self._resolve_executable()
        with tempfile.TemporaryDirectory(prefix="voice-director-") as workdir:
            answer_file = Path(workdir) / "answer.txt"
            command = [
                executable, "exec",
                "--sandbox", "read-only",
                "--skip-git-repo-check",
                "--ephemeral",
                "--output-last-message", str(answer_file),
            ]
            if self.model:
                command += ["--model", self.model]
            command += [*self.extra_args, "-"]
            try:
                proc = subprocess.run(
                    command, input=prompt, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", cwd=workdir, timeout=self.timeout,
                )
            except subprocess.TimeoutExpired as e:
                raise BackendError(f"Codex did not answer within {self.timeout} seconds") from e
            except OSError as e:
                raise BackendError(f"Could not run Codex: {e}") from e
            if proc.returncode != 0:
                raise BackendError(
                    f"Codex failed (exit code {proc.returncode}): {proc.stderr.strip()[-1000:]}"
                )
            if answer_file.exists():
                answer = answer_file.read_text(encoding="utf-8", errors="replace")
            else:
                answer = proc.stdout
        answer = answer.strip()
        if not answer:
            raise BackendError("Codex returned an empty answer")
        return answer
