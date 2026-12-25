"""Audio synthesis orchestration, deduplication, deterministic filenames, and media helpers."""

from __future__ import annotations

import hashlib
import json
import os
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any, Callable, Optional

from .config_manager import parse_source_fields
from .engines import SynthesisResult, get_engine
from .text_cleaner import clean_text_for_tts, has_sound, strip_sound_tags

_AUDIO_EXTS = ("mp3", "wav", "ogg", "flac")


def build_cache_key(engine_id: str, options: dict[str, Any], cleaned_text: str) -> str:
    """Compute a deterministic cache key for (engine, effective options, text)."""
    payload = {
        "engine": (engine_id or "edge").strip().lower(),
        "options": options or {},
        "text": cleaned_text,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:14]
    return f"hitsuji_tts_{payload['engine']}_{digest}"


def build_media_filename(
    engine_id: str, options: dict[str, Any], cleaned_text: str, ext: str
) -> str:
    """Build a deterministic ASCII filename stored in Anki's collection.media."""
    safe_ext = (ext or "mp3").lstrip(".").lower()
    if safe_ext not in _AUDIO_EXTS:
        safe_ext = "mp3"
    return f"{build_cache_key(engine_id, options, cleaned_text)}.{safe_ext}"


def find_existing_cached_file(
    media_dir: str, engine_id: str, options: dict[str, Any], cleaned_text: str
) -> Optional[str]:
    """Return an existing cached filename inside media_dir if already generated."""
    if not media_dir:
        return None
    stem = build_cache_key(engine_id, options, cleaned_text)
    for ext in _AUDIO_EXTS:
        candidate = f"{stem}.{ext}"
        path = os.path.join(media_dir, candidate)
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return candidate
    return None


def apply_sound_to_field(current_html: str, filename: str, overwrite: bool) -> Optional[str]:
    """Return updated field HTML with [sound:filename], or None if skipped."""
    if not overwrite and has_sound(current_html):
        return None
    sound_tag = f"[sound:{filename}]"
    if overwrite:
        rest = strip_sound_tags(current_html)
        return f"{rest} {sound_tag}".strip() if rest else sound_tag
    trimmed = (current_html or "").strip()
    return f"{trimmed} {sound_tag}".strip() if trimmed else sound_tag


def get_note_field_names(note: Any) -> list[str]:
    """Return ordered field names for an Anki Note."""
    nt = note.note_type()
    if not nt:
        return []
    return [f["name"] for f in nt.get("flds", [])]


def get_note_type_name(note: Any) -> str:
    nt = note.note_type()
    return str(nt.get("name", "")) if nt else ""


def find_field_index(note: Any, field_name: str) -> Optional[int]:
    target = (field_name or "").strip().lower()
    if not target:
        return None
    for idx, name in enumerate(get_note_field_names(note)):
        if name.strip().lower() == target:
            return idx
    return None


def extract_source_text(note: Any, source_expr: str, furigana_mode: str = "kanji") -> str:
    """Return cleaned text from the first non-empty field in a '|'-separated expression."""
    for fname in parse_source_fields(source_expr):
        idx = find_field_index(note, fname)
        if idx is None:
            continue
        cleaned = clean_text_for_tts(note.fields[idx], furigana_mode)
        if cleaned:
            return cleaned
    return ""


class AudioService:
    """Thread-safe TTS synthesis service that deduplicates concurrent identical requests."""

    def __init__(self, max_workers: int = 3) -> None:
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers, thread_name_prefix="hitsuji-tts"
        )
        self._lock = threading.Lock()
        self._inflight: dict[str, Future[SynthesisResult]] = {}

    def submit_synthesis(
        self,
        engine_id: str,
        options: dict[str, Any],
        cleaned_text: str,
        timeout: float = 12.0,
    ) -> Future[SynthesisResult]:
        """Submit or reuse an in-flight synthesis future for the given cache key."""
        key = build_cache_key(engine_id, options, cleaned_text)
        opts_copy = dict(options)

        with self._lock:
            existing = self._inflight.get(key)
            if existing is not None and not existing.done():
                return existing

            engine = get_engine(engine_id)
            fut: Future[SynthesisResult] = self._executor.submit(
                engine.synthesize, cleaned_text, opts_copy, timeout
            )
            self._inflight[key] = fut

        def _cleanup(done_fut: Future[SynthesisResult]) -> None:
            with self._lock:
                if self._inflight.get(key) is done_fut:
                    self._inflight.pop(key, None)

        fut.add_done_callback(_cleanup)
        return fut

    def synthesize_async(
        self,
        engine_id: str,
        options: dict[str, Any],
        cleaned_text: str,
        timeout: float,
        on_done: Callable[[Optional[SynthesisResult], Optional[Exception]], None],
    ) -> None:
        """Run synthesis in the background and invoke on_done(result, error) on completion."""
        fut = self.submit_synthesis(engine_id, options, cleaned_text, timeout)

        def _callback(completed: Future[SynthesisResult]) -> None:
            try:
                res = completed.result()
            except Exception as err:  # noqa: BLE001
                on_done(None, err)
            else:
                on_done(res, None)

        fut.add_done_callback(_callback)

    def synthesize_sync(
        self,
        engine_id: str,
        options: dict[str, Any],
        cleaned_text: str,
        timeout: float = 10.0,
    ) -> SynthesisResult:
        """Block until synthesis completes (reusing any in-flight future for the same text)."""
        fut = self.submit_synthesis(engine_id, options, cleaned_text, timeout)
        return fut.result(timeout=timeout + 2.0)

    def save_to_media(
        self,
        col: Any,
        engine_id: str,
        options: dict[str, Any],
        cleaned_text: str,
        result: SynthesisResult,
    ) -> str:
        """Persist synthesized audio bytes into Anki's collection.media and return filename."""
        media_dir = col.media.dir()
        filename = build_media_filename(engine_id, options, cleaned_text, result.ext)
        full_path = os.path.join(media_dir, filename)
        if os.path.isfile(full_path) and os.path.getsize(full_path) > 0:
            return filename
        saved_name = col.media.write_data(filename, result.data)
        return str(saved_name)

    def play_media_file(self, col: Any, filename: str) -> None:
        """Play a media file inside Anki safely on the main thread."""
        if not col or not filename:
            return
        try:
            from aqt.sound import av_player  # type: ignore[import-not-found]

            path = os.path.join(col.media.dir(), filename)
            if os.path.isfile(path):
                av_player.play_file(path)
        except Exception:
            pass


audio_service = AudioService()
