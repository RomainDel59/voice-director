# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from voice_director import BackendError, CodexBackend


def fake_run(answer=None, returncode=0, stdout="", stderr=""):
    """Imitate ``codex exec``: write ``answer`` to the --output-last-message file."""
    calls = []

    def run(command, **kwargs):
        calls.append((command, kwargs))
        if answer is not None:
            Path(command[command.index("--output-last-message") + 1]).write_text(answer, encoding="utf-8")
        return subprocess.CompletedProcess(command, returncode, stdout=stdout, stderr=stderr)

    return run, calls


@mock.patch("voice_director.backends.shutil.which", return_value="/usr/bin/codex")
class CodexBackendTest(unittest.TestCase):
    def test_answer_from_last_message_file(self, _which):
        run, calls = fake_run(answer="  [happy] Hello!\n", stdout="noise")
        with mock.patch("voice_director.backends.subprocess.run", run):
            self.assertEqual(CodexBackend(model="gpt-x").complete("PROMPT"), "[happy] Hello!")
        command, kwargs = calls[0]
        self.assertEqual(command[:2], ["/usr/bin/codex", "exec"])
        self.assertIn("read-only", command)
        self.assertEqual(command[command.index("--model") + 1], "gpt-x")
        self.assertEqual(command[-1], "-")
        self.assertEqual(kwargs["input"], "PROMPT")

    def test_falls_back_to_stdout(self, _which):
        run, _ = fake_run(stdout="[happy] Hello!")
        with mock.patch("voice_director.backends.subprocess.run", run):
            self.assertEqual(CodexBackend().complete("PROMPT"), "[happy] Hello!")

    def test_failure(self, _which):
        run, _ = fake_run(returncode=1, stderr="not logged in")
        with mock.patch("voice_director.backends.subprocess.run", run):
            with self.assertRaisesRegex(BackendError, "not logged in"):
                CodexBackend().complete("PROMPT")

    def test_empty_answer(self, _which):
        run, _ = fake_run(answer="  ")
        with mock.patch("voice_director.backends.subprocess.run", run):
            with self.assertRaises(BackendError):
                CodexBackend().complete("PROMPT")

    def test_timeout(self, _which):
        def run(command, **kwargs):
            raise subprocess.TimeoutExpired(command, 1)
        with mock.patch("voice_director.backends.subprocess.run", run):
            with self.assertRaisesRegex(BackendError, "within"):
                CodexBackend(timeout=1).complete("PROMPT")

    def test_not_installed(self, which):
        which.return_value = None
        with self.assertRaisesRegex(BackendError, "not found"):
            CodexBackend().complete("PROMPT")


if __name__ == "__main__":
    unittest.main()
