# Offline Voice IME

Windows 離線語音輸入工具。按一下熱鍵開始錄音，再按一下停止；程式會用本機語音辨識轉文字，交給本機 Ollama 或 LM Studio 大模型優化成自然繁中，最後貼到目前游標位置。

## 功能

- Windows 背景執行與系統匣狀態提示。
- 全域熱鍵切換錄音，預設 `<ctrl>+<alt>+<space>`。
- 語音辨識預設 `faster-whisper`，保留 `whisper.cpp` provider。
- LLM 支援 Ollama 與 LM Studio OpenAI 相容 API。
- Ollama 預設 `http://127.0.0.1:11434`、模型 `qwen2.5:7b`。
- 本地 SQLite 詞庫自動學習常用詞和專有名詞。
- LLM 失敗或逾時時，回退為基本清理後的辨識文字。

## 安裝

```powershell
cd E:\Codex_project\8_遊戲開發
.\install.ps1
```

第一次使用 `faster-whisper` 會需要模型檔。模型下載完成後，日常辨識可以離線執行。若已經有本地 Hugging Face / faster-whisper 快取，可以直接使用。

## 啟動

```powershell
.\run.ps1
```

或：

```powershell
python -m offline_voice_ime --config .\config.toml run
```

系統匣圖示顏色：

- 灰色：待機
- 紅色：錄音中
- 藍色：辨識中
- 紫色：LLM 優化中
- 綠色：完成
- 橘色：錯誤

## 常用命令

檢查本機 LLM：

```powershell
python -m offline_voice_ime --config .\config.toml health
```

辨識既有 WAV 檔並輸出口語優化結果：

```powershell
python -m offline_voice_ime --config .\config.toml transcribe .\sample.wav
```

只測試文字優化和詞庫：

```powershell
python -m offline_voice_ime --config .\config.toml polish "嗯那個我今天想要打開 Ollama 測試 qwen2.5"
```

## 設定

主要設定都在 `config.toml`：

- `[app].hotkey`：全域熱鍵，格式使用 pynput，例如 `<ctrl>+<alt>+<space>`。
- `[stt].engine`：`faster_whisper` 或 `whisper_cpp`。
- `[stt].model_size`：例如 `base`、`small`、`medium`。
- `[llm].backend`：`ollama` 或 `lmstudio`。
- `[llm.ollama].model`：預設 `qwen2.5:7b`。
- `[vocabulary].database_path`：本地詞庫位置。

## 隱私

錄音暫存、辨識結果、詞庫和設定都留在本機。除非你把 API URL 指向遠端服務，程式不會主動使用雲端 API。
