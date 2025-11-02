# ⚡ 粵語語音輸入工具

> 專為 macOS 和 Apple Silicon 優化的粵語語音輸入工具，使用 MLX Whisper GPU 加速

[![macOS](https://img.shields.io/badge/macOS-Sonoma+-blue.svg)](https://www.apple.com/macos/)
[![Python](https://img.shields.io/badge/Python-3.12-green.svg)](https://www.python.org/)
[![MLX](https://img.shields.io/badge/MLX-Whisper-orange.svg)](https://github.com/ml-explore/mlx-whisper)

## ✨ 特點

- ⚡ **GPU 加速** - 使用 Apple Silicon MLX 框架，識別速度提升 5-10 倍
- 🎯 **高準確度** - 支援 Medium 和 Large-v3 模型
- ⏱️ **實時計時** - 菜單欄圖標顯示錄音時長
- ⌨️ **全局快捷鍵** - Ctrl+Space 在任何應用中觸發
- 🔄 **連續錄音** - 達到最大時長自動識別並繼續錄音
- 📋 **自動粘貼** - 識別完成自動粘貼到當前應用

## 📦 系統要求

- macOS Sonoma 或更新版本
- Apple Silicon (M1/M2/M3/M4 系列)
- Python 3.12
- ffmpeg

## 🚀 快速開始

### 1. 安裝依賴

```bash
# 安裝 Python 3.12
brew install python@3.12

# 安裝 ffmpeg
brew install ffmpeg

# 安裝 uv（快速 Python 包管理器）
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. 設置項目

```bash
# 克隆倉庫
git clone https://github.com/weykon/replace-mac-tts.git
cd replace-mac-tts

# 運行安裝腳本
./INSTALL.sh
```

### 3. 設置 HuggingFace（首次使用）

MLX Whisper 需要從 HuggingFace 下載模型：

```bash
# 登錄 HuggingFace
./LOGIN_HF.sh

# 下載 Medium 模型（推薦，769MB）
./DOWNLOAD_MLX_MODEL.sh
```

### 4. 啟動使用

```bash
# Medium 模型版本（推薦）
./START_MLX.command

# Large-v3 模型版本（最高準確度）
./START_MLX_LARGE.command
```

### 5. 授權輔助功能權限

首次使用全局快捷鍵需要授權：

1. 打開 **系統設置** → **隱私與安全性** → **輔助功能**
2. 勾選 **Terminal** 或運行程序的應用
3. 重新啟動應用

## 🎮 使用方法

### 基本操作

1. **按 Ctrl+Space** → 開始錄音（菜單欄圖標顯示 ⏱️ 計時）
2. **說粵語...**
3. **再按 Ctrl+Space** → 停止錄音
4. **等待 5-8 秒** → GPU 識別完成
5. **文字自動粘貼** → 完成！

### 連續錄音模式

默認開啟，適合長文輸入：

- 達到 30 秒時自動識別並輸出
- 立即開始新的錄音
- 可以不斷說話，文字會一段段自動粘貼
- 點擊菜單欄圖標可切換開關

## 📊 模型對比

| 模型 | 速度 | 準確度 | 大小 | 推薦場景 |
|------|------|--------|------|----------|
| **Medium** ⚡ | 5-8秒 | 高 | 769MB | **日常使用**（推薦） |
| **Large-v3** 🎯 | 10-15秒 | 最高 | 1.5GB | 重要文檔、會議記錄 |

## 🛠️ 項目結構

```
replace-mac-tts/
├── main_mlx.py              # Medium 模型主程序
├── main_mlx_large.py        # Large-v3 模型主程序
├── stt_engine_mlx.py        # MLX Whisper 語音引擎
├── audio_recorder.py        # 音頻錄製模塊
├── clipboard_manager.py     # 剪貼板管理
├── global_hotkey_simple.py  # 全局快捷鍵
├── config_simple.yaml       # 配置文件
├── requirements_mlx.txt     # Python 依賴
├── INSTALL.sh              # 安裝腳本
├── LOGIN_HF.sh             # HuggingFace 登錄
├── DOWNLOAD_MLX_MODEL.sh   # 模型下載腳本
├── START_MLX.command       # Medium 版本啟動
├── START_MLX_LARGE.command # Large 版本啟動
└── test_hotkey.py          # 快捷鍵測試工具
```

## ⚙️ 配置

編輯 `config_simple.yaml` 調整參數：

```yaml
model:
  size: medium           # 模型大小
  language: zh          # 語言
  fp16: true           # FP16 精度

audio:
  sample_rate: 16000   # 採樣率
  channels: 1          # 聲道數
  max_duration: 30     # 最大錄音時長（秒）
  silence_threshold: 0.01  # 靜音閾值
  silence_duration: 2.0    # 靜音持續時間（秒）

output:
  auto_paste: true     # 自動粘貼
  copy_to_clipboard: true  # 複製到剪貼板
```

## 🔧 故障排查

### 問題 1: 快捷鍵不工作

**解決**：
1. 檢查輔助功能權限
2. 運行測試：`python3 test_hotkey.py`
3. 重啟應用

### 問題 2: ffmpeg 錯誤

**解決**：
```bash
brew install ffmpeg
```

### 問題 3: 401 認證錯誤

**解決**：
```bash
./LOGIN_HF.sh
```

### 問題 4: 模型加載失敗

**解決**：
```bash
# 刪除緩存重新下載
rm -rf ~/.cache/huggingface/hub/models--mlx-community*
./DOWNLOAD_MLX_MODEL.sh
```

## 📝 關於粵語輸出

**重要說明**：Whisper 會將粵語語音轉換成標準中文文字。

例如：
- 你說：「我哋去食飯啦」（粵語）
- 輸出：「我們去吃飯了」（標準中文）

這是 Whisper 模型的設計特性，不是 Bug。詳細說明請參考 [關於粵語輸出.md](關於粵語輸出.md)。

## 🤝 貢獻

歡迎提交 Issue 和 Pull Request！

## 📄 授權

MIT License

## 🙏 致謝

- [MLX Whisper](https://github.com/ml-explore/mlx-whisper) - Apple Silicon GPU 加速
- [OpenAI Whisper](https://github.com/openai/whisper) - 語音識別模型
- [rumps](https://github.com/jaredks/rumps) - macOS 菜單欄應用框架

---

**⚡ 享受超快的粵語語音輸入！**
