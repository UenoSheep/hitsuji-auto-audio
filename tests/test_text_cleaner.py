"""Unit tests for addon.text_cleaner."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from addon.text_cleaner import clean_text_for_tts, has_sound, strip_sound_tags


class TestTextCleaner(unittest.TestCase):
    def test_has_and_strip_sound(self) -> None:
        self.assertTrue(has_sound("[sound:test_123.mp3]"))
        self.assertTrue(has_sound("prefix [SOUND:foo.wav] suffix"))
        self.assertFalse(has_sound("no audio here"))
        self.assertEqual(strip_sound_tags("hello [sound:a.mp3]"), "hello")
        self.assertEqual(strip_sound_tags("[sound:a.mp3]"), "")

    def test_kanji_mode_strips_bracket_furigana_and_jp_spaces(self) -> None:
        raw = "ちょっと、そんなところで 何[なに]をするつもり？"
        self.assertEqual(clean_text_for_tts(raw, "kanji"), "ちょっと、そんなところで何をするつもり？")

    def test_kanji_mode_multiple_furigana_with_bold(self) -> None:
        raw = "<b> 意識[いしき]</b> 飛[と]んでたよ。"
        self.assertEqual(clean_text_for_tts(raw, "kanji"), "意識飛んでたよ。")

    def test_reading_mode_uses_kana_readings(self) -> None:
        raw = " 意識[いしき] 飛[と]んでた"
        self.assertEqual(clean_text_for_tts(raw, "reading"), "いしきとんでた")

    def test_ruby_tags_kanji_and_reading(self) -> None:
        raw = "<ruby>日本語<rp>(</rp><rt>にほんご</rt><rp>)</rp></ruby>を<ruby>勉強<rt>べんきょう</rt></ruby>する"
        self.assertEqual(clean_text_for_tts(raw, "kanji"), "日本語を勉強する")
        self.assertEqual(clean_text_for_tts(raw, "reading"), "にほんごをべんきょうする")

    def test_preserves_english_word_spaces(self) -> None:
        raw = "<b>Hello</b>&nbsp;world! This is   a test."
        self.assertEqual(clean_text_for_tts(raw, "kanji"), "Hello world! This is a test.")

    def test_unwraps_cloze_and_strips_sounds_and_breaks(self) -> None:
        raw = "{{c1::食べる::verb}}<div>飲む<br>寝る</div>[sound:old.mp3]"
        self.assertEqual(clean_text_for_tts(raw, "kanji"), "食べる飲む寝る")

    def test_empty_after_cleaning(self) -> None:
        self.assertEqual(clean_text_for_tts("  <div><br></div>[sound:x.mp3] ", "kanji"), "")


if __name__ == "__main__":
    unittest.main()
