# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
"""The voice director: adds audio tags to a text, then has it spoken."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .backends import Backend, CodexBackend
from .elevenlabs import (
    DEFAULT_MODEL, DEFAULT_OUTPUT_FORMAT, ElevenLabsClient, PronunciationDictionary, VoiceSettings,
)
from .errors import TaggingError
from .prompt import build_prompt, build_retry_prompt
from .tags import DEFAULT_TAGS, check_tagged_text, normalize_tag

_FENCE_RE = re.compile(r"^```[^\n]*\n(.*?)\n?```$", re.DOTALL)


def _clean_answer(answer: str) -> str:
    """Drop a Markdown code fence wrapping the whole answer, if any."""
    answer = answer.strip()
    match = _FENCE_RE.match(answer)
    return match.group(1).strip() if match else answer


class VoiceDirector:
    """Asks a language model backend to insert audio tags into a text.

    Every answer is checked: the wording must be unchanged (case and
    whitespace aside) and only allowed tags may be used. A rejected answer
    is sent back to the backend with the reasons, up to ``max_attempts``
    calls in total.
    """

    def __init__(self, backend: Backend | None = None,
                 allowed_tags: Iterable[str] = DEFAULT_TAGS, max_attempts: int = 3):
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self.backend = backend if backend is not None else CodexBackend()
        self.allowed_tags = tuple(normalize_tag(t) for t in allowed_tags)
        if not self.allowed_tags:
            raise ValueError("allowed_tags must not be empty")
        self.max_attempts = max_attempts

    def direct(self, text: str, language: str | None = None) -> str:
        """Return ``text`` with audio tags inserted.

        :param language: ISO 639 code of the text (e.g. 'fr'), given to the
            model as information only; the text is never translated.
        :raises TaggingError: no valid answer after ``max_attempts`` calls.
        """
        text = text.strip()
        if not text:
            raise ValueError("text must not be empty")
        base_prompt = build_prompt(text, self.allowed_tags, language)
        prompt = base_prompt
        for _ in range(self.max_attempts):
            answer = _clean_answer(self.backend.complete(prompt))
            problems = check_tagged_text(text, answer, self.allowed_tags)
            if not problems:
                return answer
            prompt = build_retry_prompt(base_prompt, text, answer, problems)
        raise TaggingError(
            f"No valid tagged text after {self.max_attempts} attempt(s): " + "; ".join(problems),
            last_answer=answer, problems=problems,
        )


@dataclass
class SpeechResult:
    """Outcome of :func:`speak`. ``audio`` is None in a dry run."""
    text: str
    tagged_text: str
    audio: bytes | None

    @property
    def characters(self) -> int:
        """Characters sent (or that would be sent) to ElevenLabs."""
        return len(self.tagged_text)


def speak(text: str, voice_id: str, *, language: str | None = None,
          output: str | Path | None = None, dry_run: bool = False,
          director: VoiceDirector | None = None, client: ElevenLabsClient | None = None,
          model_id: str = DEFAULT_MODEL, output_format: str = DEFAULT_OUTPUT_FORMAT,
          voice_settings: VoiceSettings | None = None,
          pronunciation_dictionaries: Iterable[PronunciationDictionary] = ()) -> SpeechResult:
    """Tag ``text`` with the director, then synthesize it with ElevenLabs.

    ``language`` is used both by the director and as the ElevenLabs
    ``language_code``. When ``output`` is given, the audio is written there
    (parent directories are created). With ``dry_run``, the text is tagged
    but ElevenLabs is not called and nothing is written.
    """
    director = director if director is not None else VoiceDirector()
    tagged = director.direct(text, language=language)
    if dry_run:
        return SpeechResult(text=text, tagged_text=tagged, audio=None)
    client = client if client is not None else ElevenLabsClient()
    audio = client.synthesize(
        tagged, voice_id, model_id=model_id, language=language, output_format=output_format,
        voice_settings=voice_settings, pronunciation_dictionaries=pronunciation_dictionaries,
    )
    if output is not None:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(audio)
    return SpeechResult(text=text, tagged_text=tagged, audio=audio)
