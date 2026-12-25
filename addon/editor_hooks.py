"""Anki Editor & Add Cards hooks for automatic and manual TTS audio generation."""

from __future__ import annotations

import os
import weakref
from typing import Any, Optional

from aqt import gui_hooks, mw
from aqt.editor import Editor
from aqt.utils import tooltip

from .config_manager import (
    find_matching_rules,
    find_rules_for_source_field,
    get_config,
    resolve_engine_settings,
)
from .i18n import tr
from .service import (
    apply_sound_to_field,
    audio_service,
    extract_source_text,
    find_existing_cached_file,
    find_field_index,
    get_note_field_names,
    get_note_type_name,
)
from .text_cleaner import has_sound

_active_editors: weakref.WeakSet[Editor] = weakref.WeakSet()
_ICON_PATH = os.path.join(os.path.dirname(__file__), "assets", "speaker.svg")


def _find_editor_for_note(note: Any) -> Optional[Editor]:
    for editor in list(_active_editors):
        if editor is not None and getattr(editor, "note", None) is note:
            return editor
    return None


def _on_editor_did_init(editor: Editor) -> None:
    _active_editors.add(editor)


def _process_unfocus_rule(
    note: Any,
    cfg: dict[str, Any],
    rule: dict[str, Any],
    furigana_mode: str,
    conservative: bool,
    auto_play: bool,
    timeout: float,
) -> bool:
    """Process one matched rule on field unfocus. Returns True if note mutated synchronously."""
    target_field_name = str(rule["target_field"])
    target_idx = find_field_index(note, target_field_name)
    if target_idx is None:
        return False

    if conservative and has_sound(note.fields[target_idx]):
        return False

    source_expr = str(rule["source_field"])
    cleaned_text = extract_source_text(note, source_expr, furigana_mode)
    if not cleaned_text:
        return False

    engine_id, engine_opts = resolve_engine_settings(cfg, rule)

    # Fast path: reuse already-generated file on disk synchronously.
    cached = find_existing_cached_file(mw.col.media.dir(), engine_id, engine_opts, cleaned_text)
    if cached:
        updated = apply_sound_to_field(
            note.fields[target_idx], cached, overwrite=not conservative
        )
        if updated is not None:
            note.fields[target_idx] = updated
            if note.id:
                mw.col.update_note(note)
            if auto_play:
                audio_service.play_media_file(mw.col, cached)
            return True
        return False

    def _on_done(result: Any, error: Optional[Exception]) -> None:
        def _apply_on_main() -> None:
            if not mw or not mw.col:
                return
            editor = _find_editor_for_note(note)
            if error is not None or result is None:
                msg = str(error) if error else tr("tip.unknown_error")
                tooltip(tr("tip.error", error=msg), period=3500)
                return

            if editor is None:
                return

            def _after_save() -> None:
                if not mw or not mw.col or editor.note is not note:
                    return
                latest_src = extract_source_text(note, source_expr, furigana_mode)
                if latest_src != cleaned_text:
                    return
                if conservative and has_sound(note.fields[target_idx]):
                    return

                filename = audio_service.save_to_media(
                    mw.col, engine_id, engine_opts, cleaned_text, result
                )
                updated = apply_sound_to_field(
                    note.fields[target_idx], filename, overwrite=not conservative
                )
                if updated is None:
                    return
                note.fields[target_idx] = updated
                if note.id:
                    mw.col.update_note(note)
                editor.loadNoteKeepingFocus()
                tooltip(tr("tip.added", field=target_field_name), period=1800)
                if auto_play:
                    audio_service.play_media_file(mw.col, filename)

            editor.saveNow(_after_save, keepFocus=True)

        mw.taskman.run_on_main(_apply_on_main)

    audio_service.synthesize_async(engine_id, engine_opts, cleaned_text, timeout, _on_done)
    return False


def _on_editor_did_unfocus_field(
    changed: bool, note: Any, current_field_idx: int
) -> bool:
    if not mw or not mw.col or not note:
        return changed

    cfg = get_config()
    if not cfg.get("enabled", True) or not cfg.get("trigger_on_unfocus", True):
        return changed

    field_names = get_note_field_names(note)
    if current_field_idx < 0 or current_field_idx >= len(field_names):
        return changed

    note_type_name = get_note_type_name(note)
    source_field_name = field_names[current_field_idx]
    rules = find_rules_for_source_field(cfg, note_type_name, source_field_name)
    if not rules:
        return changed

    conservative = bool(cfg.get("conservative_mode", True))
    furigana_mode = str(cfg.get("furigana_mode", "kanji"))
    auto_play = bool(cfg.get("auto_play_on_unfocus", False))
    timeout = float(cfg.get("timeout_seconds", 12))

    did_change = changed
    for rule in rules:
        if _process_unfocus_rule(
            note, cfg, rule, furigana_mode, conservative, auto_play, timeout
        ):
            did_change = True
    return did_change


def _on_add_cards_will_add_note(problem: Optional[str], note: Any) -> Optional[str]:
    if problem or not mw or not mw.col or not note:
        return problem

    cfg = get_config()
    if not cfg.get("enabled", True) or not cfg.get("trigger_on_add", True):
        return problem

    note_type_name = get_note_type_name(note)
    rules = find_matching_rules(cfg, note_type_name)
    if not rules:
        return problem

    conservative = bool(cfg.get("conservative_mode", True))
    furigana_mode = str(cfg.get("furigana_mode", "kanji"))
    timeout = min(float(cfg.get("timeout_seconds", 12)), 10.0)

    for rule in rules:
        dst_idx = find_field_index(note, str(rule["target_field"]))
        if dst_idx is None:
            continue
        if conservative and has_sound(note.fields[dst_idx]):
            continue

        cleaned_text = extract_source_text(note, str(rule["source_field"]), furigana_mode)
        if not cleaned_text:
            continue

        engine_id, engine_opts = resolve_engine_settings(cfg, rule)
        try:
            cached = find_existing_cached_file(
                mw.col.media.dir(), engine_id, engine_opts, cleaned_text
            )
            if cached:
                filename = cached
            else:
                result = audio_service.synthesize_sync(
                    engine_id, engine_opts, cleaned_text, timeout=timeout
                )
                filename = audio_service.save_to_media(
                    mw.col, engine_id, engine_opts, cleaned_text, result
                )
            updated = apply_sound_to_field(
                note.fields[dst_idx], filename, overwrite=not conservative
            )
            if updated is not None:
                note.fields[dst_idx] = updated
        except Exception as err:  # noqa: BLE001
            tooltip(tr("tip.skipped", error=err), period=3500)

    return problem


def _manual_regenerate_current_note(editor: Editor) -> None:
    if not mw or not mw.col or not editor or not editor.note:
        return

    def _run() -> None:
        note = editor.note
        if not mw or not mw.col or not note:
            return
        cfg = get_config()
        note_type_name = get_note_type_name(note)
        rules = find_matching_rules(cfg, note_type_name)
        if not rules:
            tooltip(tr("tip.no_rule", note_type=note_type_name), period=3500)
            return

        furigana_mode = str(cfg.get("furigana_mode", "kanji"))
        timeout = float(cfg.get("timeout_seconds", 12))
        auto_play = bool(cfg.get("auto_play_on_manual", True))

        tasks: list[tuple[int, str, str, dict[str, Any]]] = []
        for rule in rules:
            dst_idx = find_field_index(note, str(rule["target_field"]))
            if dst_idx is None:
                continue
            cleaned_text = extract_source_text(note, str(rule["source_field"]), furigana_mode)
            if not cleaned_text:
                continue
            engine_id, engine_opts = resolve_engine_settings(cfg, rule)
            tasks.append((dst_idx, cleaned_text, engine_id, engine_opts))

        if not tasks:
            tooltip(tr("tip.empty_source"), period=2500)
            return

        tooltip(tr("tip.generating"), period=1200)
        pending = len(tasks)
        results: list[tuple[int, str, str, dict[str, Any], Any, Optional[Exception]]] = []

        def _finish_one(
            dst_idx: int,
            cleaned_text: str,
            engine_id: str,
            engine_opts: dict[str, Any],
            res: Any,
            err: Optional[Exception],
        ) -> None:
            nonlocal pending
            results.append((dst_idx, cleaned_text, engine_id, engine_opts, res, err))
            pending -= 1
            if pending > 0:
                return

            def _apply_all() -> None:
                if not mw or not mw.col or editor.note is not note:
                    return

                def _apply_saved() -> None:
                    if not mw or not mw.col or editor.note is not note:
                        return
                    last_file: Optional[str] = None
                    errors: list[str] = []
                    for d_idx, txt, eng_id, eng_opts, r, e in results:
                        if e is not None or r is None:
                            errors.append(str(e) if e else tr("tip.unknown_error"))
                            continue
                        fname = audio_service.save_to_media(mw.col, eng_id, eng_opts, txt, r)
                        updated = apply_sound_to_field(note.fields[d_idx], fname, overwrite=True)
                        if updated is not None:
                            note.fields[d_idx] = updated
                            last_file = fname
                    if last_file:
                        if note.id:
                            mw.col.update_note(note)
                        editor.loadNoteKeepingFocus()
                        if auto_play:
                            audio_service.play_media_file(mw.col, last_file)
                        tooltip(tr("tip.updated"), period=1800)
                    if errors:
                        tooltip(tr("tip.error", error=errors[0]), period=3500)

                editor.saveNow(_apply_saved, keepFocus=True)

            mw.taskman.run_on_main(_apply_all)

        for dst_idx, cleaned_text, engine_id, engine_opts in tasks:
            audio_service.synthesize_async(
                engine_id,
                engine_opts,
                cleaned_text,
                timeout,
                lambda r, e, d=dst_idx, t=cleaned_text, eid=engine_id, eo=engine_opts: _finish_one(
                    d, t, eid, eo, r, e
                ),
            )

    editor.saveNow(_run, keepFocus=True)


def _on_editor_did_init_buttons(buttons: list[str], editor: Editor) -> None:
    cfg = get_config()
    shortcut = str(cfg.get("manual_shortcut", "Ctrl+Shift+G") or "Ctrl+Shift+G").strip()
    tip = (
        tr("editor.button_tip", shortcut=shortcut)
        if shortcut
        else tr("editor.button_tip_no_key")
    )
    btn = editor.addButton(
        icon=_ICON_PATH if os.path.isfile(_ICON_PATH) else None,
        cmd="hitsuji_auto_audio_regen",
        func=_manual_regenerate_current_note,
        tip=tip,
        keys=shortcut or None,
    )
    buttons.append(btn)


def register_editor_hooks() -> None:
    gui_hooks.editor_did_init.append(_on_editor_did_init)
    gui_hooks.editor_did_unfocus_field.append(_on_editor_did_unfocus_field)
    gui_hooks.add_cards_will_add_note.append(_on_add_cards_will_add_note)
    gui_hooks.editor_did_init_buttons.append(_on_editor_did_init_buttons)
