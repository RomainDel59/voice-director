# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from voice_director import ElevenLabsClient, ElevenLabsError, PronunciationDictionary, VoiceSettings


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class ElevenLabsClientTest(unittest.TestCase):
    def test_synthesize_request(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(b"mp3")) as urlopen:
            audio = ElevenLabsClient(api_key="KEY").synthesize(
                "[happy] Bonjour !", "voice/1", language="fr",
                voice_settings=VoiceSettings(stability=0.5),
                pronunciation_dictionaries=[PronunciationDictionary("dict", "v2")],
            )
        self.assertEqual(audio, b"mp3")
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(
            request.full_url,
            "https://api.elevenlabs.io/v1/text-to-speech/voice%2F1?output_format=mp3_44100_128",
        )
        self.assertEqual(request.get_header("Xi-api-key"), "KEY")
        self.assertEqual(json.loads(request.data), {
            "text": "[happy] Bonjour !",
            "model_id": "eleven_v4",
            "language_code": "fr",
            "voice_settings": {"stability": 0.5},
            "pronunciation_dictionary_locators": [
                {"pronunciation_dictionary_id": "dict", "version_id": "v2"},
            ],
        })

    def test_minimal_body(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(b"mp3")) as urlopen:
            ElevenLabsClient(api_key="KEY").synthesize("Hello", "v", voice_settings=VoiceSettings())
        self.assertEqual(json.loads(urlopen.call_args.args[0].data),
                         {"text": "Hello", "model_id": "eleven_v4"})

    def test_remaining_characters(self):
        body = json.dumps({"character_limit": 1000, "character_count": 250}).encode()
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body)):
            self.assertEqual(ElevenLabsClient(api_key="KEY").get_remaining_characters(), 750)

    def test_http_error(self):
        error = urllib.error.HTTPError("url", 401, "Unauthorized", {}, io.BytesIO(b"bad key"))
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(ElevenLabsError) as ctx:
                ElevenLabsClient(api_key="KEY").synthesize("Hello", "v")
        self.assertEqual(ctx.exception.status, 401)
        self.assertIn("bad key", str(ctx.exception))

    def test_missing_api_key(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(ElevenLabsError, "ELEVENLABS_API_KEY"):
                ElevenLabsClient(env_file=Path(d) / ".env").synthesize("Hello", "v")

    def test_api_key_from_env_file(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict("os.environ", {}, clear=True):
            env_file = Path(d) / ".env"
            env_file.write_text("ELEVENLABS_API_KEY=FILEKEY\n", encoding="utf-8")
            self.assertEqual(ElevenLabsClient(env_file=env_file).api_key, "FILEKEY")

    def test_environment_variable_wins_over_env_file(self):
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.dict("os.environ", {"ELEVENLABS_API_KEY": "ENVKEY"}):
            env_file = Path(d) / ".env"
            env_file.write_text("ELEVENLABS_API_KEY=FILEKEY\n", encoding="utf-8")
            self.assertEqual(ElevenLabsClient(env_file=env_file).api_key, "ENVKEY")

    def test_explicit_api_key_wins(self):
        with mock.patch.dict("os.environ", {"ELEVENLABS_API_KEY": "ENVKEY"}):
            self.assertEqual(ElevenLabsClient(api_key="ARGKEY").api_key, "ARGKEY")


if __name__ == "__main__":
    unittest.main()
