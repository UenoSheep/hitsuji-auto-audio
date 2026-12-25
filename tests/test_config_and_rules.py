"""Unit tests for config rule matching and service pure helpers."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from addon.config_manager import (
    DEFAULT_CONFIG,
    HITSUJI_RULE_PRESETS,
    deep_merge,
    find_matching_rules,
    find_rule_for_source_field,
    find_rules_for_source_field,
    merge_rule_preset,
    parse_source_fields,
    resolve_engine_settings,
)
from addon.service import apply_sound_to_field, build_media_filename, extract_source_text


class _FakeNote:
    def __init__(self, field_names: list[str], values: list[str]) -> None:
        self._names = field_names
        self.fields = list(values)

    def note_type(self) -> dict[str, object]:
        return {"name": "Hitsuji-JP", "flds": [{"name": n} for n in self._names]}


class TestConfigAndRules(unittest.TestCase):
    def test_deep_merge_preserves_new_defaults(self) -> None:
        merged = deep_merge(DEFAULT_CONFIG, {"engines": {"edge": {"voice": "en-US-AriaNeural"}}})
        self.assertEqual(merged["engines"]["edge"]["voice"], "en-US-AriaNeural")
        self.assertEqual(merged["engines"]["edge"]["rate"], "+0%")
        self.assertIn("voicevox", merged["engines"])

    def test_default_rule_matches_hitsuji_sentence(self) -> None:
        rules = find_matching_rules(DEFAULT_CONFIG, "hitsuji-jp-sentence")
        self.assertEqual(len(rules), 1)
        rule = find_rule_for_source_field(DEFAULT_CONFIG, "Hitsuji-JP-Sentence", "Expression")
        self.assertIsNotNone(rule)
        self.assertEqual(rule["target_field"], "Audio")  # type: ignore[index]
        self.assertIsNone(find_rule_for_source_field(DEFAULT_CONFIG, "Hitsuji-JP-Sentence", "Note"))

    def test_resolve_engine_settings_with_overrides(self) -> None:
        rule = {"engine": "google", "voice": "en"}
        eid, opts = resolve_engine_settings(DEFAULT_CONFIG, rule)
        self.assertEqual(eid, "google")
        self.assertEqual(opts["lang"], "en")

    def test_deterministic_media_filename(self) -> None:
        f1 = build_media_filename("edge", {"voice": "ja-JP-NanamiNeural"}, "こんにちは", "mp3")
        f2 = build_media_filename("edge", {"voice": "ja-JP-NanamiNeural"}, "こんにちは", "mp3")
        f3 = build_media_filename("edge", {"voice": "ja-JP-KeitaNeural"}, "こんにちは", "mp3")
        self.assertEqual(f1, f2)
        self.assertNotEqual(f1, f3)
        self.assertTrue(f1.startswith("hitsuji_tts_edge_"))
        self.assertTrue(f1.endswith(".mp3"))

    def test_apply_sound_conservative_and_overwrite(self) -> None:
        self.assertIsNone(apply_sound_to_field("[sound:old.mp3]", "new.mp3", overwrite=False))
        self.assertEqual(
            apply_sound_to_field("[sound:old.mp3]", "new.mp3", overwrite=True),
            "[sound:new.mp3]",
        )
        self.assertEqual(
            apply_sound_to_field("", "new.mp3", overwrite=False),
            "[sound:new.mp3]",
        )

    def test_parse_source_fields_fallback_list(self) -> None:
        self.assertEqual(parse_source_fields("SentenceFurigana | Sentence"), ["SentenceFurigana", "Sentence"])
        self.assertEqual(parse_source_fields(" Expression "), ["Expression"])
        self.assertEqual(parse_source_fields(" | A |  | B | "), ["A", "B"])
        self.assertEqual(parse_source_fields(""), [])

    def test_find_rules_for_source_field_with_fallback_and_multi_rule(self) -> None:
        cfg = {
            "rules": [
                {
                    "enabled": True,
                    "note_type": "Hitsuji-JP",
                    "source_field": "SentenceFurigana | Sentence",
                    "target_field": "SentenceAudio",
                },
                {
                    "enabled": True,
                    "note_type": "Hitsuji-JP",
                    "source_field": "Sentence",
                    "target_field": "ExtraAudio",
                },
                {
                    "enabled": False,
                    "note_type": "Hitsuji-JP",
                    "source_field": "Sentence",
                    "target_field": "DisabledAudio",
                },
            ]
        }
        # Unfocusing SentenceFurigana matches only the first rule.
        r1 = find_rules_for_source_field(cfg, "Hitsuji-JP", "SentenceFurigana")
        self.assertEqual([r["target_field"] for r in r1], ["SentenceAudio"])
        # Unfocusing Sentence matches BOTH enabled rules (and skips disabled).
        r2 = find_rules_for_source_field(cfg, "hitsuji-jp", "sentence")
        self.assertEqual([r["target_field"] for r in r2], ["SentenceAudio", "ExtraAudio"])

    def test_extract_source_text_priority_and_missing_fields(self) -> None:
        note1 = _FakeNote(
            ["Expression", "SentenceFurigana", "Sentence"],
            ["昼飯", " 昼飯[ひるめし]を 食[た]べる", "昼飯を食べる。"],
        )
        self.assertEqual(
            extract_source_text(note1, "MissingField | SentenceFurigana | Sentence", "kanji"),
            "昼飯を食べる",
        )
        self.assertEqual(
            extract_source_text(note1, "SentenceFurigana | Sentence", "reading"),
            "ひるめしをたべる",
        )

        note2 = _FakeNote(
            ["Expression", "SentenceFurigana", "Sentence"],
            ["昼飯", "   ", "<b>昼飯</b>を食べる。"],
        )
        self.assertEqual(
            extract_source_text(note2, "SentenceFurigana | Sentence", "kanji"),
            "昼飯を食べる。",
        )
        self.assertEqual(extract_source_text(note2, "NoSuchA | NoSuchB", "kanji"), "")

    def test_merge_rule_preset_and_deduplication(self) -> None:
        self.assertIn("hitsuji_jp", HITSUJI_RULE_PRESETS)
        self.assertIn("hitsuji_en", HITSUJI_RULE_PRESETS)
        self.assertIn("hitsuji_jp_sentence", HITSUJI_RULE_PRESETS)

        merged, added = merge_rule_preset(
            DEFAULT_CONFIG["rules"],
            ["hitsuji_jp_sentence", "hitsuji_jp", "hitsuji_en"],
        )
        # Default config already has Hitsuji-JP-Sentence -> Audio (1), so 4 new rules added.
        self.assertEqual(added, 4)
        self.assertEqual(len(merged), 5)

        # Running again adds 0 duplicates.
        merged2, added2 = merge_rule_preset(
            merged,
            ["hitsuji_jp_sentence", "hitsuji_jp", "hitsuji_en"],
        )
        self.assertEqual(added2, 0)
        self.assertEqual(len(merged2), 5)

        # Hitsuji-EN rules must lock engine to Edge TTS EN so VOICEVOX JP doesn't read English.
        en_rules = [r for r in merged if r["note_type"] == "Hitsuji-EN"]
        self.assertEqual(len(en_rules), 2)
        for rule in en_rules:
            self.assertEqual(rule["engine"], "edge")
            self.assertEqual(rule["voice"], "en-US-AriaNeural")


if __name__ == "__main__":
    unittest.main()
