"""Tests for CLI argument validation. Fast and offline."""

import contextlib
import io
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import main  # noqa: E402


class SpeedVolumeValidationTests(unittest.TestCase):
    def parse(self, *extra):
        return main.build_parser().parse_args(["-t", "hi", *extra])

    def assert_rejected(self, *extra, message):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as ctx:
            self.parse(*extra)
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn(message, stderr.getvalue())

    def test_defaults(self):
        args = self.parse()
        self.assertEqual((args.speed, args.volume), (1.0, 1.0))

    def test_bounds_are_inclusive(self):
        args = self.parse("-s", "0.5", "--volume", "0")
        self.assertEqual((args.speed, args.volume), (0.5, 0.0))
        args = self.parse("-s", "2", "--volume", "1")
        self.assertEqual((args.speed, args.volume), (2.0, 1.0))

    def test_out_of_range(self):
        for bad in ("0", "-1", "0.49", "2.01"):
            with self.subTest(speed=bad):
                self.assert_rejected("-s", bad, message="speed must be between")
        for bad in ("-0.1", "1.5"):
            with self.subTest(volume=bad):
                self.assert_rejected("--volume", bad, message="volume must be between")

    def test_non_numbers(self):
        self.assert_rejected("-s", "fast", message="speed must be a number")
        for bad in ("nan", "inf"):
            with self.subTest(speed=bad):
                self.assert_rejected("-s", bad, message="speed must be between")


class OutputOverwriteTests(unittest.TestCase):
    """The CLI must refuse to write over the document it is reading."""

    def run_main(self, *argv):
        stderr = io.StringIO()
        with mock.patch.object(sys, "argv", ["tts", *argv]), \
                mock.patch.object(main, "speak") as speak, \
                contextlib.redirect_stderr(stderr), \
                self.assertRaises(SystemExit) as ctx:
            main.main()
        speak.assert_not_called()  # rejected before any synthesis
        return ctx.exception.code, stderr.getvalue()

    def test_output_is_input(self):
        with tempfile.TemporaryDirectory() as d:
            doc = pathlib.Path(d) / "doc.txt"
            doc.write_text("Hello.", encoding="utf-8")
            code, err = self.run_main("-f", str(doc), "-o", str(doc), "--no-play")
            self.assertEqual(code, 1)
            self.assertIn("overwrite the input file", err)
            self.assertEqual(doc.read_text(encoding="utf-8"), "Hello.")

    def test_transcript_would_be_input(self):
        with tempfile.TemporaryDirectory() as d:
            doc = pathlib.Path(d) / "doc.translated.txt"
            doc.write_text("Hello.", encoding="utf-8")
            out = pathlib.Path(d) / "doc.wav"
            code, err = self.run_main("-f", str(doc), "-o", str(out), "--no-play")
            self.assertEqual(code, 1)
            self.assertIn("overwrite the input file", err)


if __name__ == "__main__":
    unittest.main()
