# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from voice_director import ElevenLabsClient, TaggingError, VoiceDirector, speak


class FakeBackend:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.prompts = []

    def complete(self, prompt):
        self.prompts.append(prompt)
        return self.answers.pop(0)


class VoiceDirectorTest(unittest.TestCase):
    def test_valid_first_answer(self):
        backend = FakeBackend("[happy] Hello!")
        self.assertEqual(VoiceDirector(backend).direct("Hello!"), "[happy] Hello!")
        self.assertEqual(len(backend.prompts), 1)

    def test_prompt_content(self):
        backend = FakeBackend("[sad] Bonjour.")
        VoiceDirector(backend, allowed_tags=["sad", "happy"]).direct("Bonjour.", language="fr")
        prompt = backend.prompts[0]
        self.assertIn("[sad], [happy]", prompt)
        self.assertIn('"fr"', prompt)
        self.assertTrue(prompt.endswith("Bonjour."))

    def test_code_fence_is_removed(self):
        backend = FakeBackend("```text\n[happy] Hello!\n```")
        self.assertEqual(VoiceDirector(backend).direct("Hello!"), "[happy] Hello!")

    def test_retry_after_changed_wording(self):
        backend = FakeBackend("[happy] Hi!", "[happy] Hello!")
        self.assertEqual(VoiceDirector(backend).direct("Hello!"), "[happy] Hello!")
        self.assertEqual(len(backend.prompts), 2)
        self.assertIn("[happy] Hi!", backend.prompts[1])
        self.assertIn("wording", backend.prompts[1])

    def test_gives_up_after_max_attempts(self):
        backend = FakeBackend("[happy] Hi!", "[happy] Hey!")
        with self.assertRaises(TaggingError) as ctx:
            VoiceDirector(backend, max_attempts=2).direct("Hello!")
        self.assertEqual(ctx.exception.last_answer, "[happy] Hey!")
        self.assertEqual(len(backend.prompts), 2)

    def test_empty_text(self):
        with self.assertRaises(ValueError):
            VoiceDirector(FakeBackend()).direct("   ")


class SpeakTest(unittest.TestCase):
    def test_speak_writes_audio(self):
        client = mock.Mock(spec=ElevenLabsClient)
        client.synthesize.return_value = b"mp3"
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "sub" / "out.mp3"
            result = speak("Hello!", "voice123", language="en", output=out,
                           director=VoiceDirector(FakeBackend("[happy] Hello!")), client=client)
            self.assertEqual(out.read_bytes(), b"mp3")
        self.assertEqual(result.tagged_text, "[happy] Hello!")
        self.assertEqual(result.characters, len("[happy] Hello!"))
        args, kwargs = client.synthesize.call_args
        self.assertEqual(args, ("[happy] Hello!", "voice123"))
        self.assertEqual(kwargs["language"], "en")

    def test_speak_dry_run(self):
        client = mock.Mock(spec=ElevenLabsClient)
        result = speak("Hello!", "voice123", dry_run=True,
                       director=VoiceDirector(FakeBackend("[happy] Hello!")), client=client)
        self.assertIsNone(result.audio)
        client.synthesize.assert_not_called()


if __name__ == "__main__":
    unittest.main()
