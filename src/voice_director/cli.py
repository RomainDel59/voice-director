# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 RomainDel
"""Command-line interface.

Results (tagged text, tag list) go to stdout; progress and reports go to
stderr, so the output can be piped.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .backends import CodexBackend
from .director import VoiceDirector
from .elevenlabs import (
    DEFAULT_MODEL, DEFAULT_OUTPUT_FORMAT, ElevenLabsClient, PronunciationDictionary, VoiceSettings,
)
from .env import DEFAULT_ENV_FILE
from .errors import ElevenLabsError, TaggingError, VoiceDirectorError
from .tags import DEFAULT_TAGS, load_tags_file


def _info(message: str = "") -> None:
    print(message, file=sys.stderr)


def _read_text(args: argparse.Namespace) -> str:
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8-sig")
    elif args.text is not None and args.text != "-":
        text = args.text
    elif args.text == "-" or not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        raise VoiceDirectorError("No text given: pass it as an argument, with --file, or on stdin")
    if not text.strip():
        raise VoiceDirectorError("The text is empty")
    return text.strip()


def _pronunciation_dictionary(value: str) -> PronunciationDictionary:
    dictionary_id, _, version_id = value.partition(":")
    if not dictionary_id:
        raise argparse.ArgumentTypeError("expected DICTIONARY_ID or DICTIONARY_ID:VERSION_ID")
    return PronunciationDictionary(dictionary_id, version_id or None)


def _build_director(args: argparse.Namespace) -> VoiceDirector:
    backend = CodexBackend(executable=args.codex_executable, model=args.codex_model)
    tags = load_tags_file(args.tags_file) if args.tags_file else DEFAULT_TAGS
    return VoiceDirector(backend=backend, allowed_tags=tags, max_attempts=args.max_attempts)


def _cmd_tags(args: argparse.Namespace) -> int:
    for tag in DEFAULT_TAGS:
        print(f"[{tag}]")
    return 0


def _cmd_direct(args: argparse.Namespace) -> int:
    text = _read_text(args)
    _info("Asking the voice director for audio tags...")
    print(_build_director(args).direct(text, language=args.language))
    return 0


def _synthesize_or_report(args: argparse.Namespace, tagged: str) -> int:
    client = ElevenLabsClient(env_file=args.env_file)
    output = Path(args.output)
    if args.dry_run:
        _info(f"Dry run: ElevenLabs is not called and {output} is not written.")
        _info(f"Characters that would be sent: {len(tagged)}")
        try:
            _info(f"Characters left on the ElevenLabs account: {client.get_remaining_characters()}")
        except ElevenLabsError as e:
            _info(f"Characters left on the ElevenLabs account: unknown ({e})")
        return 0
    settings = VoiceSettings(stability=args.stability, similarity_boost=args.similarity_boost,
                             style=args.style)
    _info(f"Generating speech with ElevenLabs ({len(tagged)} characters)...")
    audio = client.synthesize(
        tagged, args.voice, model_id=args.model, language=args.language,
        output_format=args.output_format, voice_settings=settings,
        pronunciation_dictionaries=args.pronunciation_dictionary,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(audio)
    _info(f"Written: {output}")
    return 0


def _cmd_speak(args: argparse.Namespace) -> int:
    text = _read_text(args)
    _info("Asking the voice director for audio tags...")
    tagged = _build_director(args).direct(text, language=args.language)
    _info("Tagged text:")
    _info(tagged)
    _info()
    return _synthesize_or_report(args, tagged)


def _cmd_synthesize(args: argparse.Namespace) -> int:
    return _synthesize_or_report(args, _read_text(args))


def _build_parser() -> argparse.ArgumentParser:
    text_options = argparse.ArgumentParser(add_help=False)
    text_options.add_argument("text", nargs="?",
                              help="text to process; '-' or nothing reads it from stdin")
    text_options.add_argument("-f", "--file", help="read the text from this UTF-8 file")
    text_options.add_argument("-l", "--language",
                              help="ISO 639-1 language code of the text (e.g. en, fr); "
                                   "also sent to ElevenLabs as language_code")

    director_options = argparse.ArgumentParser(add_help=False)
    group = director_options.add_argument_group("voice director")
    group.add_argument("--codex-executable", default="codex",
                       help="Codex CLI executable (default: codex)")
    group.add_argument("--codex-model", help="model used by Codex (default: Codex configuration)")
    group.add_argument("--max-attempts", type=int, default=3,
                       help="maximum Codex calls before giving up (default: 3)")
    group.add_argument("--tags-file",
                       help="file listing the allowed tags, one per line (default: built-in list)")

    tts_options = argparse.ArgumentParser(add_help=False)
    group = tts_options.add_argument_group(
        "ElevenLabs (API key: ELEVENLABS_API_KEY environment variable, else the .env file)")
    group.add_argument("-v", "--voice", required=True, help="ElevenLabs voice ID")
    group.add_argument("-o", "--output", required=True, help="audio file to write")
    group.add_argument("--model", default=DEFAULT_MODEL, help=f"model ID (default: {DEFAULT_MODEL})")
    group.add_argument("--output-format", default=DEFAULT_OUTPUT_FORMAT,
                       help=f"audio format (default: {DEFAULT_OUTPUT_FORMAT})")
    group.add_argument("--stability", type=float, help="voice stability")
    group.add_argument("--similarity-boost", type=float, help="voice similarity boost")
    group.add_argument("--style", type=float, help="voice style exaggeration")
    group.add_argument("--pronunciation-dictionary", type=_pronunciation_dictionary,
                       action="append", default=[], metavar="ID[:VERSION]",
                       help="pronunciation dictionary to apply (repeatable)")
    group.add_argument("--env-file", default=DEFAULT_ENV_FILE,
                       help=f"file containing ELEVENLABS_API_KEY (default: {DEFAULT_ENV_FILE} "
                            "in the current directory)")
    group.add_argument("--dry-run", action="store_true",
                       help="do not call ElevenLabs: show the characters that would be sent "
                            "and those left on the account")

    parser = argparse.ArgumentParser(
        prog="voice-director",
        description="Let an AI voice director add audio tags to a text, "
                    "then turn it into speech with ElevenLabs.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    commands.add_parser(
        "speak", parents=[text_options, director_options, tts_options],
        help="tag the text, then generate the audio file",
        description="Tag the text with the voice director, then generate the audio with ElevenLabs.",
    ).set_defaults(func=_cmd_speak)
    commands.add_parser(
        "direct", parents=[text_options, director_options],
        help="only tag the text and print it",
        description="Tag the text with the voice director and print the result on stdout.",
    ).set_defaults(func=_cmd_direct)
    commands.add_parser(
        "synthesize", parents=[text_options, tts_options],
        help="generate the audio file from an already tagged text",
        description="Generate the audio with ElevenLabs from a text that is already tagged.",
    ).set_defaults(func=_cmd_synthesize)
    commands.add_parser(
        "tags", help="list the built-in allowed tags",
        description="Print the built-in list of allowed audio tags.",
    ).set_defaults(func=_cmd_tags)
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = _build_parser().parse_args(argv)
    if getattr(args, "max_attempts", 1) < 1:
        _info("error: --max-attempts must be at least 1")
        return 2
    try:
        return args.func(args)
    except TaggingError as e:
        _info(f"error: {e}")
        _info("Last answer:")
        _info(e.last_answer)
        return 1
    except (VoiceDirectorError, OSError, ValueError) as e:
        _info(f"error: {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
