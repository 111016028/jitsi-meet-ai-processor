# 模組化專案結構說明

本專案已重構為模組化結構，將配置、UI 邏輯、轉錄服務和摘要服務分開，以提高程式碼的可維護性。

## 專案結構

```
jitsi_ai_processor/
├── app.py                    # 原始應用程式（保留不變）
├── app_module.py            # 模組化版本的主入口
├── config/                  # 配置模組
│   └── __init__.py         # 配置常數（模型名稱、提示詞等）
├── services/                # 業務邏輯服務
│   ├── __init__.py
│   ├── transcription_service.py  # 轉錄服務
│   └── summary_service.py        # 摘要服務
├── ui/                      # UI 邏輯模組
│   ├── __init__.py
│   ├── file_selector.py    # 檔案選擇器邏輯
│   └── main_ui.py          # 主 UI 邏輯
└── recordings/              # 錄影檔目錄
```

## 模組說明

### 1. config 模組
存放所有配置常數：
- `RECORDINGS_DIR`: 錄影檔目錄路徑
- `MODEL_NAME`: Gemini 模型名稱
- `WHISPER_MODEL`: Whisper 模型名稱
- `INSTRUCTIONS`: 摘要生成提示詞

### 2. services 模組

#### TranscriptionService
處理影片轉錄業務邏輯：
- `transcribe_video()`: 轉錄影片檔案
- `get_transcript_file_path()`: 取得轉錄檔案路徑
- 支援延遲載入 Whisper 模型以提升效能
- 自動檢查並使用已存在的轉錄檔案

#### SummaryService
處理會議摘要生成業務邏輯：
- `generate_summary()`: 使用 Gemini API 生成摘要
- 處理 API 回應的各種格式
- 提供錯誤處理機制

### 3. ui 模組

#### FileSelector
處理檔案選擇相關邏輯：
- `get_mp4_files()`: 取得錄影檔列表
- `format_file_option()`: 格式化檔案選項顯示

#### MainUI
主 UI 類別，管理 Streamlit 介面：
- `render_header()`: 渲染頁面標題
- `render_api_key_input()`: 渲染 API Key 輸入框
- `render_file_selector()`: 渲染檔案選擇器
- `render_transcript_preview()`: 渲染轉錄預覽
- `render_summary_report()`: 渲染摘要報告
- `process_video()`: 處理影片轉錄和摘要流程

## 使用方式

### 使用原始版本
```bash
python -m streamlit run app.py
```

### 使用模組化版本
```bash
python -m streamlit run app_module.py
```

兩個版本功能完全相同，只是程式碼結構不同。

## 優勢

1. **關注點分離**: 配置、業務邏輯和 UI 完全分離
2. **可測試性**: 服務類別可以獨立測試
3. **可維護性**: 修改配置或業務邏輯不會影響 UI 代碼
4. **可擴展性**: 易於添加新功能或修改現有功能
5. **代碼重用**: 服務可以在其他應用中重用

## 依賴關係

```
app_module.py
  ├── services (TranscriptionService, SummaryService)
  │     └── config (配置常數)
  └── ui (MainUI)
        └── services (使用服務)
        └── config (使用配置)
```

## 注意事項

- `app.py` 保持原樣不變，可繼續使用
- 模組化版本功能與原始版本完全相同
- 所有服務都支援可選的回調函數（callback），方便在 UI 中顯示進度訊息

