"""Google Translate TTS fallback engine with punctuation-aware chunking."""

from __future__ import annotations

import re
import urllib.parse
import urllib.request
from typing import Any

from .base import SynthesisResult, TTSEngine, TTSError, make_ssl_context

_PUNCT_SPLIT_RE = re.compile(r"([。！？!?、,，;；\n ]+)")
_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
)


def split_google_chunks(text: str, max_len: int = 180) -> list[str]:
    """Split text into chunks <= max_len preferring natural punctuation breaks."""
    clean = text.strip()
    if not clean:
        return []
    if len(clean) <= max_len:
        return [clean]

    parts = _PUNCT_SPLIT_RE.split(clean)
    chunks: list[str] = []
    current = ""
    i = 0
    while i < len(parts):
        seg = parts[i]
        delim = parts[i + 1] if i + 1 < len(parts) else ""
        piece = seg + delim
        i += 2
        if not piece:
            continue
        if len(current) + len(piece) <= max_len:
            current += piece
        else:
            if current.strip():
                chunks.append(current.strip())
            if len(piece) <= max_len:
                current = piece
            else:
                for start in range(0, len(piece), max_len):
                    sub = piece[start : start + max_len].strip()
                    if sub:
                        chunks.append(sub)
                current = ""
    if current.strip():
        chunks.append(current.strip())
    return chunks


class GoogleTTSEngine(TTSEngine):
    """Lightweight free fallback using Google Translate's TTS endpoint."""

    engine_id = "google"
    display_name = "Google TTS (Fallback)"

    def synthesize(
        self, text: str, options: dict[str, Any], timeout: float = 12.0
    ) -> SynthesisResult:
        lang = str(options.get("lang") or "ja").strip()
        chunks = split_google_chunks(text, max_len=180)
        if not chunks:
            raise TTSError("No speakable text after cleaning.")

        ctx = make_ssl_context()
        audio_parts: list[bytes] = []
        for chunk in chunks:
            qs = urllib.parse.urlencode(
                {"ie": "UTF-8", "client": "tw-ob", "tl": lang, "q": chunk}
            )
            url = f"https://translate.google.com/translate_tts?{qs}"
            req = urllib.request.Request(url, headers={"User-Agent": _UA}, method="GET")
            try:
                with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                    data = resp.read()
            except Exception as err:
                raise TTSError(f"Google TTS request failed: {err}") from err
            if not data:
                raise TTSError("Google TTS returned empty audio.")
            audio_parts.append(data)

        return SynthesisResult(data=b"".join(audio_parts), ext="mp3")
