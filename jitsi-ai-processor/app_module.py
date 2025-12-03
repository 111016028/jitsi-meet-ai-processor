#!/usr/bin/env python3
"""
Jitsi 會議智慧助理 - Streamlit Web 應用程式（模組化版本）
整合語音轉錄與會議摘要功能

這是模組化重構後的版本，將配置、UI 邏輯、轉錄服務和摘要服務分開。
原始 app.py 保留不變。
"""
from services import SummaryService, TranscriptionService
from ui.main_ui import MainUI


def main():
    """主程式入口"""
    # 初始化服務
    transcription_service = TranscriptionService()
    summary_service = SummaryService()
    
    # 初始化 UI
    ui = MainUI(transcription_service, summary_service)
    
    # 渲染 UI
    ui.render()


if __name__ == "__main__":
    main()

