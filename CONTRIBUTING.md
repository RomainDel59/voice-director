# Contributing to voice-director

Thank you for improving voice-director.

## Ground rules

- Keep repository content, code, comments, messages, and documentation in English.
- Keep the project generic: it tags any text and turns it into speech. Nothing tied to a particular use case, such
  as characters, games or domains, belongs in the code, the prompts or the default settings.
- Never let a change alter the wording of the user's text. The director only inserts tags, and every answer is
  checked against the original text before it can reach ElevenLabs; keep that check in place.
- Use only the Python standard library at runtime, and keep Python 3.10 as the minimum version.
- Keep the library usable on its own: everything the command line does must also be possible from Python.
- Tests never call Codex, ElevenLabs or any other network service, and never use credits: mock them.
- Never commit API keys or a `.env` file. Only `.env.example` is versioned.
- When you change the default tag list or the default model, cite the ElevenLabs documentation that supports
  the change.
- Add tests for behavior changes, and update `README.md` in the same pull request as any change users would notice.

## Development setup

Create a virtual environment and install the project in editable mode:

```sh
python -m venv .venv
. .venv/bin/activate        # on Windows: .venv\Scripts\activate
pip install -e .
```

To try the full pipeline, install and sign in to [Codex CLI](https://github.com/openai/codex), then copy
`.env.example` to `.env` and fill in your ElevenLabs API key. Use `--dry-run` to check a change without
spending ElevenLabs credits.

## Checks

Run before opening a pull request:

```sh
python -m unittest discover -s tests
```

Keep changes focused, and explain in the pull request any change to the command-line options or to the public
Python API (everything exported by `voice_director/__init__.py`).

## Adding a language model backend

A backend is any class with a `complete(prompt: str) -> str` method that returns the model's answer as plain
text (see `Backend` in `src/voice_director/backends.py`). The director builds the prompt, checks the answer and
asks again when needed, so a backend only has to send the prompt and return the answer. Raise `BackendError`
when the model cannot answer.

A new backend must not read or write the user's files, and must not need any third-party package at runtime:
call the model through its command-line tool or its HTTP API with the standard library.
