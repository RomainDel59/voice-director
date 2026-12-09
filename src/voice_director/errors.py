# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
"""Exceptions raised by voice-director."""

from __future__ import annotations


class VoiceDirectorError(Exception):
    """Base class of every error raised by voice-director."""


class BackendError(VoiceDirectorError):
    """The language model backend (e.g. Codex CLI) could not produce an answer."""


class TaggingError(VoiceDirectorError):
    """The backend kept returning an invalid tagged text.

    ``last_answer`` is the last answer received and ``problems`` lists why it
    was rejected.
    """

    def __init__(self, message: str, last_answer: str, problems: list[str]):
        super().__init__(message)
        self.last_answer = last_answer
        self.problems = problems


class ElevenLabsError(VoiceDirectorError):
    """The ElevenLabs API could not be reached or returned an error.

    ``status`` is the HTTP status code, or None when no response was received.
    """

    def __init__(self, message: str, status: int | None = None, body: str = ""):
        super().__init__(message)
        self.status = status
        self.body = body
