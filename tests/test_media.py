import unittest

from app.media import build_srt, format_srt_timestamp
from app.translator import LocalTranslator


class SubtitleFormattingTests(unittest.TestCase):
    def test_formats_fractional_seconds_with_millisecond_carry(self):
        self.assertEqual(format_srt_timestamp(59.9996), "00:01:00,000")

    def test_builds_subtitles_and_sanitizes_newlines(self):
        result = build_srt(
            [
                {
                    "start": 1.25,
                    "end": 2.5,
                    "translation": "Hello\nworld",
                }
            ]
        )
        self.assertEqual(
            result,
            "1\n00:00:01,250 --> 00:00:02,500\nHello world\n",
        )

    def test_empty_segments_produce_empty_subtitle(self):
        self.assertEqual(build_srt([]), "")


class TranslationInputTests(unittest.TestCase):
    def setUp(self):
        self.translator = LocalTranslator()

    def test_rejects_same_source_and_target(self):
        with self.assertRaisesRegex(ValueError, "must be different"):
            self.translator.translate("hello", "en", "en")

    def test_rejects_unsupported_language(self):
        with self.assertRaisesRegex(ValueError, "Choose Khmer or English"):
            self.translator.translate("hello", "fr", "km")

    def test_rejects_empty_text(self):
        with self.assertRaisesRegex(ValueError, "Enter text"):
            self.translator.translate("  ", "en", "km")


if __name__ == "__main__":
    unittest.main()
