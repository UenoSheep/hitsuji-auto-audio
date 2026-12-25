"""Pure-Python Edge TTS engine using a lightweight RFC 6455 WebSocket client."""

from __future__ import annotations

import base64
import json
import os
import re
import socket
import struct
import time
import urllib.parse
import urllib.request
import uuid
from typing import Any, Optional
from xml.sax.saxutils import escape

from .base import SynthesisResult, TTSEngine, TTSError, get_https_proxy, make_ssl_context
from .edge_drm import (
    BASE_HOST,
    DRM,
    SEC_MS_GEC_VERSION,
    VOICE_HEADERS,
    VOICE_LIST_URL,
    WSS_HEADERS,
    WSS_PATH,
)

# Curated popular voices shown immediately without waiting for network fetch.
CURATED_VOICES: list[tuple[str, str]] = [
    ("ja-JP-NanamiNeural", "日本語 — Nanami (Female / Natural)"),
    ("ja-JP-KeitaNeural", "日本語 — Keita (Male / Natural)"),
    ("en-US-AriaNeural", "English (US) — Aria (Female)"),
    ("en-US-GuyNeural", "English (US) — Guy (Male)"),
    ("en-US-EmmaMultilingualNeural", "English (US) — Emma Multilingual"),
    ("en-GB-SoniaNeural", "English (UK) — Sonia (Female)"),
    ("zh-CN-XiaoxiaoNeural", "中文 — Xiaoxiao (Female)"),
    ("zh-CN-YunxiNeural", "中文 — Yunxi (Male)"),
    ("ko-KR-SunHiNeural", "한국어 — SunHi (Female)"),
]

_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)
_RATE_RE = re.compile(r"^[+-]\d+%$")
_PITCH_RE = re.compile(r"^[+-]\d+Hz$")
_SPLIT_RE = re.compile(r"([。！？!?；;\n]+)")


def _date_to_string() -> str:
    now = time.gmtime()
    return (
        f"{_DAYS[now.tm_wday]} {_MONTHS[now.tm_mon - 1]} "
        f"{now.tm_mday:02d} {now.tm_year:04d} "
        f"{now.tm_hour:02d}:{now.tm_min:02d}:{now.tm_sec:02d} "
        "GMT+0000 (Coordinated Universal Time)"
    )


def _normalize_rate(rate: Any) -> str:
    text = str(rate or "+0%").strip()
    if _RATE_RE.match(text):
        return text
    if text.isdigit():
        return f"+{text}%"
    if re.match(r"^\d+%$", text):
        return f"+{text}"
    return "+0%"


def _normalize_pitch(pitch: Any) -> str:
    text = str(pitch or "+0Hz").strip()
    if _PITCH_RE.match(text):
        return text
    return "+0Hz"


def _remove_incompatible_chars(text: str) -> str:
    return "".join(
        ch for ch in text if (0x20 <= ord(ch) or ch in ("\t", "\n", "\r")) and ord(ch) != 0x7F
    )


def _split_text(text: str, max_len: int = 1200) -> list[str]:
    clean = _remove_incompatible_chars(text).strip()
    if not clean:
        return []
    if len(clean) <= max_len:
        return [clean]

    parts = _SPLIT_RE.split(clean)
    chunks: list[str] = []
    current = ""
    i = 0
    while i < len(parts):
        segment = parts[i]
        delim = parts[i + 1] if i + 1 < len(parts) else ""
        piece = segment + delim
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


def _parse_headers(header_bytes: bytes) -> dict[bytes, bytes]:
    headers: dict[bytes, bytes] = {}
    for line in header_bytes.split(b"\r\n"):
        if not line:
            continue
        key, sep, val = line.partition(b":")
        if sep:
            headers[key] = val
    return headers


def _parse_http_status_and_headers(raw_header: bytes) -> tuple[int, dict[str, str]]:
    lines = raw_header.decode("iso-8859-1", errors="replace").split("\r\n")
    status_line = lines[0] if lines else ""
    parts = status_line.split(" ", 2)
    status = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else 0
    headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return status, headers


class _HandshakeError(TTSError):
    def __init__(self, status: int, headers: dict[str, str], message: str) -> None:
        super().__init__(message)
        self.status = status
        self.headers = headers


class _SimpleWSClient:
    """Minimal blocking RFC 6455 WebSocket client over stdlib socket + ssl."""

    def __init__(self, host: str, port: int, path: str, headers: dict[str, str], timeout: float) -> None:
        self.timeout = timeout
        self._buf = bytearray()
        self._sock: Any = None
        self._connect(host, port, path, headers)

    def _open_tcp(self, host: str, port: int) -> socket.socket:
        proxy_url = get_https_proxy()
        if proxy_url:
            if "://" not in proxy_url:
                proxy_url = "http://" + proxy_url
            parsed = urllib.parse.urlparse(proxy_url)
            if parsed.scheme in ("http", "https") and parsed.hostname:
                p_port = parsed.port or (443 if parsed.scheme == "https" else 80)
                sock = socket.create_connection((parsed.hostname, p_port), timeout=self.timeout)
                req_lines = [
                    f"CONNECT {host}:{port} HTTP/1.1",
                    f"Host: {host}:{port}",
                ]
                if parsed.username is not None:
                    pwd = parsed.password or ""
                    cred = base64.b64encode(
                        f"{urllib.parse.unquote(parsed.username)}:{urllib.parse.unquote(pwd)}".encode("utf-8")
                    ).decode("ascii")
                    req_lines.append(f"Proxy-Authorization: Basic {cred}")
                raw_req = ("\r\n".join(req_lines) + "\r\n\r\n").encode("ascii")
                sock.sendall(raw_req)
                resp = self._read_until_from_raw(sock, b"\r\n\r\n")
                status, _ = _parse_http_status_and_headers(resp)
                if status != 200:
                    sock.close()
                    raise TTSError(f"Proxy CONNECT failed with status {status}")
                return sock
        return socket.create_connection((host, port), timeout=self.timeout)

    def _read_until_from_raw(self, sock: Any, marker: bytes) -> bytes:
        data = bytearray()
        while marker not in data:
            chunk = sock.recv(4096)
            if not chunk:
                raise TTSError("Connection closed unexpectedly while reading headers")
            data.extend(chunk)
            if len(data) > 65536:
                raise TTSError("HTTP response headers too large")
        idx = data.index(marker)
        head = bytes(data[:idx])
        rest = bytes(data[idx + len(marker) :])
        self._buf.extend(rest)
        return head

    def _connect(self, host: str, port: int, path: str, headers: dict[str, str]) -> None:
        raw_sock = self._open_tcp(host, port)
        try:
            ctx = make_ssl_context()
            tls_sock = ctx.wrap_socket(raw_sock, server_hostname=host)
            tls_sock.settimeout(self.timeout)
            self._sock = tls_sock

            ws_key = base64.b64encode(os.urandom(16)).decode("ascii")
            req_headers = {
                "Host": host,
                "Upgrade": "websocket",
                "Connection": "Upgrade",
                "Sec-WebSocket-Key": ws_key,
                **headers,
            }
            lines = [f"GET {path} HTTP/1.1"]
            for k, v in req_headers.items():
                lines.append(f"{k}: {v}")
            payload = ("\r\n".join(lines) + "\r\n\r\n").encode("iso-8859-1")
            tls_sock.sendall(payload)

            raw_resp = self._read_until_from_raw(tls_sock, b"\r\n\r\n")
            status, resp_headers = _parse_http_status_and_headers(raw_resp)
            if status != 101:
                raise _HandshakeError(
                    status,
                    resp_headers,
                    f"Edge TTS WebSocket handshake failed: HTTP {status}",
                )
        except Exception:
            self.close()
            raise

    def _recv_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self._sock.recv(max(4096, n - len(self._buf)))
            if not chunk:
                raise TTSError("Edge TTS connection closed before audio completed")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_frame(self, opcode: int, payload: bytes) -> None:
        mask_key = os.urandom(4)
        length = len(payload)
        header = bytearray([0x80 | opcode])
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask_key)
        masked = bytes(b ^ mask_key[i & 3] for i, b in enumerate(payload))
        self._sock.sendall(bytes(header) + masked)

    def send_text(self, text: str) -> None:
        self._send_frame(0x1, text.encode("utf-8"))

    def recv_message(self) -> Optional[tuple[int, bytes]]:
        """Return (opcode, payload) where opcode is 1 (text) or 2 (binary), or None on close."""
        fragments = bytearray()
        msg_opcode: Optional[int] = None

        while True:
            b0, b1 = self._recv_exact(2)
            fin = bool(b0 & 0x80)
            opcode = b0 & 0x0F
            masked = bool(b1 & 0x80)
            length = b1 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            mask_key = self._recv_exact(4) if masked else b""
            data = self._recv_exact(length) if length else b""
            if masked:
                data = bytes(b ^ mask_key[i & 3] for i, b in enumerate(data))

            if opcode == 0x8:  # CLOSE
                return None
            if opcode == 0x9:  # PING -> PONG
                try:
                    self._send_frame(0xA, data)
                except OSError:
                    pass
                continue
            if opcode == 0xA:  # PONG
                continue

            if opcode != 0x0:
                msg_opcode = opcode
                fragments = bytearray(data)
            else:
                fragments.extend(data)

            if fin and msg_opcode is not None:
                return msg_opcode, bytes(fragments)

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None


def _synthesize_chunk(
    text: str, voice: str, rate: str, pitch: str, timeout: float
) -> bytes:
    escaped = escape(text)
    ssml = (
        "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>"
        f"<voice name='{voice}'>"
        f"<prosody pitch='{pitch}' rate='{rate}' volume='+0%'>"
        f"{escaped}"
        "</prosody>"
        "</voice>"
        "</speak>"
    )

    drm_retried = False
    while True:
        conn_id = uuid.uuid4().hex
        path = (
            f"{WSS_PATH}&ConnectionId={conn_id}"
            f"&Sec-MS-GEC={DRM.generate_sec_ms_gec()}"
            f"&Sec-MS-GEC-Version={SEC_MS_GEC_VERSION}"
        )
        headers = DRM.headers_with_muid(WSS_HEADERS)
        ws: Optional[_SimpleWSClient] = None
        try:
            ws = _SimpleWSClient(BASE_HOST, 443, path, headers, timeout)
            ts = _date_to_string()
            config_msg = (
                f"X-Timestamp:{ts}\r\n"
                "Content-Type:application/json; charset=utf-8\r\n"
                "Path:speech.config\r\n\r\n"
                '{"context":{"synthesis":{"audio":{"metadataoptions":{'
                '"sentenceBoundaryEnabled":"false","wordBoundaryEnabled":"false"},'
                '"outputFormat":"audio-24khz-48kbitrate-mono-mp3"}}}}\r\n'
            )
            ws.send_text(config_msg)

            req_id = uuid.uuid4().hex
            ssml_msg = (
                f"X-RequestId:{req_id}\r\n"
                "Content-Type:application/ssml+xml\r\n"
                f"X-Timestamp:{ts}Z\r\n"
                "Path:ssml\r\n\r\n"
                f"{ssml}"
            )
            ws.send_text(ssml_msg)

            audio_chunks: list[bytes] = []
            turn_ended = False
            while True:
                msg = ws.recv_message()
                if msg is None:
                    break
                opcode, payload = msg
                if opcode == 0x1:
                    sep_idx = payload.find(b"\r\n\r\n")
                    if sep_idx < 0:
                        continue
                    msg_headers = _parse_headers(payload[:sep_idx])
                    if msg_headers.get(b"Path") == b"turn.end":
                        turn_ended = True
                        break
                elif opcode == 0x2:
                    if len(payload) < 2:
                        continue
                    hdr_len = int.from_bytes(payload[:2], "big")
                    if hdr_len + 2 > len(payload):
                        continue
                    msg_headers = _parse_headers(payload[2 : 2 + hdr_len])
                    if msg_headers.get(b"Path") != b"audio":
                        continue
                    content_type = msg_headers.get(b"Content-Type")
                    data = payload[2 + hdr_len :]
                    if content_type == b"audio/mpeg" and data:
                        audio_chunks.append(data)

            if not audio_chunks:
                raise TTSError("Edge TTS returned no audio data.")
            if not turn_ended:
                raise TTSError("Edge TTS stream ended unexpectedly before turn.end.")
            return b"".join(audio_chunks)
        except _HandshakeError as err:
            if err.status == 403 and not drm_retried:
                if DRM.adjust_clock_skew_from_date_header(err.headers.get("date")):
                    drm_retried = True
                    continue
            raise
        except OSError as err:
            raise TTSError(f"Edge TTS network error: {err}") from err
        finally:
            if ws is not None:
                ws.close()


class EdgeTTSEngine(TTSEngine):
    """Microsoft Edge Read Aloud neural TTS (free, zero API key)."""

    engine_id = "edge"
    display_name = "Edge TTS (Default / Free)"

    def synthesize(
        self, text: str, options: dict[str, Any], timeout: float = 12.0
    ) -> SynthesisResult:
        voice = str(options.get("voice") or "ja-JP-NanamiNeural").strip()
        rate = _normalize_rate(options.get("rate", "+0%"))
        pitch = _normalize_pitch(options.get("pitch", "+0Hz"))
        chunks = _split_text(text)
        if not chunks:
            raise TTSError("No speakable text after cleaning.")

        audio_parts: list[bytes] = []
        for chunk in chunks:
            audio_parts.append(_synthesize_chunk(chunk, voice, rate, pitch, timeout))
        return SynthesisResult(data=b"".join(audio_parts), ext="mp3")


def fetch_edge_voices(timeout: float = 10.0) -> list[tuple[str, str]]:
    """Fetch available Edge TTS voices from Microsoft's public voice list endpoint."""
    url = (
        f"{VOICE_LIST_URL}"
        f"&Sec-MS-GEC={DRM.generate_sec_ms_gec()}"
        f"&Sec-MS-GEC-Version={SEC_MS_GEC_VERSION}"
    )
    headers = DRM.headers_with_muid(VOICE_HEADERS)
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=make_ssl_context()) as resp:
            raw = resp.read()
        items = json.loads(raw.decode("utf-8"))
    except Exception as err:
        raise TTSError(f"Failed to fetch Edge voices: {err}") from err

    voices: list[tuple[str, str]] = []
    for item in items:
        short_name = str(item.get("ShortName", "")).strip()
        locale = str(item.get("Locale", "")).strip()
        gender = str(item.get("Gender", "")).strip()
        if not short_name:
            continue
        label = f"{locale} — {short_name} ({gender})" if locale else short_name
        voices.append((short_name, label))

    def _sort_key(pair: tuple[str, str]) -> tuple[int, str]:
        sn = pair[0]
        if sn.startswith("ja-JP"):
            return (0, sn)
        if sn.startswith("en-US") or sn.startswith("en-GB"):
            return (1, sn)
        if sn.startswith("zh-"):
            return (2, sn)
        if sn.startswith("ko-"):
            return (3, sn)
        return (4, sn)

    voices.sort(key=_sort_key)
    return voices
