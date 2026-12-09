# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
"""Minimal ``.env`` file reader (standard library only)."""

from __future__ import annotations

from pathlib import Path

DEFAULT_ENV_FILE = ".env"


def read_env_file(path: str | Path) -> dict[str, str]:
    """Return the variables defined in a ``.env`` file, or an empty dict if
    the file does not exist.

    Supported syntax: one ``KEY=value`` per line, an optional ``export``
    prefix, values optionally wrapped in single or double quotes, blank
    lines and lines starting with '#' ignored. Variables are not expanded.
    """
    path = Path(path)
    if not path.is_file():
        return {}
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if key.startswith("export "):
            key = key[len("export "):].strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        elif " #" in value:
            value = value.split(" #", 1)[0].rstrip()
        if key:
            values[key] = value
    return values
