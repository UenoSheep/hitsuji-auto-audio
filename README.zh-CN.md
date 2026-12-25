# Hitsuji Auto Audio

<p align="center">
  <a href="https://ankiweb.net/shared/info/712284107"><img src="https://img.shields.io/badge/AnkiWeb-712284107-2e6ce6?labelColor=0b3d91&style=for-the-badge&logo=anki&logoColor=white" alt="AnkiWeb 712284107" /></a>
  <a href="https://github.com/UenoSheep/hitsuji-auto-audio/releases/latest"><img src="https://img.shields.io/github/v/release/UenoSheep/hitsuji-auto-audio?style=for-the-badge&color=2ea44f&label=Release" alt="Latest Release" /></a>
  <img src="https://img.shields.io/badge/Anki-23.10%2B-4a90e2?style=for-the-badge" alt="Anki 23.10+" />
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-f59e0b?style=for-the-badge" alt="MIT License" /></a>
</p>

<p align="center">
  <a href="README.md">English</a> ｜ <strong>简体中文</strong>
</p>

## 前言

给你的 Anki 卡片自动配音，让语音朗读你正在学的日语、英语或其他外语句子。

用 Yomitan 挖卡时，单词通常自带发音，但例句往往是静音的；自己在 Anki 里手打句子、整理口语表达时，更是没时间一张张找音频。**Hitsuji Auto Audio** 就是为了省掉这一步：写完句子切到下一格，它会在后台悄悄把自然语音合成好存进卡片。

内置了 [Hitsuji](https://github.com/UenoSheep/hitsuji) 系列模板的一键规则，也支持你自己常用的任意 Anki 模板。

> [!NOTE]
> 所有生成的音频都会直接保存进 Anki 媒体库，**只有生成那一刻需要联网或启动本地引擎**；之后在电脑和手机（AnkiDroid / AnkiMobile）复习时都是完全离线秒播的。

## 目录

- [前言](#前言)
- [功能一览](#功能一览)
- [下载与安装](#下载与安装)
- [配置与模板规则](#配置与模板规则)
- [联动本地 VOICEVOX](#联动本地-voicevox)
- [自定义 HTTP 与角色语音](#自定义-http-与角色语音)
- [常见问题](#常见问题)
- [开发与打包](#开发与打包)
- [反馈与相关项目](#反馈与相关项目)
- [开源协议](#开源协议)

## 功能一览

- **写完就自动配音**：添加或编辑卡片时，光标离开句子框就会在后台生成音频；直接按快捷键保存也会自动兜底补齐。旧卡片可在「浏览」里批量选中，右键一键补全（带进度条，随时可取消）。
- **保护已有词典发音**：默认跳过已含 `[sound:...]` 的字段（比如 Yomitan 抓来的词典原声）；想换声音或重录时，点一下工具栏小喇叭（`Ctrl+Shift+G`）即可。
- **懂日语注音格式**：自动清理 HTML 标签、完形填空标记和 `意識[いしき] 飛[と]んでた` 里的括号假名再朗读，断句更自然；遇到多音字也可以切换成按括号假名读。
- **任何模板都能配**：自由映射「来源字段 → 音频字段」，支持用 `|` 设置按顺序兜底（如 `SentenceFurigana | Sentence`）。英语卡可单独锁定 Edge 美音，哪怕全局用着 VOICEVOX 也不会用日语声线念英文。
- **中英双语界面**：默认跟随 Anki 界面语言，也能在设置窗口左下角随时切换中文或英文，无需重启。

### 内置语音引擎对比

| 引擎 | 支持语言 | 运行方式 | 需要 API Key | 适合场景 |
| :--- | :--- | :---: | :---: | :--- |
| **Edge TTS**（默认） | 全球几十种语言（日/英/中/韩/欧等） | 在线 | 否 | 零配置开箱即用，日常推荐 |
| **VOICEVOX** | 仅日语 | 本地离线 | 否 | 日语口语/角色声线，自然度极高 |
| **Google TTS** | 全球多语种 | 在线 | 否 | 轻量备用（长句自动按标点分段） |
| **自定义 HTTP** | 视后端服务而定 | 本地 / 在线 | 视后端而定 | GPT-SoVITS 角色模型、OpenAI 兼容接口 |

## 下载与安装

> [!IMPORTANT]
> 兼容 **Anki 23.10+ ~ 26.x**（Qt6，Windows / macOS / Linux 通用）。插件基于 Python 纯标准库编写，无需额外安装任何依赖。

1. **AnkiWeb 在线安装（推荐）**
   打开 Anki → **`工具 → 插件 → 获取插件...`**，输入代码 **`712284107`**，确认后重启 Anki 即可。
   直达页面：[ankiweb.net/shared/info/712284107](https://ankiweb.net/shared/info/712284107)

2. **通过 `.ankiaddon` 安装包安装**
   前往 [Releases](https://github.com/UenoSheep/hitsuji-auto-audio/releases/latest) 下载 `hitsuji-auto-audio-v1.0.0.ankiaddon`，双击安装（或 `工具 → 插件 → 从文件安装`），重启 Anki。

<details>
<summary>Windows 本地开发安装脚本（开发者用）</summary>

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install_local.ps1
```

脚本会把 `addon/` 复制到 `%APPDATA%\Anki2\addons21\hitsuji_auto_audio`，并自动保留已有的个人配置（`meta.json`）。重启 Anki 后生效。

</details>

## 配置与模板规则

打开 **`工具 → Hitsuji Auto Audio 设置...`**（或在插件列表中点击「配置」）：

| 标签页 | 用途 |
| :--- | :--- |
| **模板规则** | 增删改笔记类型与字段映射；引擎或声线留空时自动沿用默认设置 |
| **语音引擎** | 切换默认引擎、调语速和音调、拉取在线声线或本地角色，点「测试并试听」即时预览 |
| **触发与行为** | 开关失焦自动、添加兜底、保守模式、自动试听、假名处理方式、快捷键与超时时间 |

### 推荐规则（适配 Hitsuji v2.0.0 新版单字段 `Sentence`）

在「模板规则」页点击右下角 **「一键添加预设」** 即可自动导入（自动跳过已有规则，不重复添加）：

![一键添加预设菜单](assets/settings-rules-presets.png)

| 笔记类型 | 来源字段 | 目标音频字段 | 引擎 / 声线 |
| :--- | :--- | :--- | :--- |
| `Hitsuji-JP-Sentence` | `Expression` | `Audio` | *（继承默认）* |
| `Hitsuji-JP` | `Expression` | `ExpressionAudio` | *（继承默认）* |
| `Hitsuji-JP` | `SentenceFurigana \| Sentence` | `SentenceAudio` | *（继承默认）* |
| `Hitsuji-EN` | `Expression` | `ExpressionAudio` | `edge` / `en-US-AriaNeural` |
| `Hitsuji-EN` | `Sentence` | `SentenceAudio` | `edge` / `en-US-AriaNeural` |

> [!TIP]
> 推荐使用现代 Yomitan + 单字段 `Sentence` 的新版模板（`Hitsuji` v2.0.0）。`SentenceFurigana | Sentence` 会优先读取有注音的例句字段，留空时自动回退到 `Sentence`。

## 联动本地 VOICEVOX

如果你主要学日语，可以把插件连到本地的 [**VOICEVOX**](https://voicevox.hiroshiba.jp/)。它是一款免费的日语语音引擎，自带丰富的自然角色语音库（如 `ずんだもん`、`四国めたん`、`春日部つむぎ`、`九州そら`、`青山龍星` 等）。

VOICEVOX 完全在你自己电脑上运行：不用注册账号、不用 API Key、不需要联网。启动后它会在本机开一个轻量 HTTP 服务（默认 `http://127.0.0.1:50021`），插件直接连过去即可生成高自然度的日语口语音频。

### 配置步骤

1. 从 [voicevox.hiroshiba.jp](https://voicevox.hiroshiba.jp/) 下载并启动 **VOICEVOX**。首次打开点右上角「完了」关掉欢迎页，然后**最小化放后台就行**，软件里不用做其他操作。*(有 N 卡的话，可在 VOICEVOX「設定 → オプション」开启 GPU 加速。)*
2. 回到 Anki，打开 **`工具 → Hitsuji Auto Audio 设置... → 语音引擎`**，将 **默认引擎** 切到 **`VOICEVOX（本地离线）`**（服务地址保持 `http://127.0.0.1:50021`）。
3. 点击 **「拉取角色列表」** 加载全部可用角色和语气风格，选好声线后按需调节语速倍率或音高偏移。
4. 点击 **「测试并试听」** 确认出声，最后点右下角 **「保存」**。

![VOICEVOX 设置界面](assets/settings-voicevox.png)

> [!TIP]
> **VOICEVOX 仅支持日语**，其他语言请使用 Edge TTS 或 Google TTS。用「一键添加预设」时，`Hitsuji-EN` 会自动锁定 Edge 美音，不会用日语声线误读英文卡片。

## 自定义 HTTP 与角色语音

想接入自己喜欢的角色声音（例如本地部署的 **GPT-SoVITS v2**）或第三方兼容接口，在「语音引擎」中切换到 **`自定义 HTTP / GPT-SoVITS`**，选好预设点击 **「套用预设」** 即可。插件会根据返回音频的文件头自动识别 `wav` / `mp3` / `ogg` / `flac` 格式。

![自定义 HTTP / GPT-SoVITS 设置界面](assets/settings-custom-http.png)

<details>
<summary>展开查看三种内置预设的 URL 与 JSON 示例</summary>

#### 1. GPT-SoVITS v2（GET 请求）
适合启动 `api_v2.py` 时已经配置了默认参考音频的场景：
- URL：`http://127.0.0.1:9880/tts?text={text}&text_lang={lang}`

#### 2. GPT-SoVITS v2（POST JSON）
需要指定参考音频与台词时使用（Windows 路径建议用正斜杠 `/`）：
- URL：`http://127.0.0.1:9880/tts`
- 请求体：
```json
{
  "text": "{text}",
  "text_lang": "{lang}",
  "ref_audio_path": "D:/voices/ref.wav",
  "prompt_lang": "ja",
  "prompt_text": "参考音频对应的日文台词"
}
```

#### 3. OpenAI 兼容 `/v1/audio/speech`
- URL：`https://api.openai.com/v1/audio/speech`（可替换为兼容中转地址）
- 请求头：`{"Authorization": "Bearer YOUR_API_KEY"}`
- 请求体：
```json
{
  "model": "gpt-4o-mini-tts",
  "voice": "alloy",
  "input": "{text}",
  "response_format": "mp3"
}
```

</details>

## 常见问题

<details>
<summary>会覆盖我原来用 Yomitan 抓的单词发音吗？</summary>

不会。插件默认开启**保守模式**，失焦自动生成、添加兜底和批量生成都会跳过已经包含 `[sound:...]` 的字段。只有你主动点击工具栏小喇叭（`Ctrl+Shift+G`）或在批量弹窗里勾选「覆盖已有音频」时才会重新生成并覆盖。

</details>

<details>
<summary>手机端复习需要联网或者开着 VOICEVOX 吗？</summary>

都不需要。语音生成后会直接保存为音频文件并随 Anki 正常同步到手机，复习时在 AnkiDroid / AnkiMobile 上都是完全离线播放的。

</details>

<details>
<summary>遇到个别多音字或生僻汉字读错了怎么办？</summary>

可以点击 **`工具 → Hitsuji Auto Audio 设置... → 触发与行为`**，将「假名注音处理」从默认的「汉字整句」切换为「假名读音」，让插件优先按 `漢字[かな]` 或 `<ruby>` 里的假名朗读，再按 `Ctrl+Shift+G` 重录该卡即可。

</details>

<details>
<summary>为什么我自己的笔记类型没有自动出声音？</summary>

插件默认只预置了 `Hitsuji-JP-Sentence` 的规则。请在「模板规则」页点击「添加规则」（或点「一键添加预设」），确认「笔记类型」「来源字段」「目标音频字段」名称与你的模板完全一致并点击「保存」。

</details>

## 开发与打包

技术实现上完全基于 Python 标准库（零第三方 pip 依赖，纯标准库 WebSocket 客户端内置 `Sec-MS-GEC v2` 握手与 403 时钟偏移自动修正）。

```powershell
# 运行单元测试
python -m unittest discover -s tests -v

# 打包 .ankiaddon（用于上传 AnkiWeb 或 GitHub Releases）
python scripts/build_ankiaddon.py
```

## 反馈与相关项目

- 问题反馈与建议：[GitHub Issues](https://github.com/UenoSheep/hitsuji-auto-audio/issues)
- AnkiWeb 插件页：[Hitsuji Auto Audio (712284107)](https://ankiweb.net/shared/info/712284107)
- 配套卡片模板：[UenoSheep/hitsuji](https://github.com/UenoSheep/hitsuji)（`Hitsuji-JP` / `Hitsuji-EN` / `Hitsuji-JP-Sentence`）

## 开源协议

本项目基于 [MIT License](./LICENSE) 开源。
