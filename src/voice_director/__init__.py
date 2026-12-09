# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
"""voice-director: let an AI voice director add audio tags to a text, then
turn it into speech with ElevenLabs."""

from .backends import Backend, CodexBackend
from .director import SpeechResult, VoiceDirector, speak
from .elevenlabs import ElevenLabsClient, PronunciationDictionary, VoiceSettings
from .errors import BackendError, ElevenLabsError, TaggingError, VoiceDirectorError
from .tags import DEFAULT_TAGS, check_tagged_text, load_tags_file, strip_tags

__version__ = "0.1.0"

__all__ = [
    "Backend", "BackendError", "CodexBackend", "DEFAULT_TAGS", "ElevenLabsClient",
    "ElevenLabsError", "PronunciationDictionary", "SpeechResult", "TaggingError",
    "VoiceDirector", "VoiceDirectorError", "VoiceSettings", "check_tagged_text",
    "load_tags_file", "speak", "strip_tags",
]
