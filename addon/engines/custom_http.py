"""Custom HTTP TTS adapter (GPT-SoVITS v2, OpenAI-compatible, or any local server)."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any

from .base import SynthesisResult, TTSEngine, TTSError, detect_audio_ext, make_ssl_context

CUSTOM_HTTP_PRESETS: dict[str, dict[str, str]] = {
    "GPT-SoVITS v2 (GET)": {
        "method": "GET",
        "url": "http://127.0.0.1:9880/tts?text={text}&text_lang={lang}",
        "lang": "ja",
        "body_template": '{\n  "text": "{text}",\n  "text_lang": "{lang}"\n}',
        "headers_json": "{}",
        "response_format": "auto",
    },
    "GPT-SoVITS v2 (POST JSON)": {
        "method": "POST",
        "url": "http://127.0.0.1:9880/tts",
        "lang": "ja",
        "body_template": (
            '{\n'
            '  "text": "{text}",\n'
            '  "text_lang": "{lang}",\n'
            '  "ref_audio_path": "",\n'
            '  "prompt_lang": "ja",\n'
            '  "prompt_text": ""\n'
            '}'
        ),
        "headers_json": "{}",
        "response_format": "auto",
    },
    "OpenAI-compatible /v1/audio/speech": {
        "method": "POST",
        "url": "https://api.openai.com/v1/audio/speech",
        "lang": "ja",
        "body_template": (
            '{\n'
            '  "model": "gpt-4o-mini-tts",\n'
            '  "voice": "alloy",\n'
            '  "input": "{text}",\n'
            '  "response_format": "mp3"\n'
            '}'
        ),
        "headers_json": '{\n  "Authorization": "Bearer YOUR_API_KEY"\n}',
        "response_format": "mp3",
    },
}


def _json_escape_inner(value: str) -> str:
    """Escape a Python string for safe substitution inside JSON double quotes."""
    return json.dumps(value, ensure_ascii=False)[1:-1]


class CustomHttpTTSEngine(TTSEngine):
    """Flexible GET/POST HTTP TTS engine for local character voices or custom APIs."""

    engine_id = "custom_http"
    display_name = "Custom HTTP / GPT-SoVITS"

    def synthesize(
        self, text: str, options: dict[str, Any], timeout: float = 12.0
    ) -> SynthesisResult:
        clean = text.strip()
        if not clean:
            raise TTSError("No speakable text after cleaning.")

        method = str(options.get("method") or "GET").strip().upper()
        url_template = str(options.get("url") or "").strip()
        lang = str(options.get("lang") or "ja").strip()
        body_template = str(options.get("body_template") or "").strip()
        headers_raw = str(options.get("headers_json") or "{}").strip()
        fmt = str(options.get("response_format") or "auto").strip().lower()

        if not url_template:
            raise TTSError("Custom HTTP URL template is empty.")

        try:
            headers = json.loads(headers_raw) if headers_raw else {}
            if not isinstance(headers, dict):
                raise ValueError("headers_json must be a JSON object")
            headers = {str(k): str(v) for k, v in headers.items()}
        except Exception as err:
            raise TTSError(f"Invalid custom HTTP headers JSON: {err}") from err

        if method == "POST":
            url = url_template.replace("{text}", urllib.parse.quote(clean, safe="")).replace(
                "{lang}", urllib.parse.quote(lang, safe="")
            )
            rendered_body = body_template.replace(
                "{text}", _json_escape_inner(clean)
            ).replace("{lang}", _json_escape_inner(lang))
            data_bytes = rendered_body.encode("utf-8")
            if not any(k.lower() == "content-type" for k in headers):
                headers["Content-Type"] = "application/json"
            req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")
        else:
            url = url_template.replace("{text}", urllib.parse.quote(clean, safe="")).replace(
                "{lang}", urllib.parse.quote(lang, safe="")
            )
            req = urllib.request.Request(url, headers=headers, method="GET")

        ctx = make_ssl_context() if url.lower().startswith("https://") else None
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                audio_data = resp.read()
                content_type = resp.headers.get("Content-Type", "")
        except Exception as err:
            raise TTSError(f"Custom HTTP TTS request failed: {err}") from err

        if not audio_data:
            raise TTSError("Custom HTTP TTS returned empty audio.")

        ext = fmt if fmt in ("mp3", "wav", "ogg", "flac") else detect_audio_ext(audio_data, content_type)
        return SynthesisResult(data=audio_data, ext=ext)
