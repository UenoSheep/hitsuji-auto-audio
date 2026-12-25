# <h1 align="center">Hitsuji Auto Audio</h1>

<p align="center">
  <a href="https://ankiweb.net/shared/info/712284107"><img src="https://img.shields.io/badge/AnkiWeb-712284107-2e6ce6?labelColor=0b3d91&style=for-the-badge&logo=anki&logoColor=white" alt="AnkiWeb 712284107" /></a>
  <a href="https://github.com/UenoSheep/hitsuji-auto-audio/releases/latest"><img src="https://img.shields.io/github/v/release/UenoSheep/hitsuji-auto-audio?style=for-the-badge&color=2ea44f&label=Release" alt="Latest Release" /></a>
  <img src="https://img.shields.io/badge/Anki-23.10%2B-4a90e2?style=for-the-badge" alt="Anki 23.10+" />
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-f59e0b?style=for-the-badge" alt="MIT License" /></a>
</p>

<p align="center">
  <strong>English</strong> ｜ <a href="README.zh-CN.md">简体中文</a>
</p>

## Overview

Automatically add natural speech to your Anki cards so you can hear the Japanese, English, or other sentences you are studying.

When mining with Yomitan, individual words usually come with dictionary audio, while example sentences stay silent—and sentence cards you type yourself have no audio at all. **Hitsuji Auto Audio** handles that quietly in the background: write a sentence, move to the next field, and natural speech is saved right into your card.

It ships with one-click presets for the [Hitsuji](https://github.com/UenoSheep/hitsuji) note types and works with any other Anki template too.

> [!NOTE]
> All generated audio files are saved directly into your Anki media folder. You only need internet access (or a local engine) **when generating audio**; desktop and mobile review (AnkiDroid / AnkiMobile) works completely offline.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Installation](#installation)
- [Configuration and Rules](#configuration-and-rules)
- [Local VOICEVOX](#local-voicevox)
- [Custom HTTP and Character Voices](#custom-http-and-character-voices)
- [FAQ](#faq)
- [Development and Packaging](#development-and-packaging)
- [Feedback and Related](#feedback-and-related)
- [License](#license)

## Features

- **Generates audio as you type**: Leaving the source field triggers background audio synthesis, and clicking Add fills in any missing audio before saving. Older cards can be batch-generated from the Browser with a progress bar and cancel button.
- **Keeps existing dictionary audio**: Conservative mode is enabled by default, skipping any field that already contains `[sound:...]` (such as Yomitan audio). Click the toolbar speaker icon (`Ctrl+Shift+G`) anytime to regenerate and preview.
- **Clean Japanese furigana handling**: Strips HTML tags, cloze markers, and `<ruby>` / `漢字[かな]` brackets (`意識[いしき] 飛[と]んでた` → `意識飛んでた`) for smoother prosody. Switch to reading the explicit kana whenever needed.
- **Fits any note type**: Map any `Source Field → Target Audio Field`, and chain fallbacks with `|` (for example, `SentenceFurigana | Sentence`). English cards can be pinned to an Edge English voice so a Japanese VOICEVOX default never reads English cards.
- **Bilingual UI (Chinese / English)**: Follows Anki's interface language automatically, with an instant switcher at the bottom left of the Settings dialog.

### Built-in Engine Comparison

| Engine | Languages | Mode | API Key | Best For |
| :--- | :--- | :---: | :---: | :--- |
| **Edge TTS** (default) | Dozens of languages (JP/EN/ZH/KO/EU...) | Online | No | Zero-config daily use |
| **VOICEVOX** | Japanese only | Local offline | No | Expressive offline Japanese character voices |
| **Google TTS** | Multiple languages | Online | No | Simple fallback (auto-chunks long sentences) |
| **Custom HTTP** | Depends on server | Local / Online | Optional | GPT-SoVITS voice models, OpenAI-compatible APIs |

## Installation

> [!IMPORTANT]
> Compatible with **Anki 23.10+ ~ 26.x** (Qt6, Windows / macOS / Linux). Uses only the Python standard library—no extra dependencies to install.

1. **From AnkiWeb (Recommended)**
   Open Anki → **`Tools → Add-ons → Get Add-ons...`**, enter code **`712284107`**, and restart Anki.
   Add-on page: [ankiweb.net/shared/info/712284107](https://ankiweb.net/shared/info/712284107)

2. **From `.ankiaddon` Package**
   Download `hitsuji-auto-audio-v1.0.0.ankiaddon` from [Releases](https://github.com/UenoSheep/hitsuji-auto-audio/releases/latest) and double-click it (or `Tools → Add-ons → Install from file...`), then restart Anki.

<details>
<summary>Windows local development install script</summary>

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install_local.ps1
```

Copies `addon/` into `%APPDATA%\Anki2\addons21\hitsuji_auto_audio` while preserving your existing `meta.json`. Restart Anki to apply.

</details>

## Configuration and Rules

Open **`Tools → Hitsuji Auto Audio Settings...`** (or click **Config** in the Add-ons dialog):

| Tab | Purpose |
| :--- | :--- |
| **Rules** | Add, edit, or delete note-type mappings; leave Engine/Voice blank to inherit global defaults |
| **Engines & Voice** | Pick your default engine, tweak speed/pitch, fetch voices, and preview with **Test & Play** |
| **Behavior** | Toggle triggers, conservative mode, auto-play options, furigana mode, shortcut, and timeout |

### Recommended Rules (Hitsuji v2.0.0 — Modern Single-Field `Sentence`)

Click **Quick Presets** on the **Rules** tab to add these in one click (existing rules are automatically skipped):

![Quick Presets menu](assets/settings-rules-presets.png)

| Note Type | Source Field | Target Audio Field | Engine / Voice |
| :--- | :--- | :--- | :--- |
| `Hitsuji-JP-Sentence` | `Expression` | `Audio` | *(default)* |
| `Hitsuji-JP` | `Expression` | `ExpressionAudio` | *(default)* |
| `Hitsuji-JP` | `SentenceFurigana \| Sentence` | `SentenceAudio` | *(default)* |
| `Hitsuji-EN` | `Expression` | `ExpressionAudio` | `edge` / `en-US-AriaNeural` |
| `Hitsuji-EN` | `Sentence` | `SentenceAudio` | `edge` / `en-US-AriaNeural` |

> [!TIP]
> Modern single-field `Sentence` templates (e.g. `Hitsuji` v2.0.0 with Yomitan) are recommended. `SentenceFurigana | Sentence` reads `SentenceFurigana` first and falls back to `Sentence` when empty.

## Local VOICEVOX

If you study Japanese, **Hitsuji Auto Audio** connects directly to [**VOICEVOX**](https://voicevox.hiroshiba.jp/), a free Japanese TTS engine with expressive character voice banks (such as ずんだもん, 四国めたん, 春日部つむぎ, 九州そら, and 青山龍星).

VOICEVOX runs entirely on your computer: no account, no API key, and no internet round-trips. It exposes a small local HTTP server (default `http://127.0.0.1:50021`) that this add-on talks to directly.

### Setup

1. Download and launch **VOICEVOX** from [voicevox.hiroshiba.jp](https://voicevox.hiroshiba.jp/). Close the first-run intro page and keep VOICEVOX minimized in the background. *(Optional: enable GPU mode in VOICEVOX settings if you have an NVIDIA GPU.)*
2. In Anki, open **`Tools → Hitsuji Auto Audio Settings... → Engines & Voice`**, and switch **Default Engine** to **`VOICEVOX (Local)`** (keep Base URL at `http://127.0.0.1:50021`).
3. Click **`Fetch Speakers`** to load available voices and styles, pick one, and adjust **Speed Scale** / **Pitch Scale** if needed.
4. Click **`Test & Play`** to preview, then click **`Save`**.

![VOICEVOX engine settings](assets/settings-voicevox.png)

> [!TIP]
> **VOICEVOX only supports Japanese.** Use Edge TTS or Google TTS for other languages. With Quick Presets, `Hitsuji-EN` is automatically pinned to Edge English so VOICEVOX won't read English cards.

## Custom HTTP and Character Voices

To connect a local character voice server (such as **GPT-SoVITS v2**) or a third-party speech API, switch to **`Custom HTTP / GPT-SoVITS`**, select a preset, and click **`Apply Preset`**. Audio formats (`wav`, `mp3`, `ogg`, `flac`) are auto-detected from response headers/magic bytes.

![Custom HTTP / GPT-SoVITS settings](assets/settings-custom-http.png)

<details>
<summary>Show preset URLs and JSON templates</summary>

#### 1. GPT-SoVITS v2 (GET)
When `api_v2.py` already has a default reference audio configured:
- URL: `http://127.0.0.1:9880/tts?text={text}&text_lang={lang}`

#### 2. GPT-SoVITS v2 (POST JSON)
Specify reference audio and prompt text per request (use forward slashes `/` on Windows):
- URL: `http://127.0.0.1:9880/tts`
- Body:
```json
{
  "text": "{text}",
  "text_lang": "{lang}",
  "ref_audio_path": "D:/voices/ref.wav",
  "prompt_lang": "ja",
  "prompt_text": "Transcript of the reference audio"
}
```

#### 3. OpenAI-compatible `/v1/audio/speech`
- URL: `https://api.openai.com/v1/audio/speech` (or your compatible endpoint)
- Headers: `{"Authorization": "Bearer YOUR_API_KEY"}`
- Body:
```json
{
  "model": "gpt-4o-mini-tts",
  "voice": "alloy",
  "input": "{text}",
  "response_format": "mp3"
}
```

</details>

## FAQ

<details>
<summary>Will it overwrite existing Yomitan audio?</summary>

No. **Conservative mode** is enabled by default, so unfocus generation, Add Card fallback, and batch generation skip any field that already contains `[sound:...]`. Audio is only overwritten when you click the toolbar speaker icon (`Ctrl+Shift+G`) or explicitly check **Overwrite existing audio** in the batch dialog.

</details>

<details>
<summary>Does mobile review require internet or VOICEVOX running?</summary>

No. Generated audio is stored inside Anki's media folder and syncs like any other card audio, so playback on AnkiDroid and AnkiMobile is completely offline.

</details>

<details>
<summary>What if a rare Japanese kanji gets mispronounced?</summary>

Open **`Tools → Hitsuji Auto Audio Settings... → Behavior`** and switch **Furigana Handling** from the default kanji mode to **Reading**, which prefers explicit `[kana]` / `<rt>` readings. Then press `Ctrl+Shift+G` on that card to regenerate.

</details>

<details>
<summary>Why didn't my custom note type generate audio automatically?</summary>

Only `Hitsuji-JP-Sentence` is preconfigured by default. Add a rule on the **Rules** tab (or click **Quick Presets**), verify that the note type, source field, and target audio field match exactly, and click **Save**.

</details>

## Development and Packaging

Under the hood, the add-on uses only the Python standard library (zero third-party pip dependencies, with a pure-stdlib WebSocket client implementing `Sec-MS-GEC v2` and automatic 403 clock-skew adjustment).

```powershell
# Run unit tests
python -m unittest discover -s tests -v

# Build .ankiaddon package for AnkiWeb / GitHub Releases
python scripts/build_ankiaddon.py
```

## Feedback and Related

- Bug reports & ideas: [GitHub Issues](https://github.com/UenoSheep/hitsuji-auto-audio/issues)
- AnkiWeb page: [Hitsuji Auto Audio (712284107)](https://ankiweb.net/shared/info/712284107)
- Companion note types: [UenoSheep/hitsuji](https://github.com/UenoSheep/hitsuji) (`Hitsuji-JP` / `Hitsuji-EN` / `Hitsuji-JP-Sentence`)

## License

Released under the [MIT License](./LICENSE).
