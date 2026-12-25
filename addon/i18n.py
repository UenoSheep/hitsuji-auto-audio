"""Built-in bilingual (Simplified Chinese / English) localization for Hitsuji Auto Audio."""

from __future__ import annotations

from typing import Any, Optional

from .config_manager import get_config

LANGUAGE_CHOICES: list[tuple[str, str]] = [
    ("auto", "自动跟随 Anki / Follow Anki"),
    ("zh", "简体中文"),
    ("en", "English"),
]

TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        # Menus & toolbar
        "menu.settings": "Hitsuji Auto Audio Settings...",
        "menu.browser_edit": "Hitsuji Auto Audio: Generate Audio for Selected Notes...",
        "menu.browser_context": "Hitsuji Auto Audio: Generate Audio",
        "editor.button_tip": "Hitsuji Auto Audio: Generate / Regenerate Audio ({shortcut})",
        "editor.button_tip_no_key": "Hitsuji Auto Audio: Generate / Regenerate Audio",
        # Tooltips / runtime messages
        "tip.added": "Hitsuji Auto Audio: Added [{field}]",
        "tip.skipped": "Hitsuji Auto Audio: skipped ({error})",
        "tip.no_rule": (
            "Hitsuji Auto Audio: No rule configured for '{note_type}'. "
            "Add one in Tools -> Hitsuji Auto Audio Settings."
        ),
        "tip.empty_source": "Hitsuji Auto Audio: Source field is empty.",
        "tip.generating": "Hitsuji Auto Audio: Generating audio...",
        "tip.updated": "Hitsuji Auto Audio: Audio updated.",
        "tip.error": "Hitsuji Auto Audio error: {error}",
        "tip.unknown_error": "Unknown TTS error",
        "tip.saved": "Hitsuji Auto Audio settings saved.",
        "tip.select_notes": "Hitsuji Auto Audio: Select one or more notes first.",
        "tip.voices_loaded": "Loaded {count} Edge TTS voices.",
        "tip.speakers_loaded": "Loaded {count} VOICEVOX speakers.",
        "tip.preset_added": "Added {count} preset rule(s). Click Save to persist.",
        "tip.preset_exists": "All selected preset rules already exist.",
        # Engines
        "engine.edge": "Edge TTS (Default / Free)",
        "engine.voicevox": "VOICEVOX (Local)",
        "engine.google": "Google TTS (Fallback)",
        "engine.custom_http": "Custom HTTP / GPT-SoVITS",
        # Batch dialog
        "batch.title": "Hitsuji Auto Audio — Batch Generate",
        "batch.progress_title": "Hitsuji Auto Audio",
        "batch.info": (
            "Selected notes: <b>{note_count}</b><br>"
            "Active rules: <b>{rule_count}</b><br><br>"
            "Only notes matching a configured rule with non-empty source text will be processed."
        ),
        "batch.overwrite": "Overwrite existing audio (ignore conservative mode)",
        "batch.no_rules": "No active rules configured. Open Tools -> Hitsuji Auto Audio Settings first.",
        "batch.nothing": "Nothing to generate.\nSkipped: {skipped}",
        "batch.generating": "Generating audio...",
        "batch.cancel": "Cancel",
        "batch.progress_item": "Generating ({step}/{total}): {preview}",
        "batch.status_cancelled": "Cancelled",
        "batch.status_complete": "Complete",
        "batch.summary": (
            "Batch generation {status}.\n\n"
            "Generated: {generated}\n"
            "Skipped: {skipped}\n"
            "Failed: {failed}"
        ),
        "batch.sample_errors": "\n\nSample errors:\n- {errors}",
        # Settings dialog
        "settings.title": "Hitsuji Auto Audio — Settings",
        "settings.tab_rules": "Rules",
        "settings.tab_engines": "Engines & Voice",
        "settings.tab_behavior": "Behavior",
        "settings.language": "Language:",
        "settings.save": "Save",
        "settings.cancel": "Cancel",
        # Rules tab
        "rules.hint": (
            "Map any note type's source text field to its target audio field. "
            "Leave Engine/Voice blank to inherit the default engine settings."
        ),
        "rules.col_on": "On",
        "rules.col_note_type": "Note Type",
        "rules.col_source": "Source Field",
        "rules.col_target": "Target Field",
        "rules.col_engine": "Engine",
        "rules.col_voice": "Voice / Lang",
        "rules.default_marker": "(default)",
        "rules.add": "Add Rule",
        "rules.edit": "Edit",
        "rules.delete": "Delete",
        "rules.quick_presets": "Quick Presets",
        "rules.preset_hitsuji_jp_sentence": "Hitsuji-JP-Sentence (Expression → Audio)",
        "rules.preset_hitsuji_jp": "Hitsuji-JP v2.0 (Word + Sentence)",
        "rules.preset_hitsuji_en": "Hitsuji-EN v2.0 (Word + Sentence, Edge EN)",
        "rules.preset_all_hitsuji": "Add All Hitsuji v2.0 Presets",
        # Rule edit dialog
        "rule_dlg.title_add": "Add Rule",
        "rule_dlg.title_edit": "Edit Rule",
        "rule_dlg.enabled": "Enabled",
        "rule_dlg.note_type": "Note Type:",
        "rule_dlg.source_field": "Source Field:",
        "rule_dlg.source_hint": "Tip: Separate fallback fields with | (e.g. SentenceFurigana | Sentence). Uses the first non-empty field.",
        "rule_dlg.target_field": "Target Audio Field:",
        "rule_dlg.engine_override": "Engine Override:",
        "rule_dlg.engine_default": "(Use default engine)",
        "rule_dlg.voice_override": "Voice / Lang Override:",
        "rule_dlg.voice_placeholder": "Optional (e.g. en-US-AriaNeural / ja / 3)",
        "rule_dlg.warn_note_type": "Note Type is required.",
        "rule_dlg.warn_fields": "Source Field and Target Audio Field are required.",
        # Engines tab
        "engines.default_engine": "Default Engine:",
        "engines.sample_label": "Sample:",
        "engines.test_btn": "Test & Play",
        "engines.synthesizing": "Synthesizing...",
        "engines.loading": "Loading...",
        "engines.test_empty": "Enter some sample text to test.",
        "engines.test_failed": "Test failed:\n{error}",
        "engines.play_failed": "Playback failed:\n{error}",
        "engines.edge_voice": "Voice:",
        "engines.edge_refresh": "Refresh Online Voices",
        "engines.edge_rate": "Speech Rate:",
        "engines.edge_pitch": "Pitch:",
        "engines.edge_note": (
            "Edge TTS is free, requires no API key, and works out of the box. "
            "Requires an internet connection when generating new audio."
        ),
        "engines.vv_url": "Base URL:",
        "engines.vv_speaker": "Speaker:",
        "engines.vv_speaker_fallback": "Speaker ID {sid}",
        "engines.vv_fetch": "Fetch Speakers",
        "engines.vv_speed": "Speed Scale:",
        "engines.vv_pitch": "Pitch Scale:",
        "engines.vv_note": "Start the local VOICEVOX application before fetching speakers or generating audio.",
        "engines.google_lang": "Language Code:",
        "engines.google_note": "Simple free fallback endpoint. Long sentences are automatically split at punctuation.",
        "engines.custom_preset": "Preset:",
        "engines.custom_apply": "Apply Preset",
        "engines.custom_method": "Method:",
        "engines.custom_url": "URL Template:",
        "engines.custom_lang": "{lang} Value:",
        "engines.custom_body": "POST JSON Body:",
        "engines.custom_headers": "Headers JSON:",
        "engines.custom_format": "Response Format:",
        "engines.custom_hint": (
            "Use {text} and {lang} placeholders. "
            "Great for local GPT-SoVITS voice servers or OpenAI-compatible TTS APIs."
        ),
        "engines.custom_headers_invalid": "Invalid Custom HTTP Headers JSON:\n{error}",
        "preset.GPT-SoVITS v2 (GET)": "GPT-SoVITS v2 (GET)",
        "preset.GPT-SoVITS v2 (POST JSON)": "GPT-SoVITS v2 (POST JSON)",
        "preset.OpenAI-compatible /v1/audio/speech": "OpenAI-compatible /v1/audio/speech",
        # Behavior tab
        "behavior.enabled": "Enable Hitsuji Auto Audio",
        "behavior.unfocus": "Auto-generate when leaving source field (unfocus)",
        "behavior.add": "Fallback auto-generate when clicking Add Card",
        "behavior.conservative": "Conservative mode (auto triggers skip fields with existing audio)",
        "behavior.autoplay_unfocus": "Auto-play audio after unfocus generation",
        "behavior.autoplay_manual": "Auto-play audio after manual regenerate button/shortcut",
        "behavior.furigana": "Furigana Handling:",
        "behavior.furigana_kanji": "Kanji sentence — strip [kana] for natural prosody (Recommended)",
        "behavior.furigana_reading": "Reading — prefer explicit [kana] / <rt> readings",
        "behavior.shortcut": "Manual Shortcut:",
        "behavior.timeout": "Network Timeout:",
        "behavior.restart_note": "Changing the manual shortcut takes full effect after restarting Anki.",
    },
    "zh": {
        # 菜单与工具栏
        "menu.settings": "Hitsuji Auto Audio 设置...",
        "menu.browser_edit": "Hitsuji Auto Audio：为选中笔记批量生成语音...",
        "menu.browser_context": "Hitsuji Auto Audio：批量生成语音",
        "editor.button_tip": "Hitsuji Auto Audio：生成 / 重新生成语音 ({shortcut})",
        "editor.button_tip_no_key": "Hitsuji Auto Audio：生成 / 重新生成语音",
        # 提示信息
        "tip.added": "Hitsuji Auto Audio：已填入 [{field}]",
        "tip.skipped": "Hitsuji Auto Audio：已跳过（{error}）",
        "tip.no_rule": (
            "Hitsuji Auto Audio：当前笔记类型「{note_type}」没有配置规则。"
            "请在「工具 → Hitsuji Auto Audio 设置」中添加。"
        ),
        "tip.empty_source": "Hitsuji Auto Audio：来源字段为空。",
        "tip.generating": "Hitsuji Auto Audio：正在生成语音...",
        "tip.updated": "Hitsuji Auto Audio：语音已更新。",
        "tip.error": "Hitsuji Auto Audio 出错：{error}",
        "tip.unknown_error": "未知 TTS 错误",
        "tip.saved": "Hitsuji Auto Audio 设置已保存。",
        "tip.select_notes": "Hitsuji Auto Audio：请先选中至少一条笔记。",
        "tip.voices_loaded": "已加载 {count} 个 Edge TTS 声线。",
        "tip.speakers_loaded": "已加载 {count} 个 VOICEVOX 角色声线。",
        "tip.preset_added": "已添加 {count} 条预设规则，记得点击右下角「保存」生效。",
        "tip.preset_exists": "所选预设规则已全部存在，无需重复添加。",
        # 语音引擎
        "engine.edge": "Edge TTS（默认 / 免费免 Key）",
        "engine.voicevox": "VOICEVOX（本地离线）",
        "engine.google": "Google TTS（免费备用）",
        "engine.custom_http": "自定义 HTTP / GPT-SoVITS",
        # 批量弹窗
        "batch.title": "Hitsuji Auto Audio — 批量生成语音",
        "batch.progress_title": "Hitsuji Auto Audio",
        "batch.info": (
            "已选中笔记：<b>{note_count}</b><br>"
            "已启用规则：<b>{rule_count}</b><br><br>"
            "仅会处理匹配规则且来源字段非空的笔记。"
        ),
        "batch.overwrite": "覆盖已有音频（忽略保守模式）",
        "batch.no_rules": "尚未启用任何规则，请先打开「工具 → Hitsuji Auto Audio 设置」添加。",
        "batch.nothing": "没有需要生成的笔记。\n已跳过：{skipped}",
        "batch.generating": "正在生成语音...",
        "batch.cancel": "取消",
        "batch.progress_item": "正在生成 ({step}/{total})：{preview}",
        "batch.status_cancelled": "已取消",
        "batch.status_complete": "已完成",
        "batch.summary": (
            "批量生成{status}。\n\n"
            "成功生成：{generated}\n"
            "已跳过：{skipped}\n"
            "失败：{failed}"
        ),
        "batch.sample_errors": "\n\n部分错误示例：\n- {errors}",
        # 设置窗口
        "settings.title": "Hitsuji Auto Audio — 设置",
        "settings.tab_rules": "模板规则",
        "settings.tab_engines": "语音引擎",
        "settings.tab_behavior": "触发与行为",
        "settings.language": "界面语言：",
        "settings.save": "保存",
        "settings.cancel": "取消",
        # 规则页
        "rules.hint": (
            "将任意笔记类型的「来源文本字段」映射到「目标音频字段」。"
            "引擎或声线留空时，自动继承默认引擎设置。"
        ),
        "rules.col_on": "启用",
        "rules.col_note_type": "笔记类型",
        "rules.col_source": "来源字段",
        "rules.col_target": "目标字段",
        "rules.col_engine": "引擎",
        "rules.col_voice": "声线 / 语言",
        "rules.default_marker": "（默认）",
        "rules.add": "添加规则",
        "rules.edit": "编辑",
        "rules.delete": "删除",
        "rules.quick_presets": "一键添加预设",
        "rules.preset_hitsuji_jp_sentence": "Hitsuji-JP-Sentence（Expression → Audio）",
        "rules.preset_hitsuji_jp": "Hitsuji-JP v2.0（词 + 句）",
        "rules.preset_hitsuji_en": "Hitsuji-EN v2.0（Word + Sent，锁定 Edge 美音）",
        "rules.preset_all_hitsuji": "全部添加 Hitsuji v2.0 三套模板",
        # 编辑规则弹窗
        "rule_dlg.title_add": "添加规则",
        "rule_dlg.title_edit": "编辑规则",
        "rule_dlg.enabled": "启用此规则",
        "rule_dlg.note_type": "笔记类型：",
        "rule_dlg.source_field": "来源字段：",
        "rule_dlg.source_hint": "提示：可用 | 设置按顺序兜底字段（如 SentenceFurigana | Sentence），自动读取第一个有内容的字段。",
        "rule_dlg.target_field": "目标音频字段：",
        "rule_dlg.engine_override": "指定引擎：",
        "rule_dlg.engine_default": "（使用默认引擎）",
        "rule_dlg.voice_override": "指定声线 / 语言：",
        "rule_dlg.voice_placeholder": "选填（如 en-US-AriaNeural / ja / 3）",
        "rule_dlg.warn_note_type": "请填写笔记类型。",
        "rule_dlg.warn_fields": "请填写来源字段和目标音频字段。",
        # 引擎页
        "engines.default_engine": "默认引擎：",
        "engines.sample_label": "试听文本：",
        "engines.test_btn": "测试并试听",
        "engines.synthesizing": "合成中...",
        "engines.loading": "加载中...",
        "engines.test_empty": "请输入要试听的文本。",
        "engines.test_failed": "试听失败：\n{error}",
        "engines.play_failed": "播放失败：\n{error}",
        "engines.edge_voice": "声线：",
        "engines.edge_refresh": "拉取在线声线",
        "engines.edge_rate": "语速：",
        "engines.edge_pitch": "音调：",
        "engines.edge_note": (
            "Edge TTS 完全免费、无需 API Key，开箱即用。"
            "仅在生成新音频时需要联网，复习时完全离线秒播。"
        ),
        "engines.vv_url": "服务地址：",
        "engines.vv_speaker": "角色声线：",
        "engines.vv_speaker_fallback": "角色 ID {sid}",
        "engines.vv_fetch": "拉取角色列表",
        "engines.vv_speed": "语速倍率：",
        "engines.vv_pitch": "音高偏移：",
        "engines.vv_note": "请先启动本机 VOICEVOX 软件，再拉取角色列表或生成语音。",
        "engines.google_lang": "语言代码：",
        "engines.google_note": "极简免费备用接口，长句会自动按标点分段拼接。",
        "engines.custom_preset": "快速预设：",
        "engines.custom_apply": "套用预设",
        "engines.custom_method": "请求方式：",
        "engines.custom_url": "URL 模板：",
        "engines.custom_lang": "{lang} 值：",
        "engines.custom_body": "POST JSON 请求体：",
        "engines.custom_headers": "请求头 JSON：",
        "engines.custom_format": "返回音频格式：",
        "engines.custom_hint": (
            "支持 {text} 和 {lang} 占位符。"
            "适合接入本地 GPT-SoVITS 角色语音服务或 OpenAI 兼容接口。"
        ),
        "engines.custom_headers_invalid": "自定义 HTTP 请求头 JSON 格式有误：\n{error}",
        "preset.GPT-SoVITS v2 (GET)": "GPT-SoVITS v2（GET 请求）",
        "preset.GPT-SoVITS v2 (POST JSON)": "GPT-SoVITS v2（POST JSON）",
        "preset.OpenAI-compatible /v1/audio/speech": "OpenAI 兼容 /v1/audio/speech",
        # 行为页
        "behavior.enabled": "启用 Hitsuji Auto Audio",
        "behavior.unfocus": "离开来源字段时自动生成（失焦触发）",
        "behavior.add": "点击「添加」保存卡片时自动兜底补齐",
        "behavior.conservative": "保守模式（自动触发时跳过已有音频的字段）",
        "behavior.autoplay_unfocus": "失焦自动生成完成后自动播放试听",
        "behavior.autoplay_manual": "手动重录完成后自动播放试听",
        "behavior.furigana": "假名注音处理：",
        "behavior.furigana_kanji": "汉字整句 — 去掉 [假名]，断句更自然（推荐）",
        "behavior.furigana_reading": "假名读音 — 优先按 [假名] / <rt> 朗读",
        "behavior.shortcut": "手动重录快捷键：",
        "behavior.timeout": "网络超时时间：",
        "behavior.restart_note": "修改手动重录快捷键后，重启 Anki 即可生效。",
    },
}


def normalize_lang_code(code: Optional[str]) -> str:
    """Normalize Anki/locale language codes to 'zh' or 'en'."""
    norm = (code or "").strip().lower().replace("_", "-")
    if norm.startswith("zh"):
        return "zh"
    return "en"


def detect_anki_language() -> str:
    """Detect current Anki UI language, falling back to 'en' outside Anki."""
    try:
        from anki.lang import current_lang  # type: ignore[import-not-found]

        if current_lang:
            return normalize_lang_code(str(current_lang))
    except Exception:
        pass

    try:
        from aqt import mw  # type: ignore[import-not-found]

        if mw is not None and getattr(mw, "pm", None) is not None:
            meta = getattr(mw.pm, "meta", None) or {}
            default_lang = meta.get("defaultLang")
            if default_lang:
                return normalize_lang_code(str(default_lang))
    except Exception:
        pass

    return "en"


def resolve_language(setting: Optional[str] = None) -> str:
    """Resolve effective UI language ('zh' or 'en')."""
    if setting is None:
        setting = str(get_config().get("ui_language", "auto") or "auto")
    norm = setting.strip().lower()
    if norm in ("zh", "en"):
        return norm
    return detect_anki_language()


def tr(key: str, *, lang: Optional[str] = None, **kwargs: Any) -> str:
    """Look up a localized string and format optional placeholders."""
    resolved = resolve_language(lang)
    table = TRANSLATIONS.get(resolved) or TRANSLATIONS["en"]
    template = table.get(key) or TRANSLATIONS["en"].get(key, key)
    if kwargs:
        return template.format(**kwargs)
    return template


def engine_label(engine_id: str, lang: Optional[str] = None) -> str:
    """Return localized display label for a built-in engine ID."""
    return tr(f"engine.{engine_id}", lang=lang)
