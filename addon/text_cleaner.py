"""Pure-Python text normalization for Anki fields before TTS synthesis."""

from __future__ import annotations

import html
import re

SOUND_RE = re.compile(r"\[sound:[^\]]+\]", re.IGNORECASE)
CLOZE_RE = re.compile(r"\{\{c\d+::(.*?)(?:::(.*?))?\}\}", re.DOTALL | re.IGNORECASE)
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
STYLE_SCRIPT_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.DOTALL | re.IGNORECASE)
BLOCK_BREAK_RE = re.compile(r"</?(?:br|p|div|li|tr|h[1-6])\b[^>]*>", re.IGNORECASE)
RUBY_RE = re.compile(r"<ruby\b[^>]*>(.*?)</ruby>", re.DOTALL | re.IGNORECASE)
RT_RE = re.compile(r"<rt\b[^>]*>(.*?)</rt>", re.DOTALL | re.IGNORECASE)
RP_RE = re.compile(r"<rp\b[^>]*>.*?</rp>", re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")

# Anki furigana syntax: 漢字[かんじ] (supports kanji/iteration marks + kana reading).
ANKI_FURIGANA_RE = re.compile(
    r"([一-龯々ヶ〆ヵ]+)\[([ぁ-んァ-ヶー・]+)\]"
)

# Spaces inserted solely as Anki furigana word-group separators between Japanese chars.
_JP_CHAR = r"[ぁ-んァ-ヶー一-龯々ヶ〆ヵ、。！？「」『』（）・…〜～]"
JP_SPACE_RE = re.compile(rf"(?<={_JP_CHAR})[ \t]+(?={_JP_CHAR})")
WHITESPACE_RE = re.compile(r"[ \t\r\n\u3000]+")


def has_sound(field_html: str) -> bool:
    """Return True if the field contains at least one Anki [sound:...] tag."""
    if not field_html:
        return False
    return bool(SOUND_RE.search(field_html))


def strip_sound_tags(field_html: str) -> str:
    """Remove all Anki [sound:...] tags from field content."""
    if not field_html:
        return ""
    return SOUND_RE.sub("", field_html).strip()


def _replace_ruby(match: re.Match[str], furigana_mode: str) -> str:
    inner = match.group(1)
    inner = RP_RE.sub("", inner)
    if furigana_mode == "reading":
        readings = [TAG_RE.sub("", rt.group(1)).strip() for rt in RT_RE.finditer(inner)]
        readings = [r for r in readings if r]
        if readings:
            return "".join(readings)
    # Default ("kanji") or fallback if <rt> is empty: strip <rt> and keep base text.
    return RT_RE.sub("", inner)


def _replace_bracket_furigana(text: str, furigana_mode: str) -> str:
    if furigana_mode == "reading":
        return ANKI_FURIGANA_RE.sub(lambda m: m.group(2), text)
    return ANKI_FURIGANA_RE.sub(lambda m: m.group(1), text)


def clean_text_for_tts(raw_html: str, furigana_mode: str = "kanji") -> str:
    """Convert Anki field HTML into clean plain text suitable for TTS synthesis.

    Args:
        raw_html: Raw field content from an Anki note.
        furigana_mode:
            - "kanji" (default): strips <rt>/[kana] so the TTS engine reads natural kanji.
            - "reading": replaces <ruby>/[kana] with the explicit kana reading.
    """
    if not raw_html:
        return ""

    mode = "reading" if furigana_mode == "reading" else "kanji"

    text = raw_html
    text = COMMENT_RE.sub("", text)
    text = STYLE_SCRIPT_RE.sub("", text)
    text = SOUND_RE.sub("", text)

    # Unwrap Anki cloze deletions: {{c1::answer::hint}} -> answer
    while True:
        updated = CLOZE_RE.sub(r"\1", text)
        if updated == text:
            break
        text = updated

    # Handle <ruby> elements before stripping generic HTML tags.
    text = RUBY_RE.sub(lambda m: _replace_ruby(m, mode), text)

    # Preserve pauses for line/block boundaries.
    text = BLOCK_BREAK_RE.sub(" ", text)

    # Strip remaining HTML tags and decode entities.
    text = TAG_RE.sub("", text)
    text = html.unescape(text)
    text = text.replace("\xa0", " ").replace("\u200b", "").replace("\ufeff", "")

    # Handle Anki bracket furigana (e.g. "意識[いしき] 飛[と]んでた").
    text = _replace_bracket_furigana(text, mode)

    # Collapse whitespace first, then remove Anki separator spaces between Japanese chars.
    text = WHITESPACE_RE.sub(" ", text).strip()
    text = JP_SPACE_RE.sub("", text)

    return text.strip()
