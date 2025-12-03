"""
轉錄服務 - 處理影片轉錄的業務邏輯
"""
from pathlib import Path
from typing import Callable, Optional

import whisper

from config import WHISPER_MODEL, ENABLE_PUNCTUATION, PUNCTUATION_MODEL
from .punctuation_service import PunctuationService


class TranscriptionService:
    """處理影片轉錄服務"""
    
    def __init__(self, whisper_model: str = WHISPER_MODEL):
        """
        初始化轉錄服務
        
        Args:
            whisper_model: Whisper 模型名稱
        """
        self.whisper_model = whisper_model
        self._model: Optional[whisper.Whisper] = None
        self._punctuation_service: Optional[PunctuationService] = None
    
    def _get_model(self) -> whisper.Whisper:
        """取得 Whisper 模型（延遲載入）"""
        if self._model is None:
            self._model = whisper.load_model(self.whisper_model)
        return self._model
    
    def transcribe_video(
        self, 
        video_path: Path,
        callback_info: Optional[Callable[[str], None]] = None
    ) -> str:
        """
        轉錄影片檔案為文字，如果同名的 .txt 檔已存在則直接讀取。
        
        Args:
            video_path: 影片檔案路徑
            callback_info: 可選的回調函數，用於顯示資訊（例如 st.info）
            
        Returns:
            str: 轉錄文字內容
            
        Raises:
            FileNotFoundError: 如果影片檔案不存在
            Exception: 轉錄過程中發生的錯誤
        """
        if not video_path.exists():
            raise FileNotFoundError(f"影片檔案不存在：{video_path}")
        
        # 檢查是否已有轉錄檔
        txt_path = video_path.with_suffix('.txt')
        if txt_path.exists():
            if callback_info:
                callback_info(f"發現已存在的轉錄檔，直接讀取：{txt_path.name}")
            try:
                with open(txt_path, 'r', encoding='utf-8') as f:
                    return f.read().strip()
            except Exception as e:
                error_msg = f"讀取轉錄檔失敗：{e}"
                if callback_info:
                    callback_info(error_msg)
                raise Exception(error_msg) from e
        
        # 進行轉錄
        try:
            if callback_info:
                callback_info("正在載入 Whisper 模型...")
            model = self._get_model()
            
            if callback_info:
                callback_info(f"正在讀取音訊：{video_path.name}")
            audio = whisper.load_audio(str(video_path))
            
            if callback_info:
                callback_info("正在進行語音轉錄...")
            result = model.transcribe(audio)
            
            # 確保 result['text'] 是字串
            text_content = result.get('text', '')
            if isinstance(text_content, str):
                transcript_text = text_content.strip()
            else:
                transcript_text = str(text_content).strip()
            
            # 添加標點符號（如果啟用）
            if ENABLE_PUNCTUATION and transcript_text:
                try:
                    if callback_info:
                        callback_info("正在為文本添加標點符號...")
                    if self._punctuation_service is None:
                        self._punctuation_service = PunctuationService(PUNCTUATION_MODEL)
                    transcript_text = self._punctuation_service.add_punctuation(transcript_text)
                    if callback_info:
                        callback_info("標點符號添加完成")
                except Exception as e:
                    warning_msg = f"標點恢復處理失敗：{e}，使用原始文本"
                    if callback_info:
                        callback_info(warning_msg)
                    # 繼續使用原始文本，不中斷流程
            
            # 儲存轉錄結果
            try:
                with open(txt_path, 'w', encoding='utf-8') as f:
                    f.write(transcript_text)
                if callback_info:
                    callback_info(f"轉錄完成，已儲存至 {txt_path.name}")
            except Exception as e:
                warning_msg = f"轉錄完成，但儲存檔案失敗：{e}"
                if callback_info:
                    callback_info(warning_msg)
            
            return transcript_text
            
        except Exception as e:
            error_msg = f"轉錄過程中發生錯誤：{e}"
            if callback_info:
                callback_info(error_msg)
            raise Exception(error_msg) from e
    
    def get_transcript_file_path(self, video_path: Path) -> Path:
        """
        取得對應的轉錄檔案路徑
        
        Args:
            video_path: 影片檔案路徑
            
        Returns:
            Path: 轉錄檔案路徑
        """
        return video_path.with_suffix('.txt')

