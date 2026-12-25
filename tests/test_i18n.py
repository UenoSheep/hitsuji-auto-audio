"""Unit tests for addon.i18n key parity, placeholder matching, and resolution."""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from addon.i18n import (
    TRANSLATIONS,
    engine_label,
    normalize_lang_code,
    resolve_language,
    tr,
)

PLACEHOLDER_RE = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


class TestI18n(unittest.TestCase):
    def test_key_parity_between_en_and_zh(self) -> None:
        en_keys = set(TRANSLATIONS["en"].keys())
        zh_keys = set(TRANSLATIONS["zh"].keys())
        self.assertEqual(en_keys - zh_keys, set(), f"Missing in zh: {en_keys - zh_keys}")
        self.assertEqual(zh_keys - en_keys, set(), f"Extra in zh: {zh_keys - en_keys}")

    def test_placeholders_match_between_en_and_zh(self) -> None:
        for key in TRANSLATIONS["en"]:
            en_ph = set(PLACEHOLDER_RE.findall(TRANSLATIONS["en"][key]))
            zh_ph = set(PLACEHOLDER_RE.findall(TRANSLATIONS["zh"][key]))
            self.assertEqual(
                en_ph,
                zh_ph,
                f"Placeholder mismatch for '{key}': en={en_ph}, zh={zh_ph}",
            )

    def test_normalize_lang_code(self) -> None:
        self.assertEqual(normalize_lang_code("zh-CN"), "zh")
        self.assertEqual(normalize_lang_code("zh_TW"), "zh")
        self.assertEqual(normalize_lang_code("zh-HK"), "zh")
        self.assertEqual(normalize_lang_code("en_US"), "en")
        self.assertEqual(normalize_lang_code("ja"), "en")
        self.assertEqual(normalize_lang_code(""), "en")
        self.assertEqual(normalize_lang_code(None), "en")

    def test_resolve_language_and_tr(self) -> None:
        self.assertEqual(resolve_language("zh"), "zh")
        self.assertEqual(resolve_language("en"), "en")
        self.assertEqual(tr("settings.tab_rules", lang="zh"), "模板规则")
        self.assertEqual(tr("settings.tab_rules", lang="en"), "Rules")
        self.assertIn("Audio", tr("tip.added", lang="zh", field="Audio"))
        self.assertIn("Audio", tr("tip.added", lang="en", field="Audio"))
        self.assertIn("Edge TTS", engine_label("edge", lang="zh"))
        self.assertIn("Edge TTS", engine_label("edge", lang="en"))


if __name__ == "__main__":
    unittest.main()
