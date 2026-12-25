# Hitsuji Auto Audio

**English** | [简体中文](README.zh-CN.md)

Automatically add natural speech to your Anki cards so you can hear the Japanese, English, or other sentences you are studying.

When mining with Yomitan, individual words usually come with dictionary audio, while example sentences stay silent—and sentence cards you type yourself have no audio at all. **Hitsuji Auto Audio** handles that quietly in the background: write a sentence, move to the next field, and the audio is saved right into your card for offline review on desktop and mobile.

It ships with one-click presets for the [Hitsuji](https://github.com/UenoSheep/hitsuji) note types and works with any other Anki template too (Anki 23.10+ ~ 26.x).

## What it does

- **Generates audio as you type**: Leaving the source field triggers background audio synthesis, and clicking Add fills in any missing audio before saving. For older cards, select them in the Browser and right-click to batch-generate with a progress bar and cancel button.
- **Keeps existing dictionary audio**: By default it skips any field that already contains `[sound:...]` (such as Yomitan audio). Whenever you want to regenerate or try another voice, click the toolbar speaker icon (`Ctrl+Shift+G`).
- **Free out of the box across dozens of languages**: Defaults to Microsoft Edge neural voices (Japanese, English, Chinese, Korean, French, German, Spanish, and more)—free with no API key required. **If you study Japanese**, you can also connect a local VOICEVOX instance for natural offline character voices. Google TTS and a custom HTTP adapter (for GPT-SoVITS or OpenAI-compatible APIs) are built in as well.
- **Clean Japanese furigana handling**: Strips HTML tags, cloze markers, and bracket/ruby furigana (`意識[いしき] 飛[と]んでた` → `意識飛んでた`) for smoother prosody. You can switch to reading the explicit kana whenever needed.
- **Fits any note type**: Map any `Source Field → Target Audio Field`, and chain fallbacks with `|` (for example, `SentenceFurigana | Sentence`). Includes one-click presets for `Hitsuji` v2.0, with `Hitsuji-EN` automatically pinned to an Edge English voice so a Japanese VOICEVOX default never reads English cards.
- **Bilingual UI (Chinese / English)**: Follows Anki's interface language automatically, with an instant switcher at the bottom left of the Settings dialog.

## Installation

- **From `.ankiaddon`**: Download `hitsuji-auto-audio-v1.0.0.ankiaddon` from Releases and double-click it (or `Tools → Add-ons → Install from file...`), then restart Anki.
- **From AnkiWeb**: Coming soon.
- **Local Dev (Windows)**: Run `powershell -ExecutionPolicy Bypass -File scripts/install_local.ps1`, then restart Anki.

## Configuration

Open **`Tools → Hitsuji Auto Audio Settings...`** (or `Tools → Add-ons → Hitsuji Auto Audio → Config`):

1. **Rules**: Add, edit, or remove note-type mappings. Leave Engine/Voice blank to inherit the global defaults.
2. **Engines & Voice**: Choose your default engine, adjust speed/pitch, fetch online Edge voices or local VOICEVOX speakers, and hit **Test & Play**.
3. **Behavior**: Toggle triggers, conservative mode, auto-play options, furigana mode (`kanji` vs `reading`), manual shortcut, and timeout.

### Recommended Rules (Hitsuji v2.0.0 — Modern Single-Field `Sentence`)

Click **Quick Presets** on the **Rules** tab to add these in one click:

![Quick Presets menu](assets/settings-rules-presets.png)

| Note Type | Source Field | Target Audio Field | Engine / Voice |
| :--- | :--- | :--- | :--- |
| `Hitsuji-JP-Sentence` | `Expression` | `Audio` | *(default)* |
| `Hitsuji-JP` | `Expression` | `ExpressionAudio` | *(default)* |
| `Hitsuji-JP` | `SentenceFurigana \| Sentence` | `SentenceAudio` | *(default)* |
| `Hitsuji-EN` | `Expression` | `ExpressionAudio` | `edge` / `en-US-AriaNeural` |
| `Hitsuji-EN` | `Sentence` | `SentenceAudio` | `edge` / `en-US-AriaNeural` |

> **Tip**: Modern single-field `Sentence` templates (e.g. `Hitsuji` v2.0.0 with Yomitan) are recommended. With conservative mode on, existing Yomitan `[sound:...]` audio is automatically skipped.

## Using Local VOICEVOX (Offline Japanese Voices)

If you study Japanese, **Hitsuji Auto Audio** connects directly to [**VOICEVOX**](https://voicevox.hiroshiba.jp/), a free Japanese TTS engine with expressive character voice banks (such as ずんだもん, 四国めたん, 春日部つむぎ, 九州そら, and 青山龍星). *(Note: VOICEVOX only supports Japanese. Use Edge TTS or Google TTS for other languages.)*

VOICEVOX runs entirely on your computer: no account, no API key, and no internet round-trips. It exposes a small local HTTP server (default `http://127.0.0.1:50021`) that this add-on talks to directly.

### Setup

1. Download and launch **VOICEVOX** from [voicevox.hiroshiba.jp](https://voicevox.hiroshiba.jp/). Close the first-run intro page and leave VOICEVOX minimized in the background *(optional: enable GPU mode in VOICEVOX settings if you have an NVIDIA GPU)*.
2. In Anki, open **`Tools → Hitsuji Auto Audio Settings... → Engines & Voice`**, and switch **Default Engine** to **`VOICEVOX (Local)`** (keep Base URL at `http://127.0.0.1:50021`).
3. Click **`Fetch Speakers`** to load all available voices and styles, pick one, and tweak **Speed Scale** / **Pitch Scale** if desired.
4. Click **`Test & Play`** to preview, then click **`Save`**.

![VOICEVOX engine settings](assets/settings-voicevox.png)

> VOICEVOX only needs to stay open while **generating new audio**. Once saved into Anki's media folder, cards play offline on both desktop and mobile (AnkiDroid / AnkiMobile). *(With Quick Presets, `Hitsuji-EN` is pinned to Edge TTS automatically so VOICEVOX won't read English cards.)*

## Using Local Character Voices (GPT-SoVITS / Custom HTTP)

To connect a local character voice server (such as GPT-SoVITS) or a third-party speech API, switch to **Custom HTTP / GPT-SoVITS** and apply a preset:

- **GPT-SoVITS v2 (GET)**: `http://127.0.0.1:9880/tts?text={text}&text_lang={lang}`
- **GPT-SoVITS v2 (POST JSON)**: `http://127.0.0.1:9880/tts` with your reference audio (`ref_audio_path`, `prompt_lang`, `prompt_text`).
- **OpenAI-compatible `/v1/audio/speech`**: POST JSON with `Authorization: Bearer YOUR_API_KEY`.

Audio format (`wav`, `mp3`, `ogg`, `flac`) is auto-detected from response magic bytes.

![Custom HTTP / GPT-SoVITS settings](assets/settings-custom-http.png)

## Development & Packaging

Under the hood, the add-on uses only the Python standard library (zero third-party pip dependencies, with a pure-stdlib WebSocket client implementing `Sec-MS-GEC v2` and automatic 403 clock-skew adjustment), compatible with Anki 23.10+ ~ 26.x (Qt6).

```powershell
# Run unit tests
python -m unittest discover -s tests -v

# Build .ankiaddon package for AnkiWeb / GitHub Releases
python scripts/build_ankiaddon.py
```

## License

MIT License.
