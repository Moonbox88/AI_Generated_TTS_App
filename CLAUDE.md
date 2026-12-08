# CLAUDE.md

Desktop + CLI text-to-speech app (Kokoro-82M and Piper, local synthesis). It will
be listed on agensi.io as an agent skill (`skill/SKILL.md`) that drives the CLI.
Releases are git tags; the skill clones the `v1.0.0` tag.

## Rules

- **Git identity:** commit as `35227658+Moonbox88@users.noreply.github.com`.
  On a new machine, run `git config user.email 35227658+Moonbox88@users.noreply.github.com`
  in this repo before committing. Never commit with a personal email.
- **Python 3.10–3.12 only.** Kokoro and misaki do not install on 3.13+.
- **Never let the app install packages at runtime.** misaki `pip install`s spaCy's
  `en_core_web_sm` if it is missing. It is pinned in `requirements.txt`; keep it there.
- **Pins:** `requirements.txt` is exact and tested together. Change a pin only with
  a full test run, and say which versions changed in the commit message.
- **Don't run `create_icon.py`** as part of a build: the icons already exist and it
  rewrites tracked files. (`build_linux.sh` / `build_windows.bat` run it; skip that step.)

## Setup and tests

```bash
python -m venv .venv            # must be 3.10-3.12
pip install -r requirements.txt -r requirements-ja.txt pytest
python -m pytest -q tests       # 51 tests, ~2 min after models are cached
TTS_SKIP_SYNTH=1 python -m pytest -q tests   # fast, skips real-model tests
```

The first synthesis downloads ~300 MB (Kokoro) and ~60 MB per Piper voice.

## Building and the selftest

```bash
python -m pip install pyinstaller
python -m PyInstaller --noconfirm tts_app.spec
dist/TextToSpeech --selftest report.txt     # one phrase per language
```

Expected: `PASS` for all 11 languages and `0 failure(s)`. A frozen build fails
when a package's data files aren't bundled. Fix that in `tts_app.spec`
(`collect_data_files` / `collect_all`), never in app code.

## Pitfalls already hit (check these first)

- **espeak-ng path limit:** espeak-ng ignores a data path longer than ~160 characters
  and falls back to a non-existent build-server path. The symptom is
  `Error processing file '/home/runner/work/espeakng-loader/.../phontab'`. Keep the
  venv and the frozen app's temp dir on short paths.
- **Hidden thread errors:** synthesis errors are raised on a producer thread and
  surface via `Playback.wait()` / `.error`. A loop polling `sample_rate` with no
  timeout hangs forever; use `wait_for_audio()` in `tests/test_cancellation.py`.
- **`SystemExit` from dependencies:** spaCy calls `sys.exit()` on a failed download.
  Catch `(Exception, SystemExit)` where a single failure must not end the run.
- **Windowed exe has no stdout/stderr:** with `console=False`, `sys.stdout`/`sys.stderr`
  are `None`, and kokoro's loguru sink and HF download progress bars crash on them.
  `hooks/rthook_stdio.py` points them at the null device; keep it in the spec.
- **Stray MSVCP140.dll on PATH (Windows):** PyInstaller bundles the first
  `msvcp140.dll` it finds on PATH. An old one (e.g. in a JDK's `bin`) makes the exe
  crash at start with 0xC0000005 in MSVCP140. Remove such dirs from PATH and build with `--clean`.
- **Onefile temp space:** the executable unpacks its whole bundle into `TMPDIR`/`TEMP` on every
  start. A small or quota-limited temp dir makes it fail.

## Windows test plan

Run these in order on Windows and report the results. The Linux baseline
(2026-11-28) is: 51/51 tests pass, and the selftest passes 11/11.

1. **Python:** run `py -0p` to list installs. If there is no 3.10–3.12, install
   3.12 from python.org (it includes Tkinter) or use `uv python install 3.12`.
   Create the venv with `py -3.12 -m venv .venv` and activate it with
   `.venv\Scripts\activate`.
2. **Short path:** if the repo sits under a deep or OneDrive-synced folder
   (e.g. `C:\Users\<name>\OneDrive\Desktop\...`), clone it to `C:\dev\tts` instead,
   because of the espeak-ng path limit.
3. **Install:** `pip install -r requirements.txt`. PyPI's Windows torch wheel is
   normally CPU-only, which is fine.
   - `requirements-ja.txt` (pyopenjtalk) needs Visual Studio Build Tools with
     "Desktop development with C++". Try it. If it can't build, continue without it
     and expect the Japanese (`j`) tests and selftest line to fail. Record that; it
     is not a regression.
4. **Tests:** `python -m pytest -q tests` should give 51 passed. Audio tests use
   `play=False`, so no speakers are needed.
5. **CLI smoke test:**
   `python main.py -t "Hello from Windows." -o out.wav --no-play` should write a
   playable `out.wav`.
6. **Build:** `python -m pip install pyinstaller`, then
   `python -m PyInstaller --noconfirm tts_app.spec`. (Skip `create_icon.py`.)
7. **Selftest:** the exe is a windowed app (`console=False`), so it prints nothing,
   and PowerShell does not wait for it. Run:
   ```powershell
   $p = Start-Process dist\TextToSpeech.exe -ArgumentList '--selftest', "$PWD\report.txt" -Wait -PassThru
   $p.ExitCode; Get-Content report.txt
   ```
   Expect exit code 0 and 11 `PASS` lines (10 without pyopenjtalk).
8. **GUI check (manual, needs the user):** launch `dist\TextToSpeech.exe`, Speak
   a sentence, then Pause, Stop and Save. Confirm a translated save writes
   `<name>.translated.txt` and leaves `<name>.txt` untouched.
9. **Antivirus:** if Windows Defender quarantines the exe, report it. The spec
   has `upx=True`, which commonly triggers false positives; set `upx=False` and
   rebuild.

Report the pass/fail counts, any tracebacks, the exe's size and how long the first
start takes. Fix bundling problems in `tts_app.spec`, rerun the selftest, and
commit only when it passes.
