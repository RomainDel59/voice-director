# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
import tempfile
import unittest
from pathlib import Path

from voice_director.tags import (
    DEFAULT_TAGS, check_tagged_text, find_tags, load_tags_file, normalize_tag, strip_tags,
)


class TagsTest(unittest.TestCase):
    def test_normalize_tag(self):
        self.assertEqual(normalize_tag(" [Laughs   Harder] "), "laughs harder")

    def test_find_and_strip(self):
        tagged = "[happy] Hello there! [sighs]  So tired."
        self.assertEqual(find_tags(tagged), ["happy", "sighs"])
        self.assertEqual(strip_tags(tagged), "Hello there! So tired.")

    def test_valid_tagging(self):
        self.assertEqual(
            check_tagged_text("Hello there! So tired.", "[happy] Hello there! [tired] So tired.",
                              DEFAULT_TAGS),
            [],
        )

    def test_case_and_whitespace_are_ignored(self):
        self.assertEqual(check_tagged_text("Hello  there", "[happy] hello there", DEFAULT_TAGS), [])

    def test_changed_wording(self):
        problems = check_tagged_text("Hello there", "[happy] Hello you", DEFAULT_TAGS)
        self.assertEqual(len(problems), 1)
        self.assertIn("wording", problems[0])

    def test_unknown_tag(self):
        problems = check_tagged_text("Hello", "[ecstatic] Hello", DEFAULT_TAGS)
        self.assertEqual(len(problems), 1)
        self.assertIn("[ecstatic]", problems[0])

    def test_brackets_already_in_original_are_not_added_tags(self):
        self.assertEqual(check_tagged_text("See [note 1].", "[calm] See [note 1].", ["calm"]), [])

    def test_load_tags_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "tags.txt"
            path.write_text("# my tags\n[Happy]\n\nsad\n", encoding="utf-8")
            self.assertEqual(load_tags_file(path), ("happy", "sad"))

    def test_load_empty_tags_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "tags.txt"
            path.write_text("# nothing\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_tags_file(path)


if __name__ == "__main__":
    unittest.main()
