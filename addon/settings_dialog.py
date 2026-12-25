"""Graphical settings dialog for Hitsuji Auto Audio with instant zh/en UI switching."""

from __future__ import annotations

import copy
import json
import os
import tempfile
import threading
from typing import Any, Optional

from aqt import mw
from aqt.qt import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    Qt,
)
from aqt.utils import showWarning, tooltip

from .config_manager import get_config, merge_rule_preset, save_config
from .engines import (
    CURATED_VOICES,
    CUSTOM_HTTP_PRESETS,
    ENGINE_CHOICES,
    fetch_edge_voices,
    fetch_voicevox_speakers,
)
from .i18n import LANGUAGE_CHOICES, engine_label, resolve_language, tr
from .service import audio_service
from .text_cleaner import clean_text_for_tts

_SAMPLE_TEXT = "ちょっと、そんなところで何をするつもり？"
_RELOAD_RESULT_CODE = 2


def _get_note_type_names() -> list[str]:
    if not mw or not mw.col:
        return ["Hitsuji-JP-Sentence"]
    names = sorted(mw.col.models.all_names())
    return names or ["Hitsuji-JP-Sentence"]


def _get_fields_for_note_type(name: str) -> list[str]:
    if not mw or not mw.col or not name:
        return []
    nt = mw.col.models.by_name(name)
    if not nt:
        return []
    return [str(f["name"]) for f in nt.get("flds", [])]


class _RuleEditDialog(QDialog):
    def __init__(
        self,
        parent: QWidget,
        rule: Optional[dict[str, Any]] = None,
        ui_lang: str = "en",
    ) -> None:
        super().__init__(parent)
        self._ui_lang = ui_lang
        self.setWindowTitle(
            tr("rule_dlg.title_edit", lang=ui_lang)
            if rule
            else tr("rule_dlg.title_add", lang=ui_lang)
        )
        self.setMinimumWidth(420)

        data = rule or {
            "enabled": True,
            "note_type": "Hitsuji-JP-Sentence",
            "source_field": "Expression",
            "target_field": "Audio",
            "engine": "",
            "voice": "",
        }

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.enabled_cb = QCheckBox(tr("rule_dlg.enabled", lang=ui_lang))
        self.enabled_cb.setChecked(bool(data.get("enabled", True)))
        form.addRow("", self.enabled_cb)

        self.note_type_combo = QComboBox()
        self.note_type_combo.setEditable(True)
        self.note_type_combo.addItems(_get_note_type_names())
        self.note_type_combo.setCurrentText(str(data.get("note_type", "")))
        form.addRow(tr("rule_dlg.note_type", lang=ui_lang), self.note_type_combo)

        self.source_combo = QComboBox()
        self.source_combo.setEditable(True)
        form.addRow(tr("rule_dlg.source_field", lang=ui_lang), self.source_combo)

        source_hint = QLabel(tr("rule_dlg.source_hint", lang=ui_lang))
        source_hint.setWordWrap(True)
        source_hint.setStyleSheet("color: gray; font-size: 11px;")
        form.addRow("", source_hint)

        self.target_combo = QComboBox()
        self.target_combo.setEditable(True)
        form.addRow(tr("rule_dlg.target_field", lang=ui_lang), self.target_combo)

        self.engine_combo = QComboBox()
        self.engine_combo.addItem(tr("rule_dlg.engine_default", lang=ui_lang), "")
        for eid, _default_label in ENGINE_CHOICES:
            self.engine_combo.addItem(engine_label(eid, lang=ui_lang), eid)
        cur_engine = str(data.get("engine", "") or "")
        idx = self.engine_combo.findData(cur_engine)
        if idx >= 0:
            self.engine_combo.setCurrentIndex(idx)
        form.addRow(tr("rule_dlg.engine_override", lang=ui_lang), self.engine_combo)

        self.voice_edit = QLineEdit(str(data.get("voice", "") or ""))
        self.voice_edit.setPlaceholderText(tr("rule_dlg.voice_placeholder", lang=ui_lang))
        form.addRow(tr("rule_dlg.voice_override", lang=ui_lang), self.voice_edit)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        cancel_btn = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        if cancel_btn is not None:
            cancel_btn.setText(tr("settings.cancel", lang=ui_lang))
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.note_type_combo.currentTextChanged.connect(self._refresh_fields)
        self._refresh_fields(self.note_type_combo.currentText(), init_data=data)

    def _refresh_fields(self, nt_name: str, init_data: Optional[dict[str, Any]] = None) -> None:
        fields = _get_fields_for_note_type(nt_name.strip())
        cur_src = str(init_data.get("source_field", "")) if init_data else self.source_combo.currentText()
        cur_dst = str(init_data.get("target_field", "")) if init_data else self.target_combo.currentText()
        self.source_combo.clear()
        self.target_combo.clear()
        self.source_combo.addItems(fields)
        self.target_combo.addItems(fields)
        self.source_combo.setCurrentText(cur_src)
        self.target_combo.setCurrentText(cur_dst)

    def _on_accept(self) -> None:
        if not self.note_type_combo.currentText().strip():
            showWarning(tr("rule_dlg.warn_note_type", lang=self._ui_lang), parent=self)
            return
        if not self.source_combo.currentText().strip() or not self.target_combo.currentText().strip():
            showWarning(tr("rule_dlg.warn_fields", lang=self._ui_lang), parent=self)
            return
        self.accept()

    def get_rule(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled_cb.isChecked(),
            "note_type": self.note_type_combo.currentText().strip(),
            "source_field": self.source_combo.currentText().strip(),
            "target_field": self.target_combo.currentText().strip(),
            "engine": str(self.engine_combo.currentData() or ""),
            "voice": self.voice_edit.text().strip(),
        }


class SettingsDialog(QDialog):
    def __init__(
        self,
        parent: Optional[QWidget] = None,
        initial_cfg: Optional[dict[str, Any]] = None,
        initial_tab: int = 0,
    ) -> None:
        super().__init__(parent or mw)
        self._cfg = copy.deepcopy(initial_cfg) if initial_cfg is not None else get_config()
        self._rules: list[dict[str, Any]] = copy.deepcopy(self._cfg.get("rules", []))
        self._ui_lang: str = resolve_language(str(self._cfg.get("ui_language", "auto")))
        self.reload_state: Optional[tuple[dict[str, Any], int]] = None

        self.setWindowTitle(tr("settings.title", lang=self._ui_lang))
        self.setMinimumSize(660, 530)

        root_layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_rules_tab(), tr("settings.tab_rules", lang=self._ui_lang))
        self.tabs.addTab(self._build_engines_tab(), tr("settings.tab_engines", lang=self._ui_lang))
        self.tabs.addTab(self._build_behavior_tab(), tr("settings.tab_behavior", lang=self._ui_lang))
        if 0 <= initial_tab < self.tabs.count():
            self.tabs.setCurrentIndex(initial_tab)
        root_layout.addWidget(self.tabs)

        # Bottom bar: language switcher on left, Save / Cancel on right
        bottom_row = QHBoxLayout()
        bottom_row.addWidget(QLabel(tr("settings.language", lang=self._ui_lang)))
        self.ui_lang_combo = QComboBox()
        for code, label in LANGUAGE_CHOICES:
            self.ui_lang_combo.addItem(label, code)
        cur_lang_setting = str(self._cfg.get("ui_language", "auto") or "auto").lower()
        lang_idx = self.ui_lang_combo.findData(cur_lang_setting)
        self.ui_lang_combo.setCurrentIndex(lang_idx if lang_idx >= 0 else 0)
        self.ui_lang_combo.currentIndexChanged.connect(self._on_language_changed)
        bottom_row.addWidget(self.ui_lang_combo)
        bottom_row.addStretch()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        save_btn = buttons.button(QDialogButtonBox.StandardButton.Save)
        cancel_btn = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        if save_btn is not None:
            save_btn.setText(tr("settings.save", lang=self._ui_lang))
        if cancel_btn is not None:
            cancel_btn.setText(tr("settings.cancel", lang=self._ui_lang))
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        bottom_row.addWidget(buttons)
        root_layout.addLayout(bottom_row)

    # ---------- Tab 1: Rules ----------
    def _build_rules_tab(self) -> QWidget:
        L = self._ui_lang
        widget = QWidget()
        layout = QVBoxLayout(widget)

        hint = QLabel(tr("rules.hint", lang=L))
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.rules_table = QTableWidget(0, 6)
        self.rules_table.setHorizontalHeaderLabels(
            [
                tr("rules.col_on", lang=L),
                tr("rules.col_note_type", lang=L),
                tr("rules.col_source", lang=L),
                tr("rules.col_target", lang=L),
                tr("rules.col_engine", lang=L),
                tr("rules.col_voice", lang=L),
            ]
        )
        self.rules_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.rules_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.rules_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        header = self.rules_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        for col in range(1, 6):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Stretch)
        self.rules_table.doubleClicked.connect(self._edit_selected_rule)
        layout.addWidget(self.rules_table)

        btn_row = QHBoxLayout()
        add_btn = QPushButton(tr("rules.add", lang=L))
        edit_btn = QPushButton(tr("rules.edit", lang=L))
        del_btn = QPushButton(tr("rules.delete", lang=L))
        add_btn.clicked.connect(self._add_rule)
        edit_btn.clicked.connect(self._edit_selected_rule)
        del_btn.clicked.connect(self._delete_selected_rule)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(edit_btn)
        btn_row.addWidget(del_btn)
        btn_row.addStretch()

        preset_btn = QPushButton(tr("rules.quick_presets", lang=L))
        preset_menu = QMenu(preset_btn)
        for label_key, keys in (
            ("rules.preset_hitsuji_jp_sentence", ["hitsuji_jp_sentence"]),
            ("rules.preset_hitsuji_jp", ["hitsuji_jp"]),
            ("rules.preset_hitsuji_en", ["hitsuji_en"]),
        ):
            act = preset_menu.addAction(tr(label_key, lang=L))
            act.triggered.connect(lambda _checked=False, ks=keys: self._apply_rule_preset(ks))
        preset_menu.addSeparator()
        all_act = preset_menu.addAction(tr("rules.preset_all_hitsuji", lang=L))
        all_act.triggered.connect(
            lambda _checked=False: self._apply_rule_preset(
                ["hitsuji_jp_sentence", "hitsuji_jp", "hitsuji_en"]
            )
        )
        preset_btn.setMenu(preset_menu)
        btn_row.addWidget(preset_btn)
        layout.addLayout(btn_row)

        self._reload_rules_table()
        return widget

    def _reload_rules_table(self) -> None:
        L = self._ui_lang
        default_mark = tr("rules.default_marker", lang=L)
        self.rules_table.setRowCount(len(self._rules))
        for row, rule in enumerate(self._rules):
            on_item = QTableWidgetItem("✓" if rule.get("enabled", True) else "—")
            on_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.rules_table.setItem(row, 0, on_item)
            self.rules_table.setItem(row, 1, QTableWidgetItem(str(rule.get("note_type", ""))))
            self.rules_table.setItem(row, 2, QTableWidgetItem(str(rule.get("source_field", ""))))
            self.rules_table.setItem(row, 3, QTableWidgetItem(str(rule.get("target_field", ""))))
            self.rules_table.setItem(row, 4, QTableWidgetItem(str(rule.get("engine", "") or default_mark)))
            self.rules_table.setItem(row, 5, QTableWidgetItem(str(rule.get("voice", "") or default_mark)))

    def _add_rule(self) -> None:
        dlg = _RuleEditDialog(self, ui_lang=self._ui_lang)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._rules.append(dlg.get_rule())
            self._reload_rules_table()

    def _edit_selected_rule(self) -> None:
        row = self.rules_table.currentRow()
        if row < 0 or row >= len(self._rules):
            return
        dlg = _RuleEditDialog(self, self._rules[row], ui_lang=self._ui_lang)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._rules[row] = dlg.get_rule()
            self._reload_rules_table()

    def _delete_selected_rule(self) -> None:
        row = self.rules_table.currentRow()
        if row < 0 or row >= len(self._rules):
            return
        self._rules.pop(row)
        self._reload_rules_table()

    def _apply_rule_preset(self, preset_keys: list[str]) -> None:
        L = self._ui_lang
        new_rules, added = merge_rule_preset(self._rules, preset_keys)
        if added > 0:
            self._rules = new_rules
            self._reload_rules_table()
            tooltip(tr("tip.preset_added", lang=L, count=added), parent=self, period=2500)
        else:
            tooltip(tr("tip.preset_exists", lang=L), parent=self, period=2000)

    # ---------- Tab 2: Engines ----------
    def _build_engines_tab(self) -> QWidget:
        L = self._ui_lang
        widget = QWidget()
        layout = QVBoxLayout(widget)

        top_form = QFormLayout()
        self.default_engine_combo = QComboBox()
        for eid, _default_label in ENGINE_CHOICES:
            self.default_engine_combo.addItem(engine_label(eid, lang=L), eid)
        cur_eid = str(self._cfg.get("default_engine", "edge"))
        idx = self.default_engine_combo.findData(cur_eid)
        if idx >= 0:
            self.default_engine_combo.setCurrentIndex(idx)
        top_form.addRow(tr("engines.default_engine", lang=L), self.default_engine_combo)
        layout.addLayout(top_form)

        self.engine_stack = QStackedWidget()
        self.engine_stack.addWidget(self._build_edge_panel())
        self.engine_stack.addWidget(self._build_voicevox_panel())
        self.engine_stack.addWidget(self._build_google_panel())
        self.engine_stack.addWidget(self._build_custom_http_panel())
        layout.addWidget(self.engine_stack)

        self.default_engine_combo.currentIndexChanged.connect(self.engine_stack.setCurrentIndex)
        self.engine_stack.setCurrentIndex(max(0, self.default_engine_combo.currentIndex()))

        test_row = QHBoxLayout()
        self.test_input = QLineEdit(_SAMPLE_TEXT)
        self.test_btn = QPushButton(tr("engines.test_btn", lang=L))
        self.test_btn.clicked.connect(self._on_test_audio)
        test_row.addWidget(QLabel(tr("engines.sample_label", lang=L)))
        test_row.addWidget(self.test_input, stretch=1)
        test_row.addWidget(self.test_btn)
        layout.addLayout(test_row)

        return widget

    def _build_edge_panel(self) -> QWidget:
        L = self._ui_lang
        panel = QWidget()
        form = QFormLayout(panel)
        edge_cfg = self._cfg.get("engines", {}).get("edge", {})

        voice_row = QHBoxLayout()
        self.edge_voice_combo = QComboBox()
        self.edge_voice_combo.setEditable(True)
        for v_id, v_label in CURATED_VOICES:
            self.edge_voice_combo.addItem(f"{v_label} ({v_id})", v_id)
        cur_voice = str(edge_cfg.get("voice", "ja-JP-NanamiNeural"))
        v_idx = self.edge_voice_combo.findData(cur_voice)
        if v_idx >= 0:
            self.edge_voice_combo.setCurrentIndex(v_idx)
        else:
            self.edge_voice_combo.setCurrentText(cur_voice)

        self.edge_refresh_btn = QPushButton(tr("engines.edge_refresh", lang=L))
        self.edge_refresh_btn.clicked.connect(self._on_fetch_edge_voices)
        voice_row.addWidget(self.edge_voice_combo, stretch=1)
        voice_row.addWidget(self.edge_refresh_btn)
        form.addRow(tr("engines.edge_voice", lang=L), voice_row)

        self.edge_rate_spin = QSpinBox()
        self.edge_rate_spin.setRange(-50, 100)
        self.edge_rate_spin.setSuffix("%")
        raw_rate = str(edge_cfg.get("rate", "+0%")).replace("%", "").replace("+", "")
        try:
            self.edge_rate_spin.setValue(int(raw_rate))
        except ValueError:
            self.edge_rate_spin.setValue(0)
        form.addRow(tr("engines.edge_rate", lang=L), self.edge_rate_spin)

        self.edge_pitch_spin = QSpinBox()
        self.edge_pitch_spin.setRange(-50, 50)
        self.edge_pitch_spin.setSuffix("Hz")
        raw_pitch = str(edge_cfg.get("pitch", "+0Hz")).replace("Hz", "").replace("+", "")
        try:
            self.edge_pitch_spin.setValue(int(raw_pitch))
        except ValueError:
            self.edge_pitch_spin.setValue(0)
        form.addRow(tr("engines.edge_pitch", lang=L), self.edge_pitch_spin)

        note = QLabel(tr("engines.edge_note", lang=L))
        note.setWordWrap(True)
        form.addRow("", note)
        return panel

    def _build_voicevox_panel(self) -> QWidget:
        L = self._ui_lang
        panel = QWidget()
        form = QFormLayout(panel)
        vv_cfg = self._cfg.get("engines", {}).get("voicevox", {})

        self.vv_url_edit = QLineEdit(str(vv_cfg.get("base_url", "http://127.0.0.1:50021")))
        form.addRow(tr("engines.vv_url", lang=L), self.vv_url_edit)

        spk_row = QHBoxLayout()
        self.vv_speaker_combo = QComboBox()
        self.vv_speaker_combo.setEditable(True)
        cur_sid = int(vv_cfg.get("speaker_id", 1))
        self.vv_speaker_combo.addItem(tr("engines.vv_speaker_fallback", lang=L, sid=cur_sid), cur_sid)
        self.vv_fetch_btn = QPushButton(tr("engines.vv_fetch", lang=L))
        self.vv_fetch_btn.clicked.connect(self._on_fetch_voicevox_speakers)
        spk_row.addWidget(self.vv_speaker_combo, stretch=1)
        spk_row.addWidget(self.vv_fetch_btn)
        form.addRow(tr("engines.vv_speaker", lang=L), spk_row)

        self.vv_speed_spin = QDoubleSpinBox()
        self.vv_speed_spin.setRange(0.5, 2.0)
        self.vv_speed_spin.setSingleStep(0.05)
        self.vv_speed_spin.setValue(float(vv_cfg.get("speed_scale", 1.0)))
        form.addRow(tr("engines.vv_speed", lang=L), self.vv_speed_spin)

        self.vv_pitch_spin = QDoubleSpinBox()
        self.vv_pitch_spin.setRange(-0.15, 0.15)
        self.vv_pitch_spin.setSingleStep(0.01)
        self.vv_pitch_spin.setValue(float(vv_cfg.get("pitch_scale", 0.0)))
        form.addRow(tr("engines.vv_pitch", lang=L), self.vv_pitch_spin)

        note = QLabel(tr("engines.vv_note", lang=L))
        note.setWordWrap(True)
        form.addRow("", note)
        return panel

    def _build_google_panel(self) -> QWidget:
        L = self._ui_lang
        panel = QWidget()
        form = QFormLayout(panel)
        g_cfg = self._cfg.get("engines", {}).get("google", {})

        self.google_lang_combo = QComboBox()
        self.google_lang_combo.setEditable(True)
        self.google_lang_combo.addItems(["ja", "en", "zh-CN", "zh-TW", "ko", "fr", "de", "es"])
        self.google_lang_combo.setCurrentText(str(g_cfg.get("lang", "ja")))
        form.addRow(tr("engines.google_lang", lang=L), self.google_lang_combo)

        note = QLabel(tr("engines.google_note", lang=L))
        note.setWordWrap(True)
        form.addRow("", note)
        return panel

    def _build_custom_http_panel(self) -> QWidget:
        L = self._ui_lang
        panel = QWidget()
        form = QFormLayout(panel)
        c_cfg = self._cfg.get("engines", {}).get("custom_http", {})

        preset_row = QHBoxLayout()
        self.custom_preset_combo = QComboBox()
        for preset_key in CUSTOM_HTTP_PRESETS.keys():
            self.custom_preset_combo.addItem(tr(f"preset.{preset_key}", lang=L), preset_key)
        apply_btn = QPushButton(tr("engines.custom_apply", lang=L))
        apply_btn.clicked.connect(self._on_apply_custom_preset)
        preset_row.addWidget(self.custom_preset_combo, stretch=1)
        preset_row.addWidget(apply_btn)
        form.addRow(tr("engines.custom_preset", lang=L), preset_row)

        self.custom_method_combo = QComboBox()
        self.custom_method_combo.addItems(["GET", "POST"])
        self.custom_method_combo.setCurrentText(str(c_cfg.get("method", "GET")).upper())
        form.addRow(tr("engines.custom_method", lang=L), self.custom_method_combo)

        self.custom_url_edit = QLineEdit(str(c_cfg.get("url", "")))
        form.addRow(tr("engines.custom_url", lang=L), self.custom_url_edit)

        self.custom_lang_edit = QLineEdit(str(c_cfg.get("lang", "ja")))
        form.addRow(tr("engines.custom_lang", lang=L), self.custom_lang_edit)

        self.custom_body_edit = QPlainTextEdit(str(c_cfg.get("body_template", "")))
        self.custom_body_edit.setFixedHeight(85)
        form.addRow(tr("engines.custom_body", lang=L), self.custom_body_edit)

        self.custom_headers_edit = QPlainTextEdit(str(c_cfg.get("headers_json", "{}")))
        self.custom_headers_edit.setFixedHeight(55)
        form.addRow(tr("engines.custom_headers", lang=L), self.custom_headers_edit)

        self.custom_fmt_combo = QComboBox()
        self.custom_fmt_combo.addItems(["auto", "wav", "mp3", "ogg", "flac"])
        self.custom_fmt_combo.setCurrentText(str(c_cfg.get("response_format", "auto")))
        form.addRow(tr("engines.custom_format", lang=L), self.custom_fmt_combo)

        hint = QLabel(tr("engines.custom_hint", lang=L))
        hint.setWordWrap(True)
        form.addRow("", hint)
        return panel

    # ---------- Tab 3: Behavior ----------
    def _build_behavior_tab(self) -> QWidget:
        L = self._ui_lang
        widget = QWidget()
        form = QFormLayout(widget)

        self.enabled_cb = QCheckBox(tr("behavior.enabled", lang=L))
        self.enabled_cb.setChecked(bool(self._cfg.get("enabled", True)))
        form.addRow("", self.enabled_cb)

        self.unfocus_cb = QCheckBox(tr("behavior.unfocus", lang=L))
        self.unfocus_cb.setChecked(bool(self._cfg.get("trigger_on_unfocus", True)))
        form.addRow("", self.unfocus_cb)

        self.add_cb = QCheckBox(tr("behavior.add", lang=L))
        self.add_cb.setChecked(bool(self._cfg.get("trigger_on_add", True)))
        form.addRow("", self.add_cb)

        self.conservative_cb = QCheckBox(tr("behavior.conservative", lang=L))
        self.conservative_cb.setChecked(bool(self._cfg.get("conservative_mode", True)))
        form.addRow("", self.conservative_cb)

        self.autoplay_unfocus_cb = QCheckBox(tr("behavior.autoplay_unfocus", lang=L))
        self.autoplay_unfocus_cb.setChecked(bool(self._cfg.get("auto_play_on_unfocus", False)))
        form.addRow("", self.autoplay_unfocus_cb)

        self.autoplay_manual_cb = QCheckBox(tr("behavior.autoplay_manual", lang=L))
        self.autoplay_manual_cb.setChecked(bool(self._cfg.get("auto_play_on_manual", True)))
        form.addRow("", self.autoplay_manual_cb)

        self.furigana_combo = QComboBox()
        self.furigana_combo.addItem(tr("behavior.furigana_kanji", lang=L), "kanji")
        self.furigana_combo.addItem(tr("behavior.furigana_reading", lang=L), "reading")
        f_idx = self.furigana_combo.findData(str(self._cfg.get("furigana_mode", "kanji")))
        if f_idx >= 0:
            self.furigana_combo.setCurrentIndex(f_idx)
        form.addRow(tr("behavior.furigana", lang=L), self.furigana_combo)

        self.shortcut_edit = QLineEdit(str(self._cfg.get("manual_shortcut", "Ctrl+Shift+G")))
        form.addRow(tr("behavior.shortcut", lang=L), self.shortcut_edit)

        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(3, 60)
        self.timeout_spin.setSuffix(" s")
        self.timeout_spin.setValue(int(self._cfg.get("timeout_seconds", 12)))
        form.addRow(tr("behavior.timeout", lang=L), self.timeout_spin)

        restart_note = QLabel(tr("behavior.restart_note", lang=L))
        restart_note.setWordWrap(True)
        form.addRow("", restart_note)
        return widget

    # ---------- Helpers ----------
    def _current_edge_voice(self) -> str:
        data = self.edge_voice_combo.currentData()
        text = self.edge_voice_combo.currentText().strip()
        if data and text == self.edge_voice_combo.itemText(self.edge_voice_combo.currentIndex()):
            return str(data)
        return text

    def _current_vv_speaker_id(self) -> int:
        data = self.vv_speaker_combo.currentData()
        if isinstance(data, int) and self.vv_speaker_combo.currentText() == self.vv_speaker_combo.itemText(
            self.vv_speaker_combo.currentIndex()
        ):
            return data
        text = self.vv_speaker_combo.currentText().strip()
        try:
            return int(text)
        except ValueError:
            return 1

    def _collect_config(self) -> dict[str, Any]:
        rate_val = self.edge_rate_spin.value()
        pitch_val = self.edge_pitch_spin.value()
        return {
            "enabled": self.enabled_cb.isChecked(),
            "ui_language": str(self.ui_lang_combo.currentData() or "auto"),
            "trigger_on_unfocus": self.unfocus_cb.isChecked(),
            "trigger_on_add": self.add_cb.isChecked(),
            "conservative_mode": self.conservative_cb.isChecked(),
            "auto_play_on_unfocus": self.autoplay_unfocus_cb.isChecked(),
            "auto_play_on_manual": self.autoplay_manual_cb.isChecked(),
            "furigana_mode": str(self.furigana_combo.currentData() or "kanji"),
            "manual_shortcut": self.shortcut_edit.text().strip() or "Ctrl+Shift+G",
            "timeout_seconds": self.timeout_spin.value(),
            "default_engine": str(self.default_engine_combo.currentData() or "edge"),
            "engines": {
                "edge": {
                    "voice": self._current_edge_voice() or "ja-JP-NanamiNeural",
                    "rate": f"{rate_val:+d}%",
                    "pitch": f"{pitch_val:+d}Hz",
                },
                "voicevox": {
                    "base_url": self.vv_url_edit.text().strip() or "http://127.0.0.1:50021",
                    "speaker_id": self._current_vv_speaker_id(),
                    "speed_scale": round(self.vv_speed_spin.value(), 2),
                    "pitch_scale": round(self.vv_pitch_spin.value(), 2),
                },
                "google": {
                    "lang": self.google_lang_combo.currentText().strip() or "ja",
                },
                "custom_http": {
                    "method": self.custom_method_combo.currentText().strip().upper(),
                    "url": self.custom_url_edit.text().strip(),
                    "lang": self.custom_lang_edit.text().strip() or "ja",
                    "body_template": self.custom_body_edit.toPlainText(),
                    "headers_json": self.custom_headers_edit.toPlainText().strip() or "{}",
                    "response_format": self.custom_fmt_combo.currentText().strip() or "auto",
                },
            },
            "rules": copy.deepcopy(self._rules),
        }

    def _on_language_changed(self) -> None:
        self.reload_state = (self._collect_config(), self.tabs.currentIndex())
        self.done(_RELOAD_RESULT_CODE)

    def _on_apply_custom_preset(self) -> None:
        preset_key = str(self.custom_preset_combo.currentData() or "")
        preset = CUSTOM_HTTP_PRESETS.get(preset_key)
        if not preset:
            return
        self.custom_method_combo.setCurrentText(preset["method"])
        self.custom_url_edit.setText(preset["url"])
        self.custom_lang_edit.setText(preset["lang"])
        self.custom_body_edit.setPlainText(preset["body_template"])
        self.custom_headers_edit.setPlainText(preset["headers_json"])
        self.custom_fmt_combo.setCurrentText(preset["response_format"])

    def _on_fetch_edge_voices(self) -> None:
        L = self._ui_lang
        self.edge_refresh_btn.setEnabled(False)
        self.edge_refresh_btn.setText(tr("engines.loading", lang=L))
        current = self._current_edge_voice()

        def _worker() -> None:
            try:
                voices = fetch_edge_voices(timeout=float(self.timeout_spin.value()))
                err: Optional[Exception] = None
            except Exception as exc:  # noqa: BLE001
                voices = []
                err = exc

            def _done() -> None:
                self.edge_refresh_btn.setEnabled(True)
                self.edge_refresh_btn.setText(tr("engines.edge_refresh", lang=L))
                if err is not None:
                    showWarning(str(err), parent=self)
                    return
                self.edge_voice_combo.clear()
                for v_id, v_label in voices:
                    self.edge_voice_combo.addItem(v_label, v_id)
                idx = self.edge_voice_combo.findData(current)
                if idx >= 0:
                    self.edge_voice_combo.setCurrentIndex(idx)
                else:
                    self.edge_voice_combo.setCurrentText(current)
                tooltip(tr("tip.voices_loaded", lang=L, count=len(voices)), parent=self, period=2000)

            mw.taskman.run_on_main(_done)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_fetch_voicevox_speakers(self) -> None:
        L = self._ui_lang
        self.vv_fetch_btn.setEnabled(False)
        self.vv_fetch_btn.setText(tr("engines.loading", lang=L))
        base_url = self.vv_url_edit.text().strip()
        cur_sid = self._current_vv_speaker_id()

        def _worker() -> None:
            try:
                speakers = fetch_voicevox_speakers(base_url, timeout=5.0)
                err: Optional[Exception] = None
            except Exception as exc:  # noqa: BLE001
                speakers = []
                err = exc

            def _done() -> None:
                self.vv_fetch_btn.setEnabled(True)
                self.vv_fetch_btn.setText(tr("engines.vv_fetch", lang=L))
                if err is not None:
                    showWarning(str(err), parent=self)
                    return
                self.vv_speaker_combo.clear()
                for sid, label in speakers:
                    self.vv_speaker_combo.addItem(label, sid)
                idx = self.vv_speaker_combo.findData(cur_sid)
                if idx >= 0:
                    self.vv_speaker_combo.setCurrentIndex(idx)
                tooltip(tr("tip.speakers_loaded", lang=L, count=len(speakers)), parent=self, period=2000)

            mw.taskman.run_on_main(_done)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_test_audio(self) -> None:
        L = self._ui_lang
        cfg = self._collect_config()
        engine_id = cfg["default_engine"]
        engine_opts = cfg["engines"][engine_id]
        text = clean_text_for_tts(self.test_input.text(), cfg["furigana_mode"])
        if not text:
            showWarning(tr("engines.test_empty", lang=L), parent=self)
            return

        self.test_btn.setEnabled(False)
        self.test_btn.setText(tr("engines.synthesizing", lang=L))

        def _done(result: Any, err: Optional[Exception]) -> None:
            def _on_main() -> None:
                self.test_btn.setEnabled(True)
                self.test_btn.setText(tr("engines.test_btn", lang=L))
                if err is not None or result is None:
                    showWarning(tr("engines.test_failed", lang=L, error=err), parent=self)
                    return
                if not mw or not mw.col:
                    return

                suffix = f".{result.ext}"
                fd, tmp_path = tempfile.mkstemp(prefix="hitsuji_tts_test_", suffix=suffix)
                try:
                    with os.fdopen(fd, "wb") as fp:
                        fp.write(result.data)
                    from aqt.sound import av_player

                    av_player.play_file(tmp_path)
                except Exception as play_err:  # noqa: BLE001
                    showWarning(tr("engines.play_failed", lang=L, error=play_err), parent=self)

            mw.taskman.run_on_main(_on_main)

        audio_service.synthesize_async(
            engine_id, engine_opts, text, float(cfg["timeout_seconds"]), _done
        )

    def _on_save(self) -> None:
        L = self._ui_lang
        cfg = self._collect_config()
        try:
            parsed_headers = json.loads(cfg["engines"]["custom_http"]["headers_json"])
            if not isinstance(parsed_headers, dict):
                raise ValueError("Headers JSON must be a JSON object ({...}).")
        except Exception as err:  # noqa: BLE001
            showWarning(tr("engines.custom_headers_invalid", lang=L, error=err), parent=self)
            return

        save_config(cfg)
        try:
            from . import refresh_ui_language

            refresh_ui_language()
        except Exception:
            pass
        tooltip(tr("tip.saved", lang=L), period=2000)
        self.accept()


def open_settings_dialog() -> None:
    pending_cfg: Optional[dict[str, Any]] = None
    pending_tab = 0
    while True:
        dlg = SettingsDialog(mw, initial_cfg=pending_cfg, initial_tab=pending_tab)
        result = dlg.exec()
        if result == _RELOAD_RESULT_CODE and dlg.reload_state is not None:
            pending_cfg, pending_tab = dlg.reload_state
            continue
        break
