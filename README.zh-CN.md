# Hitsuji Auto Audio

[English](README.md) | **简体中文**

给你的 Anki 卡片自动配音，让语音朗读你正在学的日语、英语或其他外语句子。

用 Yomitan 挖卡时，单词通常自带发音，但例句往往是静音的；自己在 Anki 里手打句子、整理口语表达时，更是没时间一张张找音频。**Hitsuji Auto Audio** 就是为了省掉这一步：写完句子切到下一格，它会在后台悄悄把自然语音合成好存进卡片，之后电脑和手机复习都能直接离线听。

内置了 [Hitsuji](https://github.com/UenoSheep/hitsuji) 系列模板的一键规则，也支持你自己常用的任意 Anki 模板（兼容 Anki 23.10+ ~ 26.x）。

## 它能做什么

- **写完就自动配音**：添加或编辑卡片时，光标离开句子框就会在后台生成音频；直接按快捷键保存也会自动兜底补齐。旧卡片可以在「浏览」里批量选中，右键一键补全（带进度条，随时可取消）。
- **保护已有词典发音**：默认跳过已经有音频的字段（比如 Yomitan 抓来的词典原声），想换声音或重录时点一下工具栏小喇叭（`Ctrl+Shift+G`）即可。
- **免费开箱用，覆盖多语种**：默认微软 Edge 神经语音支持全球几十种语言（日语、英语、中文、韩语、法语、德语、西语等），完全免费、不用填 API Key。**学日语的话**，还可以连本机 VOICEVOX 用动漫/口语声线离线配音。另外也内置 Google TTS 备用和自定义 HTTP 接口（可接 GPT-SoVITS 角色模型或 OpenAI 语音）。
- **懂日语注音格式**：自动清理 HTML 标签、完形填空标记和 `意識[いしき] 飛[と]んでた` 里的括号假名再朗读，断句更自然；遇到多音字也可以切换成按括号假名读。
- **任何模板都能配**：自由映射「来源字段 → 音频字段」，支持用 `|` 设置按顺序兜底（如 `SentenceFurigana | Sentence`）。内置 `Hitsuji` v2.0 三套模板的一键预设，英语卡会自动锁定 Edge 美音，哪怕全局用着 VOICEVOX 也不会用日语声线念英文。
- **中英双语界面**：默认跟着你的 Anki 界面语言走，也能在设置窗口左下角随时切中文或英文，无需重启。

## 安装方法

- **`.ankiaddon` 安装包**：从 Releases 下载 `hitsuji-auto-audio-v1.0.0.ankiaddon`，双击安装（或 `工具 → 插件 → 从文件安装`），重启 Anki 即可。
- **AnkiWeb**：即将上架。
- **本地开发安装（Windows）**：运行 `powershell -ExecutionPolicy Bypass -File scripts/install_local.ps1`，重启 Anki 即可。

## 设置说明

打开 **`工具 → Hitsuji Auto Audio 设置...`**（或在插件列表中点击「配置」）：

1. **模板规则**：增删改笔记类型与字段映射；引擎或声线留空时自动沿用默认设置。
2. **语音引擎**：切换默认引擎、调语速和音调、拉取在线声线或本地角色列表，点 **测试并试听** 就能直接听效果。
3. **触发与行为**：开关失焦自动、添加兜底、保守模式、是否自动试听、假名处理方式、手动快捷键及超时时间。

### 推荐规则（适配 Hitsuji v2.0.0 新版单字段 `Sentence`）

在「模板规则」页点右下角 **「一键添加预设」** 即可自动导入：

![一键添加预设菜单](assets/settings-rules-presets.png)

| 笔记类型 | 来源字段 | 目标音频字段 | 引擎 / 声线 |
| :--- | :--- | :--- | :--- |
| `Hitsuji-JP-Sentence` | `Expression` | `Audio` | *（继承默认）* |
| `Hitsuji-JP` | `Expression` | `ExpressionAudio` | *（继承默认）* |
| `Hitsuji-JP` | `SentenceFurigana \| Sentence` | `SentenceAudio` | *（继承默认）* |
| `Hitsuji-EN` | `Expression` | `ExpressionAudio` | `edge` / `en-US-AriaNeural` |
| `Hitsuji-EN` | `Sentence` | `SentenceAudio` | `edge` / `en-US-AriaNeural` |

> **提示**：推荐使用现代 Yomitan + 单字段 `Sentence` 的新版模板（`Hitsuji` v2.0.0）。开启默认保守模式时，Yomitan 已抓到的词典原声会自动跳过，不会覆盖。

## 联动本地 VOICEVOX（日语离线声线）

如果你主要学日语，可以把插件连到本地的 [**VOICEVOX**](https://voicevox.hiroshiba.jp/)。它是一款免费的日语语音引擎，自带丰富的自然角色语音库（比如 `ずんだもん`、`四国めたん`、`春日部つむぎ`、`九州そら`、`青山龍星` 等）。*（注：VOICEVOX 仅支持日语；其他语言请使用 Edge TTS 或 Google TTS。）*

VOICEVOX 完全在你自己电脑上跑：不用注册账号、不用 API Key、不需要联网。启动后它会在本机开一个轻量 HTTP 服务（默认 `http://127.0.0.1:50021`），插件直接连过去就能生成非常自然的日语口语音频。

### 配置步骤

1. 从 [voicevox.hiroshiba.jp](https://voicevox.hiroshiba.jp/) 下载并启动 **VOICEVOX**。首次打开点右上角「完了」关掉欢迎页，然后**最小化放后台就行**，软件里什么都不用操作 *（有 N 卡的话，可以在 VOICEVOX「設定 → オプション」打开 GPU 加速）*。
2. 回到 Anki，打开 **`工具 → Hitsuji Auto Audio 设置... → 语音引擎`**，把 **默认引擎** 切到 **`VOICEVOX（本地离线）`**（服务地址保持 `http://127.0.0.1:50021`）。
3. 点 **「拉取角色列表」** 加载全部可用角色和语气风格，选一个喜欢的声音，按需调一下语速倍率或音高偏移。
4. 点 **「测试并试听」** 听到声音后，点右下角 **「保存」**。

![VOICEVOX 设置界面](assets/settings-voicevox.png)

> 只有在**生成新音频的那一刻**需要开着 VOICEVOX；音频存进 Anki 媒体库后，关掉软件或同步到手机（AnkiDroid / AnkiMobile）复习都能直接离线播。*(用「一键添加预设」时，`Hitsuji-EN` 会自动锁定 Edge 美音，不会拿日语声线去念英文卡片。)*

## 进阶：接入本地角色语音（GPT-SoVITS / 自定义 HTTP）

想用自己喜欢的角色声音（比如用 GPT-SoVITS 克隆的本地模型）或第三方 API，可以在「语音引擎」里切到 **自定义 HTTP / GPT-SoVITS**，套用预设后微调参数即可：

- **GPT-SoVITS v2 (GET)**：`http://127.0.0.1:9880/tts?text={text}&text_lang={lang}`
- **GPT-SoVITS v2 (POST JSON)**：`http://127.0.0.1:9880/tts`，填入你的参考音频（`ref_audio_path`、`prompt_lang`、`prompt_text`）。
- **OpenAI 兼容 `/v1/audio/speech`**：POST JSON 并填入 `Authorization: Bearer YOUR_API_KEY`。

插件会根据返回文件头自动识别 `wav` / `mp3` / `ogg` / `flac` 格式。

![自定义 HTTP / GPT-SoVITS 设置界面](assets/settings-custom-http.png)

## 开发与打包

技术实现上完全基于 Python 标准库（零第三方 pip 依赖，纯标准库 WebSocket 客户端内置 `Sec-MS-GEC v2` 握手与 403 时钟偏移自动修正），兼容 Anki 23.10+ ~ 26.x（Qt6）。

```powershell
# 运行单元测试
python -m unittest discover -s tests -v

# 打包 .ankiaddon（用于上传 AnkiWeb 或 GitHub Releases）
python scripts/build_ankiaddon.py
```

## 开源协议

MIT License.
