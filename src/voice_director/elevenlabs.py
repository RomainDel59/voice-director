# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
"""Minimal ElevenLabs text-to-speech client (standard library only)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .env import DEFAULT_ENV_FILE, read_env_file
from .errors import ElevenLabsError

API_BASE = "https://api.elevenlabs.io/v1"
API_KEY_ENV = "ELEVENLABS_API_KEY"
DEFAULT_MODEL = "eleven_v4"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"


@dataclass(frozen=True)
class VoiceSettings:
    """Optional voice settings; a field left to None is not sent, so the
    voice's own setting applies."""
    stability: float | None = None
    similarity_boost: float | None = None
    style: float | None = None

    def to_payload(self) -> dict:
        return {k: v for k, v in vars(self).items() if v is not None}


@dataclass(frozen=True)
class PronunciationDictionary:
    """A pronunciation dictionary of the ElevenLabs account. Without
    ``version_id``, ElevenLabs uses its latest version."""
    dictionary_id: str
    version_id: str | None = None

    def to_payload(self) -> dict:
        payload = {"pronunciation_dictionary_id": self.dictionary_id}
        if self.version_id:
            payload["version_id"] = self.version_id
        return payload


def resolve_api_key(env_file: str | Path | None = DEFAULT_ENV_FILE) -> str:
    """Return the ELEVENLABS_API_KEY environment variable if set, otherwise
    its value in ``env_file`` (relative paths are resolved from the current
    directory), otherwise an empty string."""
    key = os.environ.get(API_KEY_ENV, "")
    if not key and env_file is not None:
        key = read_env_file(env_file).get(API_KEY_ENV, "")
    return key


class ElevenLabsClient:
    """ElevenLabs API client.

    :param api_key: API key; when None, it is read by
        :func:`resolve_api_key` from the ELEVENLABS_API_KEY environment
        variable, then from ``env_file``. It is only required when a request
        is actually sent.
    :param env_file: ``.env`` file to read the key from (default: ``.env``
        in the current directory); None disables it.
    """

    def __init__(self, api_key: str | None = None, base_url: str = API_BASE, timeout: float = 120,
                 env_file: str | Path | None = DEFAULT_ENV_FILE):
        self.api_key = api_key if api_key is not None else resolve_api_key(env_file)
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, method: str, path: str, query: dict | None = None,
                 body: dict | None = None) -> bytes:
        if not self.api_key:
            raise ElevenLabsError(
                f"No ElevenLabs API key: add {API_KEY_ENV}=<your key> to a .env file "
                "(see .env.example) or set it as an environment variable"
            )
        url = self.base_url + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        headers = {"xi-api-key": self.api_key}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return response.read()
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")
            e.close()
            raise ElevenLabsError(f"ElevenLabs API error {e.code} on {path}: {detail}",
                                  status=e.code, body=detail) from e
        except (urllib.error.URLError, TimeoutError) as e:
            raise ElevenLabsError(f"Could not reach ElevenLabs on {path}: {e}") from e

    def synthesize(self, text: str, voice_id: str, *, model_id: str = DEFAULT_MODEL,
                   language: str | None = None, output_format: str = DEFAULT_OUTPUT_FORMAT,
                   voice_settings: VoiceSettings | None = None,
                   pronunciation_dictionaries: Iterable[PronunciationDictionary] = ()) -> bytes:
        """Convert ``text`` (which may contain audio tags) to speech and
        return the audio bytes.

        ``language`` is an ISO 639-1 code (e.g. 'fr') sent as
        ``language_code`` to enforce the language; ElevenLabs ignores it for
        models that do not support it.
        """
        body: dict = {"text": text, "model_id": model_id}
        if language:
            body["language_code"] = language
        settings = voice_settings.to_payload() if voice_settings else {}
        if settings:
            body["voice_settings"] = settings
        dictionaries = [d.to_payload() for d in pronunciation_dictionaries]
        if dictionaries:
            body["pronunciation_dictionary_locators"] = dictionaries
        path = f"/text-to-speech/{urllib.parse.quote(voice_id, safe='')}"
        return self._request("POST", path, query={"output_format": output_format}, body=body)

    def get_remaining_characters(self) -> int:
        """Characters left in the current subscription period."""
        data = json.loads(self._request("GET", "/user/subscription"))
        return data["character_limit"] - data["character_count"]
