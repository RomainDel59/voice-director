# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
"""Prompts sent to the language model backend."""

from __future__ import annotations

from collections.abc import Iterable

PROMPT_TEMPLATE = """\
You are a voice director preparing a text to be read aloud by a voice actor.

Your task: split the text into segments wherever the tone changes, and for each segment infer the most plausible \
tone or emotion for a vocal performance, based only on what the text itself suggests.

Only change the tone when the text clearly justifies it. The result must sound like a natural, fluent performance, \
not like a series of mechanical switches.

Rewrite the text by inserting a tag in square brackets at the start of each segment, in the form [tag]. You must \
choose exclusively from the following allowed tags and never invent any other:

{tags}

Always put a space before and after each tag.

{language_rule} Do not translate, rephrase or correct it: every word must be kept exactly as it is, and nothing may be \
added or removed. The only change allowed is inserting tags.

Return only the rewritten text with the tags inserted, without any comment, introduction or formatting.

Text to process:
{text}"""

RETRY_TEMPLATE = """\
{prompt}

---

Your previous answer was rejected for the following reason(s):
{problems}

Here is your previous, incorrect answer:

{previous}

Start again from the original text below, keeping every word exactly as it is and using only the allowed tags:

{text}"""


def build_prompt(text: str, allowed_tags: Iterable[str], language: str | None = None) -> str:
    """Build the tagging prompt. ``language`` is an ISO 639 code such as
    'en' or 'fr'; it only tells the model which language the text is in."""
    if language:
        language_rule = f"The text is written in the language whose ISO 639 code is \"{language}\"."
    else:
        language_rule = "Keep the text in its original language."
    return PROMPT_TEMPLATE.format(
        tags=", ".join(f"[{t}]" for t in allowed_tags),
        language_rule=language_rule,
        text=text,
    )


def build_retry_prompt(prompt: str, text: str, previous: str, problems: Iterable[str]) -> str:
    """Build the follow-up prompt sent after a rejected answer."""
    return RETRY_TEMPLATE.format(
        prompt=prompt,
        problems="\n".join(f"- {p}" for p in problems),
        previous=previous,
        text=text,
    )
