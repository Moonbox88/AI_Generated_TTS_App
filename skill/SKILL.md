---
name: local-text-to-speech
description: Turn text or documents (.txt, .pdf, .docx) into natural-sounding speech audio files on the user's own machine, in 11 languages with 60 voices, with optional translation first. Use when the user asks to narrate, read aloud, voice, or make an audio version / audiobook / voice-over of some text or a document, or to hear a document in another language.
---

# Local Text-to-Speech

Converts text or a document into a WAV (or FLAC) file using the open-source
[AI_Generated_TTS_App](https://github.com/Moonbox88/AI_Generated_TTS_App) CLI.
Synthesis runs locally with Kokoro-82M and Piper. No API key or account is
needed.

## What this skill does over the network

Tell the user about these before the first run, and never turn on translation
for text they have marked as confidential:

1. **Install:** clones the app from GitHub and installs Python packages from
   PyPI (including PyTorch, roughly 1–2 GB).
2. **First use of a voice:** downloads model files from Hugging Face (about
   300 MB for Kokoro, about 60 MB per Polish/Romanian voice). They are cached
   for later runs.
3. **Only with `--translate` / `--from`:** sends **the full input text** to
   Google Translate (MyMemory as a fallback) through their free public
   endpoints.

Nothing else leaves the machine. The skill never needs credentials, and you
must not ask the user for any.

## One-time setup

Check whether `$TTS_HOME` (default `~/.local/share/local-tts`) already holds a
working install (`$TTS_HOME/.venv/bin/python $TTS_HOME/main.py --list-langs`
succeeds). If it does, skip setup.

Otherwise, ask the user before installing anything, then:

1. **System packages** (needs the user's sudo; ask them to run it, don't run
   sudo yourself):
   - Debian/Ubuntu: `sudo apt install espeak-ng libportaudio2`
   - Fedora: `sudo dnf install espeak-ng portaudio`
   - macOS: `brew install espeak-ng portaudio`
   - Windows: no extra packages needed.
2. **Python 3.10–3.12** is required: Kokoro and misaki do not install on
   3.13+. Recent distributions (e.g. Ubuntu 26.04) ship only newer Pythons.
   If `python3.12`/`python3.11`/`python3.10` are all missing, ask the user
   whether to fetch a standalone 3.12 with [uv](https://docs.astral.sh/uv/)
   (`uv python install 3.12`, no sudo needed), then use
   `uv venv --python 3.12 "$TTS_HOME/.venv"` and `uv pip install` below.
3. **App:**
   ```bash
   TTS_HOME="${TTS_HOME:-$HOME/.local/share/local-tts}"
   git clone --depth 1 --branch v1.0.0 https://github.com/Moonbox88/AI_Generated_TTS_App.git "$TTS_HOME"
   python3.12 -m venv "$TTS_HOME/.venv"        # or python3.11 / python3.10
   "$TTS_HOME/.venv/bin/pip" install -r "$TTS_HOME/requirements.txt"
   ```
   On Windows use `.venv\Scripts\python.exe` and `.venv\Scripts\pip.exe`.
4. Verify with `"$TTS_HOME/.venv/bin/python" "$TTS_HOME/main.py" --list-voices`.

Below, `TTS` means `"$TTS_HOME/.venv/bin/python" "$TTS_HOME/main.py"`.

## Producing audio

**Default to writing a file with `--no-play`.** Agents often run without
speakers, and a file is what the user can keep. Play aloud only if the user
asks and is at the machine.

| Request | Command |
|---|---|
| Narrate a document | `TTS -f report.pdf -o report.wav --no-play` |
| Speak a short text | `TTS -t "Welcome to the course." -o intro.wav --no-play` |
| Long text from the conversation | write it to a temp `.txt` and use `-f`, or pipe it with `--stdin` |
| Choose a voice | add `-v bm_george` (British male). Run `--list-voices` for the options |
| Slower or faster | add `-s 0.9` (range 0.5–2.0) |
| English text, spoken in French | `TTS -f notes.txt -l f --translate -o notes_fr.wav --no-play` |
| Polish document, spoken in English | `TTS -f doc.pdf --from pl -l a -o doc_en.wav --no-play` |
| Unknown input language | `--from auto` (works with Google only, no fallback) |
| FLAC instead of WAV | use an `.flac` output name |

Language codes for `-l` / `--from`: `a` American English, `b` British English,
`j` Japanese, `z` Mandarin, `e` Spanish, `f` French, `h` Hindi, `i` Italian,
`p` Brazilian Portuguese, `pl` Polish, `ro` Romanian. If you give `-v` without
`-l`, the voice's own language is used.

When translating, the translated text is also saved as
`<output>.translated.txt`. Mention it to the user, since it is useful for
checking the translation.

## Rules

- **Never overwrite the user's files.** Pick an output name that doesn't exist
  yet. The CLI also refuses to write over its own input file.
- **Expect a slow first run.** It includes the model download. Let the user
  know rather than assuming the tool is stuck. After that, synthesis runs
  much faster than real time on a normal CPU.
- **Long documents:** a 50-page PDF can produce an hour or more of audio
  (about 3 MB per minute as WAV). Confirm with the user first for very long
  inputs, and suggest FLAC to save space.
- **Scanned PDFs** contain no text layer, so the CLI reports "no text to
  speak". Say the PDF needs OCR first; don't invent the content.
- After success, report the output path, the voice used and roughly how long
  the audio is.

## Troubleshooting

| Symptom | Meaning / fix |
|---|---|
| `All translation backends failed` | Rate-limited or blocked network. Wait and retry, give an explicit `--from` so the MyMemory fallback can be used, or skip translation |
| `PortAudioError` / no output device | Use `--no-play -o file.wav` |
| `espeak` / phonemizer errors | `espeak-ng` system package is missing (setup step 1) |
| `Unsupported file type` | Only `.txt`, `.pdf`, `.docx` are accepted. Convert other formats to text first |
| `'utf-8' codec can't decode` on a `.txt` | The file isn't UTF-8. Re-save it as UTF-8 |

## Licences

The app is MIT-licensed, but it depends on GPL-3.0 (piper-tts, espeak-ng) and
AGPL-3.0 (PyMuPDF) components, and each Piper voice has its own licence. If
the user plans to redistribute the generated tool or bundle it in a product,
point this out. Using the generated audio is generally unaffected.
