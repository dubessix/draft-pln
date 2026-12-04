"""Cycles 3 & 4 — speech feel + the real machine.

Cycle 3: the reply becomes sound sentence by sentence (same pipeline, same
voice, same events — only timing changes); the listening language is an
explicit owner preference with an allowlisted code set.
Cycle 4: doctor's audio section, XFCE push-to-talk bind/unbind/status, and the
owner acceptance checklist are honest probes — a missing tool is a fact.
"""

from __future__ import annotations

import unittest
from unittest.mock import patch

from click.testing import CliRunner

from backend.app.cli import (
    PUSHTOTALK_PROPERTY,
    _audio_report,
    _pushtotalk_url,
    _run_quiet,
    main,
)
from backend.app.core.voice_preferences import (
    ALLOWED_RECOGNITION_LANGUAGES,
    get_recognition_language,
    set_recognition_language,
)
from backend.app.memory.persistent_memory import PersistentMemory

_LANGUAGE_KEY = "voice_recognition_language.v1"


# ---------------------------------------------------------------------------
# Cycle 3 — listening language preference
# ---------------------------------------------------------------------------
class TestRecognitionLanguage(unittest.TestCase):
    def setUp(self):
        PersistentMemory().delete(_LANGUAGE_KEY)
        self.addCleanup(PersistentMemory().delete, _LANGUAGE_KEY)

    def test_default_is_en_in(self):
        self.assertEqual(get_recognition_language(), "en-IN")

    def test_set_then_get_round_trip(self):
        self.assertEqual(set_recognition_language("en-GB"), "en-GB")
        self.assertEqual(get_recognition_language(), "en-GB")

    def test_invalid_language_is_rejected(self):
        with self.assertRaises(ValueError):
            set_recognition_language("klingon-XX")
        self.assertEqual(get_recognition_language(), "en-IN")  # unchanged

    def test_allowlist_is_explicit(self):
        self.assertEqual(ALLOWED_RECOGNITION_LANGUAGES, ("en-IN", "en-GB", "en-US", "hi-IN"))


# ---------------------------------------------------------------------------
# Cycle 4 — audio report (honest probes)
# ---------------------------------------------------------------------------
class TestAudioReport(unittest.TestCase):
    def test_everything_missing_is_reported_not_crashed(self):
        with patch("backend.app.cli.shutil.which", return_value=None):
            report = _audio_report()
        lines = [line for _level, line in report]
        self.assertTrue(any("Microphone" in line and "no capture device" in line for line in lines))
        self.assertTrue(any("pactl" in line for line in lines))
        self.assertTrue(any("push-to-talk not checked" in line for line in lines))
        self.assertTrue(any("inside the app" in line for line in lines))
        self.assertTrue(all(level in {"ok", "warn"} for level, _line in report))

    def test_real_tools_produce_ok_lines(self):
        def fake_run(args, timeout=5.0):
            if args[0] == "arecord":
                return True, "**** List of CAPTURE Hardware Devices **** card 1: USB [Logitech USB]\n  1 capture device"
            if args[0] == "pactl" and args[1] == "info":
                return True, "Default Sink: alsa_output.pci-speaker\nDefault Source: alsa_input.mic"
            if args[0] == "xfconf-query":
                return True, "xdg-open \"http://127.0.0.1:5173/?listen=1\""
            return False, f"{args[0]} not installed"

        with patch("backend.app.cli._run_quiet", side_effect=fake_run):
            report = _audio_report()
        lines = [line for _level, line in report]
        self.assertTrue(any("visible to ALSA" in line for line in lines))
        self.assertTrue(any("default sink: alsa_output.pci-speaker" in line for line in lines))
        self.assertTrue(any("Push-to-talk binding: set" in line for line in lines))
        self.assertTrue(all(level == "ok" for level, _line in report))


class TestPushToTalk(unittest.TestCase):
    def test_url_uses_configured_frontend_port(self):
        with patch("backend.app.cli.load_yaml_config",
                   return_value={"server": {"frontend_port": 5173}}):
            self.assertEqual(_pushtotalk_url(), "http://127.0.0.1:5173/?listen=1")

    def test_property_path_is_stable(self):
        self.assertEqual(PUSHTOTALK_PROPERTY, "/commands/custom/<Primary><Super>space")

    def test_run_quiet_reports_missing_binary_honestly(self):
        with patch("backend.app.cli.shutil.which", return_value=None):
            ok, out = _run_quiet(["definitely-not-here-xyz", "arg"])
        self.assertFalse(ok)
        self.assertIn("not installed", out)

    def test_bind_composes_the_real_xfconf_command(self):
        calls = []

        def fake_run(args, timeout=5.0):
            calls.append(args)
            return True, ""

        with patch("backend.app.cli._run_quiet", side_effect=fake_run), \
                patch("backend.app.cli.load_yaml_config",
                      return_value={"server": {"frontend_port": 5173}}):
            result = CliRunner().invoke(main, ["pushtotalk", "bind"])
        self.assertEqual(result.exit_code, 0, result.output)
        bind_args = calls[-1]
        self.assertEqual(bind_args[0], "xfconf-query")
        self.assertIn("-n", bind_args)
        self.assertIn(PUSHTOTALK_PROPERTY, bind_args)
        self.assertIn('xdg-open "http://127.0.0.1:5173/?listen=1"', bind_args)

    def test_unbind_resets_the_property(self):
        calls = []

        def fake_run(args, timeout=5.0):
            calls.append(args)
            return True, ""

        with patch("backend.app.cli._run_quiet", side_effect=fake_run):
            result = CliRunner().invoke(main, ["pushtotalk", "unbind"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("-r", calls[-1])

    def test_status_when_not_bound(self):
        with patch("backend.app.cli._run_quiet", return_value=(True, "")):
            result = CliRunner().invoke(main, ["pushtotalk", "status"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("not bound", result.output)


class TestAcceptanceChecklist(unittest.TestCase):
    def test_checklist_is_honest_and_complete(self):
        result = CliRunner().invoke(main, ["acceptance"])
        self.assertEqual(result.exit_code, 0, result.output)
        for marker in ("Microphone heard", "Speakers heard", "Push-to-talk",
                       "Autostart at login", "[ ]", "sandbox cannot prove"):
            self.assertIn(marker, result.output)


if __name__ == "__main__":
    unittest.main()
