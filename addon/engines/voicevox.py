"""Local VOICEVOX HTTP API engine."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any

from .base import SynthesisResult, TTSEngine, TTSError


def _normalize_base_url(url: str) -> str:
    return (url or "http://127.0.0.1:50021").strip().rstrip("/")


class VoicevoxEngine(TTSEngine):
    """Synthesize Japanese speech using a locally running VOICEVOX engine."""

    engine_id = "voicevox"
    display_name = "VOICEVOX (Local)"

    def synthesize(
        self, text: str, options: dict[str, Any], timeout: float = 12.0
    ) -> SynthesisResult:
        clean = text.strip()
        if not clean:
            raise TTSError("No speakable text after cleaning.")

        base_url = _normalize_base_url(str(options.get("base_url", "")))
        speaker_id = int(options.get("speaker_id", 1))
        speed_scale = float(options.get("speed_scale", 1.0))
        pitch_scale = float(options.get("pitch_scale", 0.0))

        query_qs = urllib.parse.urlencode({"text": clean, "speaker": speaker_id})
        query_url = f"{base_url}/audio_query?{query_qs}"
        try:
            req = urllib.request.Request(query_url, data=b"", method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                audio_query = json.loads(resp.read().decode("utf-8"))
        except Exception as err:
            raise TTSError(
                f"VOICEVOX /audio_query failed ({base_url}). Is VOICEVOX running? {err}"
            ) from err

        audio_query["speedScale"] = speed_scale
        audio_query["pitchScale"] = pitch_scale

        synth_qs = urllib.parse.urlencode({"speaker": speaker_id})
        synth_url = f"{base_url}/synthesis?{synth_qs}"
        body = json.dumps(audio_query).encode("utf-8")
        try:
            req = urllib.request.Request(
                synth_url,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                wav_data = resp.read()
        except Exception as err:
            raise TTSError(f"VOICEVOX /synthesis failed: {err}") from err

        if not wav_data:
            raise TTSError("VOICEVOX returned empty audio.")
        return SynthesisResult(data=wav_data, ext="wav")


def fetch_voicevox_speakers(base_url: str, timeout: float = 5.0) -> list[tuple[int, str]]:
    """Fetch speaker styles from a running VOICEVOX instance."""
    url = f"{_normalize_base_url(base_url)}/speakers"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            speakers = json.loads(resp.read().decode("utf-8"))
    except Exception as err:
        raise TTSError(f"Cannot reach VOICEVOX at {url}: {err}") from err

    result: list[tuple[int, str]] = []
    for speaker in speakers:
        name = str(speaker.get("name", "Speaker")).strip()
        for style in speaker.get("styles", []):
            sid = style.get("id")
            style_name = str(style.get("name", "")).strip()
            if isinstance(sid, int):
                label = f"{name} — {style_name} (ID {sid})" if style_name else f"{name} (ID {sid})"
                result.append((sid, label))
    result.sort(key=lambda item: item[0])
    return result
