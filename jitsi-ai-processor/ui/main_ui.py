"""
主 UI 邏輯 - Streamlit 介面的主要 UI 元件
"""
from pathlib import Path
from typing import Optional

import streamlit as st

from services import SimpleChatService, SummaryService, TranscriptionService
from ui.file_selector import FileSelector


class MainUI:
    """主 UI 類別 - 管理 Streamlit 介面的主要邏輯"""
    
    def __init__(
        self,
        transcription_service: TranscriptionService,
        summary_service: SummaryService
    ):
        """
        初始化主 UI
        
        Args:
            transcription_service: 轉錄服務實例
            summary_service: 摘要服務實例
        """
        self.transcription_service = transcription_service
        self.summary_service = summary_service
        self.file_selector = FileSelector()
        
        # 初始化 session state
        if "chat_service" not in st.session_state:
            st.session_state.chat_service = None
        if "chat_messages" not in st.session_state:
            st.session_state.chat_messages = []
        if "transcript" not in st.session_state:
            st.session_state.transcript = None
        if "summary" not in st.session_state:
            st.session_state.summary = None
        if "api_key" not in st.session_state:
            st.session_state.api_key = None
        if "selected_file_stem" not in st.session_state:
            st.session_state.selected_file_stem = None
    
    def render_header(self) -> None:
        """渲染頁面標題"""
        st.set_page_config(
            page_title="Jitsi 會議智慧助理",
            page_icon="🎤",
            layout="wide"
        )
        st.title("🎤 Jitsi 會議智慧助理")
        st.markdown("---")
    
    def render_no_files_warning(self) -> None:
        """渲染沒有檔案的警告訊息"""
        recordings_dir = self.file_selector.get_recordings_directory()
        st.warning(f"在 `{recordings_dir}` 目錄下找不到任何 .mp4 檔案。")
        st.info(f"請確認錄影檔已放置在 `{recordings_dir}` 目錄中。")
    
    def render_api_key_input(self) -> str:
        """
        渲染 API Key 輸入框
        
        Returns:
            str: 輸入的 API Key
        """
        return st.text_input(
            "Google Gemini API Key",
            type="password",
            help="請輸入您的 Google Gemini API Key"
        )
    
    def render_file_selector(
        self,
        mp4_files: list[tuple[str, Path]]
    ) -> Optional[Path]:
        """
        渲染檔案選擇下拉選單
        
        Args:
            mp4_files: MP4 檔案列表
            
        Returns:
            Optional[Path]: 選中的檔案路徑，如果沒有檔案則返回 None
        """
        if not mp4_files:
            return None
        
        file_options = [
            self.file_selector.format_file_option(name, path)
            for name, path in mp4_files
        ]
        
        selected_index = st.selectbox(
            "選擇要分析的錄影檔",
            range(len(file_options)),
            format_func=lambda x: file_options[x],
            help="選擇要進行轉錄和摘要的 MP4 檔案"
        )
        
        return mp4_files[selected_index][1]
    
    def render_transcript_preview(self, transcript: str) -> None:
        """
        渲染轉錄內容預覽
        
        Args:
            transcript: 轉錄文字內容
        """
        with st.expander("📝 轉錄內容預覽（點擊展開）", expanded=False):
            st.text_area(
                "轉錄文字",
                transcript,
                height=200,
                disabled=True,
                label_visibility="collapsed"
            )
    
    def render_summary_report(
        self,
        summary: str,
        file_stem: str
    ) -> None:
        """
        渲染摘要報告和下載按鈕
        
        Args:
            summary: 摘要內容
            file_stem: 檔案名稱（不含副檔名）
        """
        st.markdown("---")
        st.subheader("📊 會議摘要報告")
        st.markdown(summary)
        
        # 提供下載按鈕
        st.download_button(
            label="💾 下載摘要報告",
            data=summary,
            file_name=f"{file_stem}.md",
            mime="text/markdown"
        )
    
    def render_chat_interface(
        self,
        api_key: str,
        transcript: str,
        summary: str
    ) -> None:
        """
        渲染聊天介面
        
        Args:
            api_key: Gemini API Key
            transcript: 會議逐字稿
            summary: 會議摘要
        """
        st.markdown("---")
        st.subheader("💬 會議內容問答")
        
        # 初始化聊天服務
        if st.session_state.chat_service is None:
            try:
                chat_service = SimpleChatService()
                chat_service.initialize(
                    api_key,
                    transcript,
                    summary,
                    callback_error=self._error_callback
                )
                st.session_state.chat_service = chat_service
                st.session_state.chat_messages = []
            except Exception as e:
                st.error(f"初始化聊天服務失敗：{e}")
                return
        
        # 顯示對話歷史
        chat_container = st.container()
        with chat_container:
            for message in st.session_state.chat_messages:
                role = message["role"]
                content = message["content"]
                if role == "user":
                    with st.chat_message("user"):
                        st.write(content)
                else:
                    with st.chat_message("assistant"):
                        st.write(content)
        
        # 重置對話按鈕
        col1, col2 = st.columns([1, 5])
        with col1:
            if st.button("🔄 重置對話", use_container_width=True):
                if st.session_state.chat_service:
                    st.session_state.chat_service.reset_chat()
                st.session_state.chat_messages = []
                st.rerun()
        
        # 使用者輸入
        user_input = st.chat_input("請輸入您的問題...")
        
        if user_input:
            # 顯示使用者訊息
            st.session_state.chat_messages.append({"role": "user", "content": user_input})
            
            # 獲取 AI 回應
            try:
                with st.spinner("正在思考..."):
                    response = st.session_state.chat_service.send_message(
                        user_input,
                        callback_error=self._error_callback
                    )
                    st.session_state.chat_messages.append({"role": "assistant", "content": response})
                    st.rerun()
            except Exception as e:
                st.error(f"發送訊息失敗：{e}")
    
    def _info_callback(self, message: str) -> None:
        """包裝 st.info 以符合回調函數類型要求"""
        st.info(message)
    
    def _error_callback(self, message: str) -> None:
        """包裝 st.error 以符合回調函數類型要求"""
        st.error(message)
    
    def process_video(
        self,
        video_path: Path,
        api_key: str
    ) -> tuple[Optional[str], Optional[str]]:
        """
        處理影片轉錄和摘要生成
        
        Args:
            video_path: 影片檔案路徑
            api_key: Gemini API Key
            
        Returns:
            tuple[Optional[str], Optional[str]]: (轉錄內容, 摘要內容)
        """
        transcript = None
        summary = None
        
        # 執行轉錄
        with st.spinner("正在處理轉錄..."):
            try:
                transcript = self.transcription_service.transcribe_video(
                    video_path,
                    callback_info=self._info_callback
                )
            except Exception as e:
                st.error(f"轉錄失敗：{e}")
                return None, None
        
        if not transcript:
            st.error("轉錄失敗，無法繼續")
            return None, None
        
        # 顯示轉錄預覽
        self.render_transcript_preview(transcript)
        
        # 執行摘要
        with st.spinner("正在生成摘要..."):
            try:
                summary = self.summary_service.generate_summary(
                    api_key,
                    transcript,
                    callback_info=self._info_callback,
                    callback_error=self._error_callback
                )
            except Exception as e:
                st.error(f"摘要生成失敗：{e}")
                return transcript, None
        
        return transcript, summary
    
    def render(self) -> None:
        """渲染完整的 UI 介面"""
        self.render_header()
        
        # 取得 MP4 檔案列表
        mp4_files = self.file_selector.get_mp4_files()
        
        if not mp4_files:
            self.render_no_files_warning()
            return
        
        # API Key 輸入框
        api_key = self.render_api_key_input()
        
        # 檔案選擇下拉選單
        selected_file_path = self.render_file_selector(mp4_files)
        
        if selected_file_path is None:
            return
        
        # 開始分析按鈕
        if st.button("🚀 開始分析", type="primary", use_container_width=True):
            # 檢查 API Key
            if not api_key or not api_key.strip():
                st.error("❌ 請輸入 Google Gemini API Key")
                return
            
            # 重置聊天服務（選擇新檔案時）
            st.session_state.chat_service = None
            st.session_state.chat_messages = []
            st.session_state.transcript = None
            st.session_state.summary = None
            
            # 顯示選中的檔案資訊
            st.info(f"📹 選中的檔案：{selected_file_path.name}")
            
            # 處理影片
            transcript, summary = self.process_video(
                selected_file_path,
                api_key
            )
            
            if summary and transcript:
                # 保存到 session_state
                st.session_state.transcript = transcript
                st.session_state.summary = summary
                st.session_state.api_key = api_key
                st.session_state.selected_file_stem = selected_file_path.stem
                
                self.render_summary_report(
                    summary,
                    selected_file_path.stem
                )
                
                # 顯示聊天介面
                self.render_chat_interface(
                    api_key,
                    transcript,
                    summary
                )
        
        # 如果已經有摘要和逐字稿，顯示它們（用於頁面重新渲染後保持狀態）
        elif st.session_state.summary and st.session_state.transcript:
            # 顯示選中的檔案資訊
            if st.session_state.selected_file_stem:
                st.info(f"📹 已分析的檔案：{st.session_state.selected_file_stem}")
            
            # 顯示轉錄預覽
            self.render_transcript_preview(st.session_state.transcript)
            
            # 顯示摘要報告
            if st.session_state.selected_file_stem:
                self.render_summary_report(
                    st.session_state.summary,
                    st.session_state.selected_file_stem
                )
            
            # 顯示聊天介面
            if st.session_state.api_key:
                self.render_chat_interface(
                    st.session_state.api_key,
                    st.session_state.transcript,
                    st.session_state.summary
                )

