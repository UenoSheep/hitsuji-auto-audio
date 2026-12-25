# Hitsuji Auto Audio

[English](README.md) | **简体中文**

专为 **Anki 23.10+ ~ 26.x**（Qt6）打造的**极简、零依赖**自动语音朗读（TTS）插件。完美适配 [`Hitsuji`](https://github.com/UenoSheep/hitsuji) 系列模板（`Hitsuji-JP-Sentence`、`Hitsuji-JP`、`Hitsuji-EN`），同时也支持任意模板与字段映射。

## 核心特性

- **开箱即用，零配置免费**：默认使用 **Microsoft Edge TTS**（`ja-JP-NanamiNeural` 自然日语女声），无需 API Key、无需安装额外 Python 包。纯标准库实现 WebSocket 客户端，内置 `Sec-MS-GEC v2` 握手与 403 时钟偏移自动修正。
- **内置中英双语界面**：默认自动跟随 Anki 界面语言（中文用户打开即全中文），设置窗口左下角也可随时一键切换「自动跟随 Anki / 简体中文 / English」，无需重启即可实时切换。
- **通用模板规则 & 一键预设**：支持配置多条「笔记类型 → 来源字段 → 目标音频字段」规则，支持按规则单独覆盖引擎/声线，并支持 **`|` 按顺序兜底字段**（如 `SentenceFurigana | Sentence`，自动读取第一个非空字段）。内置 **`Hitsuji-JP-Sentence`**、**`Hitsuji-JP` v2.0** 与 **`Hitsuji-EN` v2.0** 一键预设（英语预设自动锁定 Edge 美音，避免全局 VOICEVOX 日语默认声线误读英文）。
- **日语注音智能净化**：自动剔除 HTML 标签、完形填空标记、`[sound:...]` 以及 `<ruby>` / `漢字[かな]` 注音方括号与 Anki 分隔空格（`意識[いしき] 飛[と]んでた` → `意識飛んでた`），让整句语调断句更自然；也可切换为「优先读假名」。
- **三种触发 + 保守模式**：
  - **编辑器失焦自动**：光标离开来源字段且目标音频为空时，后台异步静默生成。
  - **点击「添加」兜底**：直接提交时若尚未生成音频，自动补齐（复用进行中的同一请求，不重复联网）。
  - **浏览器批量生成**：选中多张笔记 → 右键 / 编辑菜单一键批量补全（带进度条、取消按钮与结果汇总）。
  - **手动重录按钮**：编辑器工具栏小喇叭按钮（默认 `Ctrl+Shift+G`），强制覆盖当前卡片音频并默认试听。
- **多语音引擎内置**：
  - **Edge TTS**（默认，免费在线神经语音，支持拉取完整在线声线列表）
  - **VOICEVOX**（本地免费离线，支持一键拉取角色声线）
  - **Google TTS**（极简免费备用，长句自动按标点分段拼接）
  - **自定义 HTTP / GPT-SoVITS**（支持 GET/POST 自定义接口，预置 **GPT-SoVITS v2** 与 **OpenAI 兼容接口**模板）

## 安装方法

- **`.ankiaddon` 安装包**：从 Releases 下载 `hitsuji-auto-audio-v1.0.0.ankiaddon`，双击安装（或 `工具 → 插件 → 从文件安装`）。
- **AnkiWeb**：即将上架。
- **本地开发安装（Windows）**：运行 `powershell -ExecutionPolicy Bypass -File scripts/install_local.ps1`，重启 Anki 即可生效。

## 设置说明

打开 **`工具 → Hitsuji Auto Audio 设置...`**（或在插件列表中点击「配置」）：

1. **模板规则**：增删改笔记类型与字段映射；留空引擎/声线时自动继承默认引擎设置。
2. **语音引擎**：切换默认引擎、调节语速/音调、拉取在线声线或本地角色列表，点击 **测试并试听** 即可即时测试。
3. **触发与行为**：开关失焦自动、添加兜底、保守模式、是否自动试听、假名处理方式、手动快捷键及超时时间。

### 推荐规则（适配 Hitsuji v2.0.0 新版单字段 `Sentence`）

可在设置窗口「模板规则」页点击右下角 **「一键添加预设」** 自动导入：

![一键添加预设菜单](assets/settings-rules-presets.png)

| 笔记类型 | 来源字段 | 目标音频字段 | 引擎 / 声线 |
| :--- | :--- | :--- | :--- |
| `Hitsuji-JP-Sentence` | `Expression` | `Audio` | *（继承默认）* |
| `Hitsuji-JP` | `Expression` | `ExpressionAudio` | *（继承默认）* |
| `Hitsuji-JP` | `SentenceFurigana \| Sentence` | `SentenceAudio` | *（继承默认）* |
| `Hitsuji-EN` | `Expression` | `ExpressionAudio` | `edge` / `en-US-AriaNeural` |
| `Hitsuji-EN` | `Sentence` | `SentenceAudio` | `edge` / `en-US-AriaNeural` |

> **说明**：推荐使用现代 Yomitan + 单字段 `Sentence` 的新版模板（`Hitsuji` v2.0.0）。开启默认保守模式时，Yomitan 已抓到的词典原声会被自动跳过，不会覆盖。

## 联动本地 VOICEVOX（免费离线高自然度日语）

**Hitsuji Auto Audio** 原生支持联动 [**VOICEVOX**](https://voicevox.hiroshiba.jp/)。VOICEVOX 是一款免费的日语文本转语音引擎，拥有丰富的自然角色语音库（例如 `ずんだもん`、`四国めたん`、`春日部つむぎ`、`九州そら`、`青山龍星` 等）。

它**完全在你的计算机本地运行**：无需注册账号、无需 API Key，也没有网络往返；启动后会在本机提供轻量 HTTP 引擎（默认 `http://127.0.0.1:50021`），本插件直接与之通信，口语自然度远超传统机械 TTS。

### 配置步骤

1. 从 [voicevox.hiroshiba.jp](https://voicevox.hiroshiba.jp/) 下载并启动 **VOICEVOX**。首次打开点右上角「完了」关闭欢迎页后，**最小化放后台运行即可**，软件里无需任何操作 *（若有 N 卡，可在 VOICEVOX「設定 → オプション」开启 GPU 加速）*。
2. 回到 Anki，打开 **`工具 → Hitsuji Auto Audio 设置... → 语音引擎`**，将 **默认引擎** 切换为 **`VOICEVOX（本地离线）`**（服务地址保持默认 `http://127.0.0.1:50021`）。
3. 点击 **「拉取角色列表」** 自动加载所有可用角色与语气风格，选择喜欢的声线并按需调节语速倍率 / 音高偏移。
4. 点击 **「测试并试听」** 确认出声后，点击右下角 **「保存」**。

![VOICEVOX 设置界面](assets/settings-voicevox.png)

> **提示**：只有在**生成新音频的那一刻**需要后台开着 VOICEVOX；音频写入 Anki 媒体库后，关掉软件或同步到手机（AnkiDroid / AnkiMobile）复习均可完全离线秒播。*(搭配「一键添加预设」时，`Hitsuji-EN` 会自动锁定 Edge 美音，不会用 VOICEVOX 日语声线误读英文卡片。)*

## 进阶：接入本地角色语音（GPT-SoVITS / 自定义 HTTP）

在「语音引擎」中切换到 **自定义 HTTP / GPT-SoVITS** 并点击对应预设：

- **GPT-SoVITS v2 (GET)**：`http://127.0.0.1:9880/tts?text={text}&text_lang={lang}`
- **GPT-SoVITS v2 (POST JSON)**：`http://127.0.0.1:9880/tts`，填入你的参考音频（`ref_audio_path`、`prompt_lang`、`prompt_text`）。
- **OpenAI 兼容 `/v1/audio/speech`**：POST JSON 并填入 `Authorization: Bearer YOUR_API_KEY`。

插件会根据返回音频的文件头自动识别 `wav` / `mp3` / `ogg` / `flac` 格式。

![自定义 HTTP / GPT-SoVITS 设置界面](assets/settings-custom-http.png)

## 开发与打包

```powershell
# 运行单元测试
python -m unittest discover -s tests -v

# 打包 .ankiaddon（用于上传 AnkiWeb 或 GitHub Releases）
python scripts/build_ankiaddon.py
```

## 开源协议

MIT License.
