"""Windows-specific failure modes, reproduced on any OS. Fast and offline.

- Pipes on Windows default to the ANSI code page (cp1252); PYTHONIOENCODING
  recreates that here.
- A windowed (console=False) exe starts with sys.stdout/stderr = None.
- Windows editors save .txt as UTF-8 with BOM, UTF-16 or cp1252.
"""

import codecs
import os
import pathlib
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from parsers import decode_text, extract_text  # noqa: E402

try:
    import tkinter  # noqa: F401
    HAVE_TK = True
except ImportError:
    HAVE_TK = False


def run_python(script: str, stdin: bytes = b"") -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONIOENCODING="cp1252")
    env.pop("PYTHONUTF8", None)
    return subprocess.run([sys.executable, "-c", script], input=stdin,
                          capture_output=True, env=env, cwd=ROOT, timeout=60)


class PipedCliEncodingTests(unittest.TestCase):
    def test_translated_output_prints_under_cp1252_pipe(self):
        # The real CLI path for `--translate`, with translation and
        # synthesis stubbed out. Before the fix the "→" banner raised
        # UnicodeEncodeError.
        script = textwrap.dedent("""
            import sys
            import main
            def fake_translate(text, lang, source="a"):
                yield "こんにちは、世界。"
            class Done:
                def wait(self):
                    pass
            def fake_speak(segments, **kwargs):
                list(segments)
                return Done()
            main.iter_translate = fake_translate
            main.speak = fake_speak
            sys.argv = ["tts", "-t", "Hello", "-l", "j", "--translate"]
            main.main()
        """)
        result = run_python(script)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        out = result.stdout.decode("utf-8")
        self.assertIn("→", out)
        self.assertIn("こんにちは、世界。", out)

    def test_piped_stdin_is_read_as_utf8(self):
        script = textwrap.dedent("""
            import sys
            import main
            captured = {}
            class Done:
                def wait(self):
                    pass
            def fake_speak(segments, **kwargs):
                captured["text"] = "".join(segments)
                return Done()
            main.speak = fake_speak
            sys.argv = ["tts", "--stdin", "-l", "pl"]
            main.main()
            print(ascii(captured["text"]))
        """)
        result = run_python(script, stdin="Dzień dobry".encode("utf-8"))
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertIn(ascii("Dzień dobry"), result.stdout.decode("utf-8"))


class TxtEncodingTests(unittest.TestCase):
    def test_decodes_windows_encodings(self):
        cases = {
            "utf-8": "Café ünd 日本".encode("utf-8"),
            "utf-8 BOM": codecs.BOM_UTF8 + "Café.".encode("utf-8"),
            "utf-16 (Notepad 'Unicode')": "Café 日本.".encode("utf-16"),
            "utf-16-be": codecs.BOM_UTF16_BE + "Café.".encode("utf-16-be"),
            "cp1252 (ANSI)": "Café – “quoted”.".encode("cp1252"),
        }
        expected = {
            "utf-8": "Café ünd 日本",
            "utf-8 BOM": "Café.",
            "utf-16 (Notepad 'Unicode')": "Café 日本.",
            "utf-16-be": "Café.",
            "cp1252 (ANSI)": "Café – “quoted”.",
        }
        for name, data in cases.items():
            with self.subTest(name):
                self.assertEqual(decode_text(data), expected[name])

    def test_undecodable_bytes_still_load(self):
        # 0x81 is undefined in cp1252 and invalid UTF-8.
        self.assertEqual(decode_text(b"ab\x81c"), "ab\x81c")

    def test_bom_is_not_spoken(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "bom.txt"
            path.write_bytes(codecs.BOM_UTF8 + b"Hello.")
            self.assertEqual(extract_text(str(path), use_cache=False), "Hello.")


@unittest.skipUnless(HAVE_TK, "tkinter not installed")
class WindowedStreamsTests(unittest.TestCase):
    def test_missing_streams_go_to_a_log_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = textwrap.dedent(f"""
                import sys
                sys.stdout = sys.stderr = None   # as in a console=False exe
                import pathlib, gui
                log = gui.ensure_std_streams(pathlib.Path({tmp!r}))
                try:
                    from tqdm import tqdm         # HF download progress bar
                except ImportError:
                    tqdm = iter
                for _ in tqdm(range(3)):
                    pass
                print("hello from a windowed app")
                sys.stdout.flush()
                sys.exit(0 if log is not None else 4)
            """)
            result = run_python(script)
            self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
            log = (pathlib.Path(tmp) / "TextToSpeech.log").read_text(encoding="utf-8")
            self.assertIn("hello from a windowed app", log)

    def test_console_streams_are_left_alone(self):
        import gui
        before = (sys.stdout, sys.stderr)
        self.assertIsNone(gui.ensure_std_streams(pathlib.Path(tempfile.gettempdir())))
        self.assertEqual((sys.stdout, sys.stderr), before)


if __name__ == "__main__":
    unittest.main()
