"""
配置模組 - 存放應用程式的所有配置常數
"""
import os
from pathlib import Path

# 目錄配置
# 在容器中使用 /recordings，本地開發使用 recordings
RECORDINGS_DIR = Path(os.getenv("RECORDINGS_DIR", "/recordings"))

# AI 模型配置
MODEL_NAME = "gemini-2.5-flash"
WHISPER_MODEL = "small"
PUNCTUATION_MODEL = os.getenv("PUNCTUATION_MODEL", "yeyupiaoling/PunctuationModel")
ENABLE_PUNCTUATION = os.getenv("ENABLE_PUNCTUATION", "true").lower() == "true"

# 摘要提示詞
INSTRUCTIONS = """
你是一個專業的中文會議助理。
請根據逐字稿內容，輸出一份報告，必須包含以下區塊並使用 Markdown 標題格式：
# 摘要
# 關鍵決策
# 待辦事項
每個區塊請使用條列式整理重點，確保內容清晰易讀。
注意：逐字稿可能包含一些轉錄錯誤，請在分析時適當理解上下文。
""".strip()

