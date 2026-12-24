import unittest
from unittest.mock import patch

from src.oakfre import format_time, probe_duration


class OakFreHelpersTest(unittest.TestCase):
    def test_format_time_uses_hours_only_when_needed(self):
        self.assertEqual(format_time(65), "1:05")
        self.assertEqual(format_time(3661), "1:01:01")
        self.assertEqual(format_time(-5), "0:00")

    @patch("src.oakfre.subprocess.run")
    def test_probe_duration_accepts_a_finite_positive_duration(self, run):
        run.return_value.stdout = "42.25\n"
        self.assertEqual(probe_duration("video.mkv"), 42.25)
        self.assertEqual(run.call_args.args[0][0], "ffprobe")

    @patch("src.oakfre.subprocess.run")
    def test_probe_duration_returns_unknown_for_invalid_output(self, run):
        run.return_value.stdout = "N/A\n"
        self.assertIsNone(probe_duration("stream"))


if __name__ == "__main__":
    unittest.main()
