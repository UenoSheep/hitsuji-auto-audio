"""Browser batch audio generation with progress dialog, cancel support, and summary."""

from __future__ import annotations

import threading
from typing import Any

from aqt import gui_hooks, mw
from aqt.browser import Browser
from aqt.qt import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QMenu,
    QProgressDialog,
    Qt,
    QVBoxLayout,
)
from aqt.utils import showInfo, tooltip

from .config_manager import find_matching_rules, get_config, resolve_engine_settings
from .i18n import tr
from .service import (
    apply_sound_to_field,
    audio_service,
    extract_source_text,
    find_existing_cached_file,
    find_field_index,
    get_note_type_name,
)
from .text_cleaner import has_sound


class _BatchConfirmDialog(QDialog):
    def __init__(self, parent: Any, note_count: int, rule_count: int, default_conservative: bool) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("batch.title"))
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        info = QLabel(tr("batch.info", note_count=note_count, rule_count=rule_count))
        info.setWordWrap(True)
        layout.addWidget(info)

        self.overwrite_cb = QCheckBox(tr("batch.overwrite"))
        self.overwrite_cb.setChecked(not default_conservative)
        layout.addWidget(self.overwrite_cb)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        ok_btn = buttons.button(QDialogButtonBox.StandardButton.Ok)
        cancel_btn = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        if cancel_btn is not None:
            cancel_btn.setText(tr("batch.cancel"))
        if ok_btn is not None:
            ok_btn.setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


def run_batch_for_browser(browser: Browser) -> None:
    if not mw or not mw.col:
        return
    nids = list(browser.selectedNotes())
    if not nids:
        tooltip(tr("tip.select_notes"), period=2500)
        return

    cfg = get_config()
    rules = [r for r in cfg.get("rules", []) if isinstance(r, dict) and r.get("enabled", True)]
    if not rules:
        showInfo(
            tr("batch.no_rules"),
            parent=browser,
            title=tr("batch.progress_title"),
        )
        return

    dlg = _BatchConfirmDialog(
        browser,
        note_count=len(nids),
        rule_count=len(rules),
        default_conservative=bool(cfg.get("conservative_mode", True)),
    )
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return

    overwrite = dlg.overwrite_cb.isChecked()
    furigana_mode = str(cfg.get("furigana_mode", "kanji"))
    timeout = float(cfg.get("timeout_seconds", 12))
    media_dir = mw.col.media.dir()

    # Collect pure-Python job items on the MAIN thread (never read mw.col in worker thread).
    jobs: list[tuple[int, int, str, str, dict[str, Any]]] = []
    skipped = 0
    for nid in nids:
        note = mw.col.get_note(nid)
        nt_name = get_note_type_name(note)
        matched = find_matching_rules(cfg, nt_name)
        if not matched:
            skipped += 1
            continue
        for rule in matched:
            dst_idx = find_field_index(note, str(rule["target_field"]))
            if dst_idx is None:
                skipped += 1
                continue
            if not overwrite and has_sound(note.fields[dst_idx]):
                skipped += 1
                continue
            cleaned = extract_source_text(note, str(rule["source_field"]), furigana_mode)
            if not cleaned:
                skipped += 1
                continue
            engine_id, engine_opts = resolve_engine_settings(cfg, rule)
            jobs.append((nid, dst_idx, cleaned, engine_id, engine_opts))

    if not jobs:
        showInfo(
            tr("batch.nothing", skipped=skipped),
            parent=browser,
            title=tr("batch.progress_title"),
        )
        return

    progress = QProgressDialog(
        tr("batch.generating"), tr("batch.cancel"), 0, len(jobs), browser
    )
    progress.setWindowTitle(tr("batch.progress_title"))
    progress.setWindowModality(Qt.WindowModality.WindowModal)
    progress.setMinimumDuration(0)
    progress.setValue(0)

    cancel_event = threading.Event()
    progress.canceled.connect(cancel_event.set)

    def _worker() -> None:
        generated_payloads: list[tuple[int, int, str, str, dict[str, Any], Any]] = []
        failed = 0
        errors: list[str] = []

        for idx, (nid, dst_idx, cleaned, engine_id, engine_opts) in enumerate(jobs, start=1):
            if cancel_event.is_set():
                break

            try:
                cached = find_existing_cached_file(media_dir, engine_id, engine_opts, cleaned)
                if cached:
                    generated_payloads.append((nid, dst_idx, cleaned, engine_id, engine_opts, cached))
                else:
                    res = audio_service.synthesize_sync(
                        engine_id, engine_opts, cleaned, timeout=timeout
                    )
                    generated_payloads.append((nid, dst_idx, cleaned, engine_id, engine_opts, res))
            except Exception as err:  # noqa: BLE001
                failed += 1
                if len(errors) < 5:
                    errors.append(str(err))

            def _update_bar(step: int = idx, preview: str = cleaned[:24]) -> None:
                if not cancel_event.is_set():
                    progress.setLabelText(
                        tr("batch.progress_item", step=step, total=len(jobs), preview=preview)
                    )
                    progress.setValue(step)

            mw.taskman.run_on_main(_update_bar)

        def _commit_on_main() -> None:
            progress.close()
            if not mw or not mw.col:
                return
            generated = 0
            notes_to_update: dict[int, Any] = {}
            for nid, dst_idx, cleaned, engine_id, engine_opts, payload in generated_payloads:
                note = notes_to_update.get(nid)
                if note is None:
                    note = mw.col.get_note(nid)
                if isinstance(payload, str):
                    filename = payload
                else:
                    filename = audio_service.save_to_media(
                        mw.col, engine_id, engine_opts, cleaned, payload
                    )
                updated = apply_sound_to_field(
                    note.fields[dst_idx], filename, overwrite=overwrite
                )
                if updated is not None:
                    note.fields[dst_idx] = updated
                    notes_to_update[nid] = note
                    generated += 1

            for note in notes_to_update.values():
                mw.col.update_note(note)

            if generated:
                browser.model.reset()

            status = tr("batch.status_cancelled") if cancel_event.is_set() else tr("batch.status_complete")
            msg = tr(
                "batch.summary",
                status=status,
                generated=generated,
                skipped=skipped,
                failed=failed,
            )
            if errors:
                msg += tr("batch.sample_errors", errors="\n- ".join(errors))
            showInfo(msg, parent=browser, title=tr("batch.progress_title"))

        mw.taskman.run_on_main(_commit_on_main)

    thread = threading.Thread(target=_worker, name="hitsuji-tts-batch", daemon=True)
    thread.start()


def _on_browser_menus_did_init(browser: Browser) -> None:
    edit_menu = getattr(browser.form, "menuEdit", None)
    if edit_menu is not None:
        action = edit_menu.addAction(tr("menu.browser_edit"))
        action.triggered.connect(lambda: run_batch_for_browser(browser))


def _on_browser_context_menu(browser: Browser, menu: QMenu) -> None:
    action = menu.addAction(tr("menu.browser_context"))
    action.triggered.connect(lambda: run_batch_for_browser(browser))


def register_browser_hooks() -> None:
    gui_hooks.browser_menus_did_init.append(_on_browser_menus_did_init)
    gui_hooks.browser_will_show_context_menu.append(_on_browser_context_menu)
