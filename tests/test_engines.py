"""Mocked unit tests for TTS engines (VOICEVOX, Google, Custom HTTP)."""

import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from addon.engines.base import detect_audio_ext
from addon.engines.custom_http import CustomHttpTTSEngine
from addon.engines.google_tts import GoogleTTSEngine, split_google_chunks
from addon.engines.voicevox import VoicevoxEngine, fetch_voicevox_speakers


class _FakeResponse:
    def __init__(self, body: bytes, content_type: str = "audio/mpeg") -> None:
        self._body = body
        self.headers = {"Content-Type": content_type}

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None


class TestEngines(unittest.TestCase):
    def test_detect_audio_ext(self) -> None:
        self.assertEqual(detect_audio_ext(b"RIFF\x00\x00\x00\x00WAVEfmt "), "wav")
        self.assertEqual(detect_audio_ext(b"OggS\x00\x02"), "ogg")
        self.assertEqual(detect_audio_ext(b"fLaC\x00\x00"), "flac")
        self.assertEqual(detect_audio_ext(b"ID3\x04\x00"), "mp3")
        self.assertEqual(detect_audio_ext(b"\xff\xfb\x90\x00"), "mp3")
        self.assertEqual(detect_audio_ext(b"unknown", "audio/wav"), "wav")

    def test_google_chunk_splitting(self) -> None:
        long_jp = "これはテストです。" * 30
        chunks = split_google_chunks(long_jp, max_len=180)
        self.assertGreater(len(chunks), 1)
        for ch in chunks:
            self.assertLessEqual(len(ch), 180)
        self.assertEqual("".join(chunks), long_jp)

    def test_google_tts_concatenates_chunks(self) -> None:
        calls: list[str] = []

        def fake_urlopen(req, timeout=12.0, context=None):  # type: ignore[no-untyped-def]
            calls.append(req.full_url)
            return _FakeResponse(b"ID3chunk", "audio/mpeg")

        with patch("addon.engines.google_tts.urllib.request.urlopen", side_effect=fake_urlopen):
            res = GoogleTTSEngine().synthesize("テスト。" * 55, {"lang": "ja"})
        self.assertEqual(res.ext, "mp3")
        self.assertEqual(res.data, b"ID3chunk" * len(calls))
        self.assertGreater(len(calls), 1)

    def test_voicevox_two_step_synthesis_and_speakers(self) -> None:
        seen_urls: list[str] = []

        def fake_urlopen(req, timeout=12.0):  # type: ignore[no-untyped-def]
            url = req if isinstance(req, str) else req.full_url
            seen_urls.append(url)
            if "/audio_query" in url:
                return _FakeResponse(json.dumps({"speedScale": 1.0}).encode("utf-8"), "application/json")
            if "/synthesis" in url:
                return _FakeResponse(b"RIFF\x24\x00\x00\x00WAVEfake", "audio/wav")
            if "/speakers" in url:
                data = [{"name": "Zundamon", "styles": [{"id": 3, "name": "Normal"}]}]
                return _FakeResponse(json.dumps(data).encode("utf-8"), "application/json")
            raise AssertionError(f"Unexpected URL: {url}")

        with patch("addon.engines.voicevox.urllib.request.urlopen", side_effect=fake_urlopen):
            speakers = fetch_voicevox_speakers("http://127.0.0.1:50021")
            res = VoicevoxEngine().synthesize(
                "こんにちは",
                {"base_url": "http://127.0.0.1:50021", "speaker_id": 3, "speed_scale": 1.1},
            )
        self.assertEqual(speakers, [(3, "Zundamon — Normal (ID 3)")])
        self.assertEqual(res.ext, "wav")
        self.assertTrue(res.data.startswith(b"RIFF"))

    def test_custom_http_get_and_post_json_escaping(self) -> None:
        captured: list[tuple[str, str, bytes | None]] = []

        def fake_urlopen(req, timeout=12.0, context=None):  # type: ignore[no-untyped-def]
            captured.append((req.get_method(), req.full_url, req.data))
            return _FakeResponse(b"RIFF\x00\x00\x00\x00WAVEok", "audio/wav")

        with patch("addon.engines.custom_http.urllib.request.urlopen", side_effect=fake_urlopen):
            res_get = CustomHttpTTSEngine().synthesize(
                "雪乃",
                {
                    "method": "GET",
                    "url": "http://127.0.0.1:9880/tts?text={text}&text_lang={lang}",
                    "lang": "ja",
                    "response_format": "auto",
                },
            )
            res_post = CustomHttpTTSEngine().synthesize(
                '彼は「"おはよう"」と言った',
                {
                    "method": "POST",
                    "url": "http://127.0.0.1:9880/tts",
                    "lang": "ja",
                    "body_template": '{"text": "{text}", "lang": "{lang}"}',
                    "headers_json": '{"X-Test": "1"}',
                    "response_format": "auto",
                },
            )

        self.assertEqual(res_get.ext, "wav")
        self.assertEqual(captured[0][0], "GET")
        self.assertIn("%E9%9B%AA%E4%B9%83", captured[0][1])

        self.assertEqual(res_post.ext, "wav")
        self.assertEqual(captured[1][0], "POST")
        body_parsed = json.loads((captured[1][2] or b"").decode("utf-8"))
        self.assertEqual(body_parsed["text"], '彼は「"おはよう"」と言った')
        self.assertEqual(body_parsed["lang"], "ja")


if __name__ == "__main__":
    unittest.main()
