# AI Generated TTS App

A text-to-speech desktop app and CLI. Speech is synthesised **on your machine** by [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) and [Piper](https://github.com/OHF-Voice/piper1-gpl); no account or API key is needed.

## Features

- 60 voices across 11 languages (Kokoro for 9, Piper for Polish and Romanian)
- Read text directly, or load `.txt`, `.pdf`, or `.docx` files
- Optionally translate the input from any supported language (or auto-detect) before speaking
- Play, pause, resume, and stop playback
- Adjustable speed (0.5x – 2.0x) and volume
- Save audio as `.wav` (plus the translated text as `<name>.translated.txt` when translating)
- Command-line interface included

## Privacy and network use

Speech synthesis itself runs entirely offline once the models are on disk. The app goes online only in these cases:

| When | What is sent / fetched | Where |
|---|---|---|
| First use of a Kokoro voice | Downloads the model and voice files (~300 MB, cached) | Hugging Face (`hexgrad/Kokoro-82M`) |
| First use of a Polish/Romanian voice | Downloads that voice (~60 MB each, cached) | Hugging Face (`rhasspy/piper-voices`) |
| **Translation is switched on** | **The full input text** is sent for translation | Google Translate, falling back to MyMemory |

If your text is confidential, leave translation off. Translation uses the services' free public endpoints via [deep-translator](https://github.com/nidhaloff/deep-translator), not official paid APIs: it is rate-limited, may be blocked on some networks, and is subject to those services' terms. It is not suitable for high-volume or commercial use.

No other data is collected or sent. The only file the app keeps is your theme preference (`~/.config/text-to-speech/settings.json` on Linux, `%APPDATA%\TextToSpeech` on Windows).

## Requirements

- Python 3.10–3.12 (Kokoro does not support 3.13+). If your system only has a newer
  Python, e.g. Ubuntu 26.04, get one with [uv](https://docs.astral.sh/uv/):
  `uv python install 3.12 && uv venv --python 3.12 .venv`
- Linux: `espeak-ng`, `libportaudio2`

```bash
sudo apt install espeak-ng libportaudio2 python3-tk
```

## Installation

```bash
git clone https://github.com/Moonbox88/AI_Generated_TTS_App.git
cd AI_Generated_TTS_App
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Versions are pinned exactly and tested together; this includes spaCy's English model,
so nothing is installed at runtime.

## Usage

### GUI
```bash
python3 gui.py
```

### CLI
```bash
python3 main.py -t "Hello, world!"
python3 main.py -f document.pdf
python3 main.py -f document.docx -v am_michael -o out.wav
python3 main.py -t "Hello" -l f -v ff_siwis --translate
python3 main.py -f doc.pdf --from pl -o doc.wav --no-play   # Polish document, read in English
python3 main.py --stdin
python3 main.py --list-voices
python3 main.py --list-langs
```

Saving never overwrites the input document: the CLI refuses an `-o` path that is the file being read, and translated text is written to `<name>.translated.txt` rather than `<name>.txt`.

## Building an Executable

Generate the icon first, then build:

```bash
pip install pyinstaller
python3 create_icon.py

# Linux
bash build_linux.sh

# Windows
build_windows.bat
```

The executable will be in `dist/`. Models are not bundled; they download on first run as described above.

## Voices

Kokoro: American English, British English, Japanese, Mandarin Chinese, Spanish, French, Hindi, Italian, and Brazilian Portuguese. Piper: Polish and Romanian.

Run `python3 main.py --list-voices` to see all voice IDs.

## Licence

This project's own code is MIT-licensed (see `LICENSE`). Its dependencies carry their own licences, which apply when you redistribute them, including in a bundled executable:

- Kokoro-82M: Apache 2.0
- piper-tts and espeak-ng: GPL-3.0
- PyMuPDF (PDF reading): AGPL-3.0, or a commercial licence from Artifex
- Individual Piper voices: see each voice's model card on Hugging Face

Check these before distributing a build or using it commercially.
