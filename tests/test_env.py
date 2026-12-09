# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
import tempfile
import unittest
from pathlib import Path

from voice_director.env import read_env_file


class ReadEnvFileTest(unittest.TestCase):
    def test_syntax(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / ".env"
            path.write_text(
                "# comment\n"
                "\n"
                "PLAIN=abc\n"
                "export EXPORTED = def\n"
                'DOUBLE="with # hash"\n'
                "SINGLE='quoted'\n"
                "COMMENTED=value # trailing comment\n"
                "EMPTY=\n"
                "not a variable\n",
                encoding="utf-8",
            )
            self.assertEqual(read_env_file(path), {
                "PLAIN": "abc",
                "EXPORTED": "def",
                "DOUBLE": "with # hash",
                "SINGLE": "quoted",
                "COMMENTED": "value",
                "EMPTY": "",
            })

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(read_env_file(Path(d) / ".env"), {})


if __name__ == "__main__":
    unittest.main()
