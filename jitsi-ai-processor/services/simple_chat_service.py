"""
聊天服務 - 處理會議內容問答的業務邏輯
"""
from typing import Callable, Optional

import google.generativeai as genai  # type: ignore

from config import MODEL_NAME, CHAT_SYSTEM_INSTRUCTION_TEMPLATE


class SimpleChatService:
    """處理會議內容問答的聊天服務"""
    
    def __init__(self, model_name: str = MODEL_NAME):
        """
        初始化聊天服務
        
        Args:
            model_name: Gemini 模型名稱
        """
        self.model_name = model_name
        self.api_key: Optional[str] = None
        self.transcript_text: Optional[str] = None
        self.summary_text: Optional[str] = None
        self._chat = None
        self._model = None
    
    def _build_system_instruction(self, transcript_text: str, summary_text: str) -> str:
        """
        建立系統指令
        
        Args:
            transcript_text: 會議逐字稿
            summary_text: 會議摘要
            
        Returns:
            str: 系統指令文字
        """
        return CHAT_SYSTEM_INSTRUCTION_TEMPLATE.format(
            transcript_text=transcript_text,
            summary_text=summary_text
        )
    
    def initialize(
        self,
        api_key: str,
        transcript_text: str,
        summary_text: str,
        callback_error: Optional[Callable[[str], None]] = None
    ) -> None:
        """
        初始化聊天服務，設定 API Key、逐字稿和摘要
        
        Args:
            api_key: Gemini API Key
            transcript_text: 會議逐字稿
            summary_text: 會議摘要
            callback_error: 可選的回調函數，用於顯示錯誤
            
        Raises:
            ValueError: 如果逐字稿或摘要為空
            Exception: 配置 Gemini API 失敗
        """
        if not transcript_text or not transcript_text.strip():
            error_msg = "逐字稿內容為空，無法初始化聊天服務"
            if callback_error:
                callback_error(error_msg)
            raise ValueError(error_msg)
        
        if not summary_text or not summary_text.strip():
            error_msg = "摘要內容為空，無法初始化聊天服務"
            if callback_error:
                callback_error(error_msg)
            raise ValueError(error_msg)
        
        try:
            # 儲存參數
            self.api_key = api_key
            self.transcript_text = transcript_text
            self.summary_text = summary_text
            
            # 配置 Gemini API
            genai.configure(api_key=api_key)  # type: ignore
            
            # 建立系統指令
            system_instruction = self._build_system_instruction(transcript_text, summary_text)
            
            # 建立模型並設定系統指令
            self._model = genai.GenerativeModel(  # type: ignore
                model_name=self.model_name,
                system_instruction=system_instruction
            )
            
            # 初始化對話會話
            self._chat = self._model.start_chat(history=[])
            
        except Exception as e:
            error_msg = f"初始化聊天服務失敗：{e}"
            if callback_error:
                callback_error(error_msg)
            raise Exception(error_msg) from e
    
    def send_message(
        self,
        user_message: str,
        callback_error: Optional[Callable[[str], None]] = None
    ) -> str:
        """
        發送使用者訊息並獲取 AI 回應
        
        Args:
            user_message: 使用者的訊息
            callback_error: 可選的回調函數，用於顯示錯誤
            
        Returns:
            str: AI 的回應文字
            
        Raises:
            ValueError: 如果聊天服務尚未初始化或使用者訊息為空
            Exception: 呼叫 Gemini API 失敗或回傳格式無法解析
        """
        if self._chat is None or self._model is None:
            error_msg = "聊天服務尚未初始化，請先呼叫 initialize() 方法"
            if callback_error:
                callback_error(error_msg)
            raise ValueError(error_msg)
        
        if not user_message or not user_message.strip():
            error_msg = "使用者訊息為空"
            if callback_error:
                callback_error(error_msg)
            raise ValueError(error_msg)
        
        try:
            # 發送訊息並獲取回應
            response = self._chat.send_message(user_message)
            
            # 解析回應
            text = getattr(response, "text", None)
            if text:
                return text.strip()
            
            # 如果沒有 text 屬性，嘗試從 candidates 中提取
            candidates = getattr(response, "candidates", None)
            if candidates:
                parts = []
                for candidate in candidates:
                    content = getattr(candidate, "content", None)
                    if not content or not getattr(content, "parts", None):
                        continue
                    for part in content.parts:
                        text_part = getattr(part, "text", "")
                        if text_part:
                            parts.append(text_part)
                if parts:
                    return "\n".join(parts).strip()
            
            error_msg = "Gemini 回傳格式無法解析"
            if callback_error:
                callback_error(error_msg)
            raise Exception(error_msg)
            
        except Exception as e:
            error_msg = f"呼叫 Gemini API 失敗：{e}"
            if callback_error:
                callback_error(error_msg)
            raise Exception(error_msg) from e
    
    def reset_chat(self) -> None:
        """
        重置對話歷史，重新開始新的對話
        """
        if self._model is None or self.api_key is None:
            return
        
        # 重新建立對話會話
        self._chat = self._model.start_chat(history=[])

