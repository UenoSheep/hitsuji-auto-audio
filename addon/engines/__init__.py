"""TTS engine registry."""

from __future__ import annotations

from .base import SynthesisResult, TTSEngine, TTSError
from .custom_http import CUSTOM_HTTP_PRESETS, CustomHttpTTSEngine
from .edge_tts import CURATED_VOICES, EdgeTTSEngine, fetch_edge_voices
from .google_tts import GoogleTTSEngine
from .voicevox import VoicevoxEngine, fetch_voicevox_speakers

ENGINE_CHOICES: list[tuple[str, str]] = [
    ("edge", "Edge TTS (Default / Free)"),
    ("voicevox", "VOICEVOX (Local)"),
    ("google", "Google TTS (Fallback)"),
    ("custom_http", "Custom HTTP / GPT-SoVITS"),
]

_ENGINES: dict[str, TTSEngine] = {
    "edge": EdgeTTSEngine(),
    "voicevox": VoicevoxEngine(),
    "google": GoogleTTSEngine(),
    "custom_http": CustomHttpTTSEngine(),
}


def get_engine(engine_id: str) -> TTSEngine:
    key = (engine_id or "edge").strip().lower()
    if key in _ENGINES:
        return _ENGINES[key]
    return _ENGINES["edge"]


__all__ = [
    "CURATED_VOICES",
    "CUSTOM_HTTP_PRESETS",
    "ENGINE_CHOICES",
    "SynthesisResult",
    "TTSEngine",
    "TTSError",
    "fetch_edge_voices",
    "fetch_voicevox_speakers",
    "get_engine",
]
