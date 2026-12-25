# Hitsuji Auto Audio Configuration

Use **Tools -> Hitsuji Auto Audio Settings...** for the graphical configuration dialog.

- `enabled`: Master switch for the add-on.
- `ui_language`: Interface language: `"auto"` (follow Anki language, default), `"zh"` (Simplified Chinese), or `"en"` (English).
- `trigger_on_unfocus`: Generate audio asynchronously when leaving a matching source field in the Editor.
- `trigger_on_add`: Fallback check when clicking Add in the Add Cards dialog (reuses any in-flight request).
- `conservative_mode`: When `true`, automatic triggers skip target fields that already contain `[sound:...]`.
- `auto_play_on_unfocus`: Play newly generated audio automatically after unfocus generation (default `false`).
- `auto_play_on_manual`: Play audio automatically after pressing the manual regenerate button/shortcut (default `true`).
- `furigana_mode`: `"kanji"` (default, strips `[kana]`/`<rt>` for natural prosody) or `"reading"` (reads the bracket/ruby kana reading).
- `manual_shortcut`: Editor toolbar button shortcut (default `"Ctrl+Shift+G"`).
- `timeout_seconds`: Per-request HTTP/WebSocket timeout in seconds.
- `default_engine`: `"edge"`, `"voicevox"`, `"google"`, or `"custom_http"`.
- `engines`: Per-engine connection and voice settings.
- `rules`: List of `{enabled, note_type, source_field, target_field, engine, voice}` mappings. Leave `engine`/`voice` blank to inherit the default engine settings.
