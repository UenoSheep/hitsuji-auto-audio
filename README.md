# Hitsuji Auto Audio

**English** | [简体中文](README.zh-CN.md)

A lightweight, **zero-dependency** automatic TTS audio add-on for **Anki 23.10+ ~ 26.x** (Qt6). Built to pair smoothly with [`Hitsuji`](https://github.com/UenoSheep/hitsuji) (`Hitsuji-JP-Sentence`, `Hitsuji-JP`, `Hitsuji-EN`), while working universally with **any note type and field mapping**.

## Features

- **Zero Config Out of the Box** — Defaults to **Microsoft Edge TTS** (`ja-JP-NanamiNeural`, free, no API key required). Pure Python stdlib WebSocket client with `Sec-MS-GEC v2` handshake and automatic clock-skew correction.
- **Bilingual UI (Auto-Follow Anki)** — Automatically matches Anki's interface language (Simplified Chinese / English), with an instant language switcher at the bottom of the Settings dialog (`Follow Anki / 简体中文 / English`).
- **Universal Note-Type Rules & Quick Presets** — Configure multiple `Note Type → Source Field → Target Audio Field` rules, with optional per-rule engine/voice overrides and **`|` fallback fields** (e.g. `SentenceFurigana | Sentence` reads the first non-empty field). Includes one-click presets for **`Hitsuji-JP-Sentence`**, **`Hitsuji-JP` v2.0**, and **`Hitsuji-EN` v2.0** (auto-pinned to Edge English voice so a local Japanese VOICEVOX default never reads English cards).
- **Smart Japanese Furigana Cleaning** — Automatically strips HTML tags, cloze markers, `[sound:...]`, and bracket/ruby furigana (`意識[いしき] 飛[と]んでた` → `意識飛んでた`) for natural sentence prosody. Optionally switch to reading the explicit kana.
- **3 Seamless Triggers + Conservative Mode**:
  - **Field unfocus**: Background async generation when leaving the source field.
  - **Add Card fallback**: Automatically fills missing audio before saving (reuses any in-flight request).
  - **Browser batch generation**: Select multiple notes → right-click / Edit menu → generate with progress bar, cancel button, and summary.
  - **Manual regenerate button**: Editor toolbar speaker icon (`Ctrl+Shift+G`) to force overwrite and preview.
- **Multiple Engines**:
  - **Edge TTS** (default, free online neural voices)
  - **VOICEVOX** (free offline local engine with speaker fetcher)
  - **Google TTS** (free fallback with automatic sentence chunking)
  - **Custom HTTP / GPT-SoVITS** (GET/POST adapter for local character voice servers or OpenAI-compatible APIs)

## Installation

- **From `.ankiaddon`**: Download `hitsuji-auto-audio-v1.0.0.ankiaddon` from Releases and double-click it (or `Tools → Add-ons → Install from file...`).
- **From AnkiWeb**: Coming soon.
- **Local Dev (Windows)**: Run `powershell -ExecutionPolicy Bypass -File scripts/install_local.ps1`, then restart Anki.

## Configuration

Open **`Tools → Hitsuji Auto Audio Settings...`** (or `Tools → Add-ons → Hitsuji Auto Audio → Config`):

1. **Rules**: Map any note type's source text field to its target audio field.
2. **Engines & Voice**: Pick your default engine, tweak speed/pitch, fetch online Edge voices or local VOICEVOX speakers, and click **Test & Play**.
3. **Behavior**: Toggle triggers, conservative mode, auto-play on unfocus/manual, furigana mode (`kanji` vs `reading`), shortcut, and timeout.

### Recommended Rules (Hitsuji v2.0.0 — Modern Single-Field `Sentence`)

Use the **Quick Presets** button on the **Rules** tab to add these in one click:

![Quick Presets menu](assets/settings-rules-presets.png)

| Note Type | Source Field | Target Audio Field | Engine / Voice |
| :--- | :--- | :--- | :--- |
| `Hitsuji-JP-Sentence` | `Expression` | `Audio` | *(default)* |
| `Hitsuji-JP` | `Expression` | `ExpressionAudio` | *(default)* |
| `Hitsuji-JP` | `SentenceFurigana \| Sentence` | `SentenceAudio` | *(default)* |
| `Hitsuji-EN` | `Expression` | `ExpressionAudio` | `edge` / `en-US-AriaNeural` |
| `Hitsuji-EN` | `Sentence` | `SentenceAudio` | `edge` / `en-US-AriaNeural` |

> **Tip**: Modern single-field `Sentence` templates (e.g. `Hitsuji` v2.0.0 with Yomitan) are recommended. With conservative mode enabled, existing Yomitan `[sound:...]` audio is automatically skipped.

## Using Local VOICEVOX (Free & Offline Japanese TTS)

**Hitsuji Auto Audio** integrates natively with [**VOICEVOX**](https://voicevox.hiroshiba.jp/), a free Japanese text-to-speech engine with rich, natural character voice banks (such as ずんだもん, 四国めたん, 春日部つむぎ, 九州そら, and 青山龍星).

VOICEVOX runs **100% locally on your computer**: no account, no API key, and no internet round-trips required. It exposes a lightweight local HTTP engine (default `http://127.0.0.1:50021`) that this add-on talks to directly.

### Setup

1. Download and launch **VOICEVOX** from [voicevox.hiroshiba.jp](https://voicevox.hiroshiba.jp/). On first launch, close the intro page and keep VOICEVOX minimized in the background *(optional: enable GPU mode in VOICEVOX settings for faster synthesis if you have an NVIDIA GPU)*.
2. In Anki, open **`Tools → Hitsuji Auto Audio Settings... → Engines & Voice`**, and switch **Default Engine** to **`VOICEVOX (Local)`** (keep Base URL at `http://127.0.0.1:50021`).
3. Click **`Fetch Speakers`** to load all available character voices and styles, pick your preferred voice, and adjust **Speed Scale** / **Pitch Scale** if needed.
4. Click **`Test & Play`** to preview, then click **`Save`**.

![VOICEVOX engine settings](assets/settings-voicevox.png)

> **Note**: VOICEVOX only needs to be running while **generating new audio**. Once saved into Anki's media folder, cards play completely offline on both desktop and mobile (AnkiDroid / AnkiMobile). *(Tip: If you also use `Hitsuji-EN`, the Quick Preset automatically pins English cards to Edge TTS so VOICEVOX won't read English with a Japanese accent.)*

## Using Local Character Voices (GPT-SoVITS / Custom HTTP)

Switch the engine to **Custom HTTP / GPT-SoVITS** and apply a preset:

- **GPT-SoVITS v2 (GET)**: `http://127.0.0.1:9880/tts?text={text}&text_lang={lang}`
- **GPT-SoVITS v2 (POST JSON)**: `http://127.0.0.1:9880/tts` with your reference audio (`ref_audio_path`, `prompt_lang`, `prompt_text`).
- **OpenAI-compatible `/v1/audio/speech`**: POST JSON with `Authorization: Bearer YOUR_API_KEY`.

Audio format (`wav`, `mp3`, `ogg`, `flac`) is auto-detected from response magic bytes.

![Custom HTTP / GPT-SoVITS settings](assets/settings-custom-http.png)

## Development & Packaging

```powershell
# Run unit tests
python -m unittest discover -s tests -v

# Build .ankiaddon package for AnkiWeb / GitHub Releases
python scripts/build_ankiaddon.py
```

## License

MIT License.
