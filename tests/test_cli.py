# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from voice_director import cli


class FakeBackend:
    def __init__(self, *args, **kwargs):
        pass

    def complete(self, prompt):
        return "[happy] Hello!"


def run_cli(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(argv))
    return code, out.getvalue(), err.getvalue()


@mock.patch("voice_director.cli.CodexBackend", FakeBackend)
class CliTest(unittest.TestCase):
    def test_direct(self):
        code, out, _ = run_cli("direct", "Hello!")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "[happy] Hello!")

    def test_direct_from_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "text.txt"
            path.write_text("Hello!\n", encoding="utf-8")
            code, out, _ = run_cli("direct", "--file", str(path))
        self.assertEqual((code, out.strip()), (0, "[happy] Hello!"))

    def test_rejected_answer(self):
        code, _, err = run_cli("direct", "Something else", "--max-attempts", "1")
        self.assertEqual(code, 1)
        self.assertIn("wording", err)

    def test_speak(self):
        client = mock.Mock()
        client.synthesize.return_value = b"mp3"
        with tempfile.TemporaryDirectory() as d, \
                mock.patch("voice_director.cli.ElevenLabsClient", return_value=client):
            out_file = Path(d) / "out.mp3"
            code, _, _ = run_cli("speak", "Hello!", "-v", "voice1", "-o", str(out_file),
                                 "-l", "en", "--style", "0.3", "--pronunciation-dictionary", "d1:v1")
            self.assertEqual(out_file.read_bytes(), b"mp3")
        self.assertEqual(code, 0)
        kwargs = client.synthesize.call_args.kwargs
        self.assertEqual(kwargs["language"], "en")
        self.assertEqual(kwargs["voice_settings"].style, 0.3)
        self.assertEqual(kwargs["pronunciation_dictionaries"][0].version_id, "v1")

    def test_speak_dry_run(self):
        client = mock.Mock()
        client.get_remaining_characters.return_value = 500
        with tempfile.TemporaryDirectory() as d, \
                mock.patch("voice_director.cli.ElevenLabsClient", return_value=client):
            out_file = Path(d) / "out.mp3"
            code, _, err = run_cli("speak", "Hello!", "-v", "voice1", "-o", str(out_file), "--dry-run")
            self.assertFalse(out_file.exists())
        self.assertEqual(code, 0)
        client.synthesize.assert_not_called()
        self.assertIn("[happy] Hello!", err)
        self.assertIn("500", err)

    def test_synthesize_skips_director(self):
        client = mock.Mock()
        client.synthesize.return_value = b"mp3"
        with tempfile.TemporaryDirectory() as d, \
                mock.patch("voice_director.cli.ElevenLabsClient", return_value=client):
            code, _, _ = run_cli("synthesize", "[sad] Bye.", "-v", "v", "-o", str(Path(d) / "a.mp3"))
        self.assertEqual(code, 0)
        self.assertEqual(client.synthesize.call_args.args[0], "[sad] Bye.")

    def test_tags(self):
        code, out, _ = run_cli("tags")
        self.assertEqual(code, 0)
        self.assertIn("[whispers]", out.splitlines())


if __name__ == "__main__":
    unittest.main()
