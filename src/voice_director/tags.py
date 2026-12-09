# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
"""Audio tags handling: the default allow-list and the checks applied to a
tagged text before it is sent to text-to-speech."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

# Audio tags shown by ElevenLabs as examples for Eleven v3 and v4, in its
# prompting best practices (https://elevenlabs.io/docs/best-practices/prompting/eleven-v3)
# and in its "What are Eleven v3 Audio Tags" article. ElevenLabs does not
# publish an exhaustive list: other tags may work. Sound effect tags
# ([gunshot], [applause]...) are left out, as they do not belong in a text
# read aloud.
DEFAULT_TAGS: tuple[str, ...] = (
    # Emotions and states
    "happy", "happily", "sad", "sorrowful", "angry", "annoyed", "appalled",
    "excited", "tired", "awe", "surprised", "curious", "thoughtful", "impressed",
    "delighted", "frustrated", "sheepishly", "cautiously", "panicking",
    "mischievously", "sarcastic", "questioning", "reassuring", "sympathetic",
    "warmly", "warming", "deadpan", "dramatic", "dramatically", "professional",
    # Non-verbal reactions
    "laughs", "laughs harder", "starts laughing", "chuckles", "giggles",
    "wheezing", "sighs", "sigh", "exhales", "exhales sharply", "inhales deeply",
    "crying", "snorts", "clears throat", "gulps", "swallows", "muttering",
    "frustrated sigh", "happy gasp",
    # Delivery
    "whispers", "whisper", "shouts", "shouting", "short pause", "long pause",
    "pause", "dramatic tone", "interrupted", "overlapping", "rushed", "drawn out",
    # Special
    "sings", "woo",
)

TAG_RE = re.compile(r"\[([^\[\]]*)\]")
_SPACES_RE = re.compile(r"\s+")


def normalize_tag(tag: str) -> str:
    """Lower-case a tag and drop its brackets and surrounding spaces."""
    tag = tag.strip()
    if tag.startswith("[") and tag.endswith("]"):
        tag = tag[1:-1]
    return _SPACES_RE.sub(" ", tag).strip().lower()


def find_tags(text: str) -> list[str]:
    """Return the normalized tags found in ``text``, in order."""
    return [normalize_tag(m.group(1)) for m in TAG_RE.finditer(text)]


def strip_tags(text: str) -> str:
    """Remove every tag and collapse whitespace."""
    return _SPACES_RE.sub(" ", TAG_RE.sub(" ", text)).strip()


def check_tagged_text(original: str, tagged: str, allowed_tags: Iterable[str]) -> list[str]:
    """Return why ``tagged`` is not a valid tagging of ``original`` (empty
    list when it is valid).

    A valid tagged text has exactly the words of the original (case and
    whitespace ignored) and only uses allowed tags. Bracketed text already
    present in the original is not counted as an added tag.
    """
    problems = []
    if strip_tags(original).lower() != strip_tags(tagged).lower():
        problems.append("the wording of the text was changed (words added, removed or modified)")

    allowed = {normalize_tag(t) for t in allowed_tags}
    added = Counter(find_tags(tagged)) - Counter(find_tags(original))
    unknown = sorted(t for t in added if t not in allowed)
    if unknown:
        problems.append("tags outside the allowed list were used: "
                        + ", ".join(f"[{t}]" for t in unknown))
    return problems


def load_tags_file(path: str | Path) -> tuple[str, ...]:
    """Read an allow-list file: one tag per line, with or without brackets.
    Blank lines and lines starting with '#' are ignored."""
    tags = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            tags.append(normalize_tag(line))
    if not tags:
        raise ValueError(f"No tag found in {path}")
    return tuple(tags)
