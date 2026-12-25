"""Base interfaces and stdlib networking helpers for TTS engines."""

from __future__ import annotations

import ssl
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional


class TTSError(Exception):
    """Raised when a TTS engine fails to synthesize audio."""


@dataclass(frozen=True)
class SynthesisResult:
    """Binary audio payload returned by a TTS engine."""

    data: bytes
    ext: str = "mp3"


class TTSEngine(ABC):
    """Abstract base class implemented by all TTS engines."""

    engine_id: str = ""
    display_name: str = ""

    @abstractmethod
    def synthesize(
        self, text: str, options: dict[str, Any], timeout: float = 12.0
    ) -> SynthesisResult:
        """Synthesize plain text into binary audio."""


def make_ssl_context() -> ssl.SSLContext:
    """Build a TLS context using certifi when available, falling back to system CAs."""
    try:
        import certifi  # type: ignore[import-not-found]

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def detect_audio_ext(data: bytes, content_type: str = "") -> str:
    """Guess audio container extension from magic bytes or Content-Type header."""
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if data[:4] == b"OggS":
        return "ogg"
    if data[:4] == b"fLaC":
        return "flac"
    if data[:3] == b"ID3" or (len(data) >= 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0):
        return "mp3"

    ct = (content_type or "").lower()
    if "wav" in ct:
        return "wav"
    if "ogg" in ct or "opus" in ct:
        return "ogg"
    if "flac" in ct:
        return "flac"
    return "mp3"


def get_https_proxy() -> Optional[str]:
    """Return configured HTTPS/ALL proxy URL if present in OS/environment settings."""
    proxies = urllib.request.getproxies()
    for key in ("https", "all", "http"):
        val = proxies.get(key)
        if val:
            return val
    return None
