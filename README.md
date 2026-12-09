# voice-director

Turn any text into expressive speech: an AI **voice director** reads the text, decides which tone each
passage should be spoken in, and marks it with [ElevenLabs audio tags](https://elevenlabs.io/docs/best-practices/prompting/eleven-v3)
(`[excited]`, `[whispers]`, `[sighs]`...). The tagged text is then sent to ElevenLabs, which reads it
with those tones and returns an audio file.

```
"Ah, you're finally here! Listen: wolves are prowling near the farm. Please, help me."
                │
                ▼  voice director (Codex CLI)
"[excited] Ah, you're finally here! [cautiously] Listen: wolves are prowling near the farm. [panicking] Please, help me."
                │
                ▼  ElevenLabs text-to-speech
             speech.mp3
```

- **The wording is never changed.** Each answer from the director is checked: with the tags removed, it must
  match the original text word for word (case and whitespace aside), and it may only use allowed tags.
  Otherwise the director is asked again, with the reasons, up to a set number of attempts.
- **Any language** supported by ElevenLabs. The text is never translated.
- **No dependency** beyond the Python standard library.
- Usable as a **command-line tool** or as a **Python library**.

## Requirements

- Python 3.10 or later.
- [Codex CLI](https://github.com/openai/codex), installed and signed in (`codex` must be on the `PATH`).
  Another model can be plugged in from Python, see [Using another model](#using-another-model).
- An [ElevenLabs](https://elevenlabs.io) API key (see [ElevenLabs API key](#elevenlabs-api-key)) and the ID
  of the voice to use, with a model that supports audio tags (see [Models](#models)).

## Installation

```sh
pip install git+https://github.com/RomainDel59/voice-director.git
```

or, from a clone of this repository:

```sh
pip install .
```

## ElevenLabs API key

Copy `.env.example` to `.env` in the directory you run voice-director from, and fill in your key:

```sh
ELEVENLABS_API_KEY=your-key
```

The key is looked up in this order: the `api_key` argument (Python only), the `ELEVENLABS_API_KEY`
environment variable, then the `.env` file. Use `--env-file` (or `ElevenLabsClient(env_file=...)`) to read
another file. `.env` is listed in `.gitignore`: never commit it.

## Command line

```sh
# Tag the text, then generate the audio file
voice-director speak "Ah, you're finally here! Please, help me." --voice <VOICE_ID> --output speech.mp3

# Read French text from a file
voice-director speak --file text.txt --language fr --voice <VOICE_ID> --output speech.mp3

# Dry run: tag the text, show how many characters would be sent and how many are left
# on the ElevenLabs account, without generating anything
voice-director speak --file text.txt --voice <VOICE_ID> --output speech.mp3 --dry-run

# Only tag the text (printed on stdout)
voice-director direct "Ah, you're finally here! Please, help me." > tagged.txt

# Generate the audio from an already tagged text (the director is not called)
voice-director synthesize --file tagged.txt --voice <VOICE_ID> --output speech.mp3

# List the built-in allowed tags
voice-director tags
```

The text can be given as an argument, with `--file` (UTF-8), or on stdin. Results go to stdout and
progress messages to stderr. Run `voice-director <command> --help` for every option.

| Option | Commands | Description |
|---|---|---|
| `-l`, `--language` | all | ISO 639-1 code of the text (`en`, `fr`, `de`...). Tells the director which language the text is in, and is sent to ElevenLabs as `language_code` to enforce the language (ElevenLabs ignores it for models that do not support it). |
| `--codex-executable` | `speak`, `direct` | Codex CLI executable (default: `codex`). |
| `--codex-model` | `speak`, `direct` | Model used by Codex (default: your Codex configuration). |
| `--max-attempts` | `speak`, `direct` | Maximum calls to the director before giving up (default: 3). |
| `--tags-file` | `speak`, `direct` | File of allowed tags, one per line, replacing the built-in list. |
| `-v`, `--voice` | `speak`, `synthesize` | ElevenLabs voice ID. |
| `-o`, `--output` | `speak`, `synthesize` | Audio file to write. |
| `--model` | `speak`, `synthesize` | ElevenLabs model ID (default: `eleven_v4`). |
| `--output-format` | `speak`, `synthesize` | ElevenLabs output format (default: `mp3_44100_128`). |
| `--stability`, `--similarity-boost`, `--style` | `speak`, `synthesize` | Voice settings; the voice's own settings apply when omitted. |
| `--env-file` | `speak`, `synthesize` | File containing `ELEVENLABS_API_KEY` (default: `.env` in the current directory). |
| `--pronunciation-dictionary ID[:VERSION]` | `speak`, `synthesize` | Pronunciation dictionary of your account (repeatable). |
| `--dry-run` | `speak`, `synthesize` | Do not call ElevenLabs and do not write the file. |

## Python library

```python
from voice_director import speak

result = speak(
    "Ah, vous voilà enfin ! Aidez-moi, je vous en prie.",
    voice_id="<VOICE_ID>",
    language="fr",
    output="speech.mp3",
)
print(result.tagged_text)
```

Each step can also be used on its own:

```python
from voice_director import ElevenLabsClient, PronunciationDictionary, VoiceDirector, VoiceSettings

director = VoiceDirector(max_attempts=3)               # uses Codex CLI by default
tagged = director.direct("Ah, you're finally here!", language="en")

client = ElevenLabsClient()                            # API key from the environment or .env
audio = client.synthesize(
    tagged,
    voice_id="<VOICE_ID>",
    language="en",
    voice_settings=VoiceSettings(stability=0.5, style=0.3),
    pronunciation_dictionaries=[PronunciationDictionary("<DICTIONARY_ID>")],
)
open("speech.mp3", "wb").write(audio)

print(client.get_remaining_characters())
```

Errors derive from `VoiceDirectorError`: `BackendError` (the model could not answer), `TaggingError`
(no valid tagged text after every attempt; the last answer is in `last_answer`) and `ElevenLabsError`.

### Allowed tags

By default the director may only use the audio tags that ElevenLabs gives as examples for Eleven v3 and v4
(`voice-director tags` lists them), sound effects aside. ElevenLabs does not publish an exhaustive list and
notes that many other tags are likely to work. Pass your own list with `VoiceDirector(allowed_tags=[...])`,
or `--tags-file` on the command line.

### Using another model

The director works with any object that has a `complete(prompt: str) -> str` method:

```python
from voice_director import VoiceDirector

class MyBackend:
    def complete(self, prompt: str) -> str:
        return call_my_favourite_llm(prompt)

director = VoiceDirector(backend=MyBackend())
```

`CodexBackend` runs `codex exec` in an empty temporary directory, with a read-only sandbox and without
saving the session, so Codex never sees or modifies your files.

## Models

Audio tags only work with some ElevenLabs models. According to the
[ElevenLabs documentation](https://elevenlabs.io/docs/models) (choose one with `--model` or `model_id`):

| Model ID | Audio tags | Notes |
|---|---|---|
| `eleven_v4` (default) | Yes | Follows audio tags more reliably than earlier models, according to ElevenLabs. |
| `eleven_v3` | Yes | Same tags and prompting techniques as v4. |
| `eleven_v3_conversational`, `eleven_v4_turbo` | Yes | Documented for real-time conversation rather than text-to-speech files. |
| `eleven_multilingual_v2`, `eleven_flash_v2_5`, `eleven_flash_v2` | Not documented | ElevenLabs does not mention audio tags for these models. |

## Costs

ElevenLabs bills text-to-speech by the characters sent, and the tags are part of the text sent. Use `--dry-run` to see how many characters a
text would use before generating it. Each director call uses your Codex usage allowance.

## Development

```sh
python -m unittest discover -s tests
```

The tests mock Codex and the ElevenLabs API: they make no network call and use no credits.

## License

Copyright (C) 2026 RomainDel

This program is free software: you can redistribute it and/or modify it under the terms of the
GNU General Public License version 3, as published by the Free Software Foundation.
See [LICENSE](LICENSE).
