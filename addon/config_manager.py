"""Configuration loading, deep merging, and rule matching helpers."""

from __future__ import annotations

import copy
from typing import Any, Optional

DEFAULT_CONFIG: dict[str, Any] = {
    "enabled": True,
    "ui_language": "auto",
    "trigger_on_unfocus": True,
    "trigger_on_add": True,
    "conservative_mode": True,
    "auto_play_on_unfocus": False,
    "auto_play_on_manual": True,
    "furigana_mode": "kanji",
    "manual_shortcut": "Ctrl+Shift+G",
    "timeout_seconds": 12,
    "default_engine": "edge",
    "engines": {
        "edge": {
            "voice": "ja-JP-NanamiNeural",
            "rate": "+0%",
            "pitch": "+0Hz",
        },
        "voicevox": {
            "base_url": "http://127.0.0.1:50021",
            "speaker_id": 1,
            "speed_scale": 1.0,
            "pitch_scale": 0.0,
        },
        "google": {
            "lang": "ja",
        },
        "custom_http": {
            "method": "GET",
            "url": "http://127.0.0.1:9880/tts?text={text}&text_lang={lang}",
            "lang": "ja",
            "body_template": '{\n  "text": "{text}",\n  "text_lang": "{lang}"\n}',
            "headers_json": "{}",
            "response_format": "auto",
        },
    },
    "rules": [
        {
            "enabled": True,
            "note_type": "Hitsuji-JP-Sentence",
            "source_field": "Expression",
            "target_field": "Audio",
            "engine": "",
            "voice": "",
        }
    ],
}


def deep_merge(base: dict[str, Any], override: Optional[dict[str, Any]]) -> dict[str, Any]:
    """Return a deep copy of base merged with keys from override."""
    result = copy.deepcopy(base)
    if not isinstance(override, dict):
        return result
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def get_addon_module_name() -> str:
    """Return the top-level add-on package name for Anki's addonManager."""
    return __package__ or __name__.split(".", 1)[0]


def get_config() -> dict[str, Any]:
    """Load and normalize the current add-on configuration from Anki."""
    try:
        from aqt import mw  # type: ignore[import-not-found]
    except ImportError:
        return copy.deepcopy(DEFAULT_CONFIG)

    if mw is None:
        return copy.deepcopy(DEFAULT_CONFIG)
    raw = mw.addonManager.getConfig(get_addon_module_name())
    cfg = deep_merge(DEFAULT_CONFIG, raw)
    if not isinstance(cfg.get("rules"), list):
        cfg["rules"] = copy.deepcopy(DEFAULT_CONFIG["rules"])
    return cfg


def save_config(cfg: dict[str, Any]) -> None:
    """Persist configuration back to Anki's addonManager."""
    from aqt import mw  # type: ignore[import-not-found]

    if mw is None:
        return
    normalized = deep_merge(DEFAULT_CONFIG, cfg)
    if isinstance(cfg.get("rules"), list):
        normalized["rules"] = copy.deepcopy(cfg["rules"])
    mw.addonManager.writeConfig(get_addon_module_name(), normalized)


def find_matching_rules(cfg: dict[str, Any], note_type_name: str) -> list[dict[str, Any]]:
    """Return all enabled rules matching the given note type name."""
    target = (note_type_name or "").strip().lower()
    if not target:
        return []
    matched: list[dict[str, Any]] = []
    for rule in cfg.get("rules", []):
        if not isinstance(rule, dict):
            continue
        if not rule.get("enabled", True):
            continue
        rule_nt = str(rule.get("note_type", "")).strip().lower()
        if rule_nt == target:
            src = str(rule.get("source_field", "")).strip()
            dst = str(rule.get("target_field", "")).strip()
            if src and dst:
                matched.append(rule)
    return matched


HITSUJI_RULE_PRESETS: dict[str, list[dict[str, Any]]] = {
    "hitsuji_jp_sentence": [
        {
            "enabled": True,
            "note_type": "Hitsuji-JP-Sentence",
            "source_field": "Expression",
            "target_field": "Audio",
            "engine": "",
            "voice": "",
        },
    ],
    "hitsuji_jp": [
        {
            "enabled": True,
            "note_type": "Hitsuji-JP",
            "source_field": "Expression",
            "target_field": "ExpressionAudio",
            "engine": "",
            "voice": "",
        },
        {
            "enabled": True,
            "note_type": "Hitsuji-JP",
            "source_field": "SentenceFurigana | Sentence",
            "target_field": "SentenceAudio",
            "engine": "",
            "voice": "",
        },
    ],
    "hitsuji_en": [
        {
            "enabled": True,
            "note_type": "Hitsuji-EN",
            "source_field": "Expression",
            "target_field": "ExpressionAudio",
            "engine": "edge",
            "voice": "en-US-AriaNeural",
        },
        {
            "enabled": True,
            "note_type": "Hitsuji-EN",
            "source_field": "Sentence",
            "target_field": "SentenceAudio",
            "engine": "edge",
            "voice": "en-US-AriaNeural",
        },
    ],
}


def parse_source_fields(source_expr: str) -> list[str]:
    """Parse a '|'-delimited source field fallback expression into ordered field names."""
    return [part.strip() for part in str(source_expr or "").split("|") if part.strip()]


def merge_rule_preset(
    existing_rules: list[dict[str, Any]], preset_keys: list[str]
) -> tuple[list[dict[str, Any]], int]:
    """Append missing rules from the requested presets, deduplicating by (note_type, target_field)."""
    merged = copy.deepcopy(existing_rules)
    seen = {
        (
            str(r.get("note_type", "")).strip().lower(),
            str(r.get("target_field", "")).strip().lower(),
        )
        for r in merged
        if isinstance(r, dict)
    }
    added = 0
    for key in preset_keys:
        for rule in HITSUJI_RULE_PRESETS.get(key, []):
            sig = (
                str(rule.get("note_type", "")).strip().lower(),
                str(rule.get("target_field", "")).strip().lower(),
            )
            if sig in seen:
                continue
            merged.append(copy.deepcopy(rule))
            seen.add(sig)
            added += 1
    return merged, added


def find_rules_for_source_field(
    cfg: dict[str, Any], note_type_name: str, field_name: str
) -> list[dict[str, Any]]:
    """Return all enabled rules matching note type where field_name is in source_field."""
    target_field = (field_name or "").strip().lower()
    if not target_field:
        return []
    matched: list[dict[str, Any]] = []
    for rule in find_matching_rules(cfg, note_type_name):
        candidates = [f.lower() for f in parse_source_fields(str(rule.get("source_field", "")))]
        if target_field in candidates:
            matched.append(rule)
    return matched


def find_rule_for_source_field(
    cfg: dict[str, Any], note_type_name: str, field_name: str
) -> Optional[dict[str, Any]]:
    """Return the first enabled rule matching both note type and source field."""
    rules = find_rules_for_source_field(cfg, note_type_name, field_name)
    return rules[0] if rules else None


def resolve_engine_settings(
    cfg: dict[str, Any], rule: Optional[dict[str, Any]] = None
) -> tuple[str, dict[str, Any]]:
    """Resolve effective (engine_id, options_dict) for a rule with global fallback."""
    engines_cfg = cfg.get("engines", {})
    default_engine = str(cfg.get("default_engine", "edge") or "edge").strip().lower()
    if default_engine not in ("edge", "voicevox", "google", "custom_http"):
        default_engine = "edge"

    engine_id = default_engine
    voice_override = ""
    if rule:
        rule_engine = str(rule.get("engine", "") or "").strip().lower()
        if rule_engine in ("edge", "voicevox", "google", "custom_http"):
            engine_id = rule_engine
        voice_override = str(rule.get("voice", "") or "").strip()

    options = copy.deepcopy(DEFAULT_CONFIG["engines"].get(engine_id, {}))
    user_engine_opts = engines_cfg.get(engine_id)
    if isinstance(user_engine_opts, dict):
        options.update(copy.deepcopy(user_engine_opts))

    if voice_override:
        if engine_id == "edge":
            options["voice"] = voice_override
        elif engine_id == "google":
            options["lang"] = voice_override
        elif engine_id == "voicevox":
            try:
                options["speaker_id"] = int(voice_override)
            except ValueError:
                pass
        elif engine_id == "custom_http":
            options["lang"] = voice_override

    return engine_id, options
