"""
摘要服務 - 處理會議摘要生成的業務邏輯
"""
from typing import Callable, Optional

import google.generativeai as genai  # type: ignore

from config import MODEL_NAME, INSTRUCTIONS


class SummaryService:
    """處理會議摘要生成服務"""
    
    def __init__(self, model_name: str = MODEL_NAME):
        """
        初始化摘要服務
        
        Args:
            model_name: Gemini 模型名稱
        """
        self.model_name = model_name
        self._is_configured = False
    
    def generate_summary(
        self,
        api_key: str,
        transcript: str,
        callback_info: Optional[Callable[[str], None]] = None,
        callback_error: Optional[Callable[[str], None]] = None
    ) -> str:
        """
        使用 Google Gemini 生成會議摘要。
        
        Args:
            api_key: Gemini API Key
            transcript: 轉錄文字
            callback_info: 可選的回調函數，用於顯示資訊
            callback_error: 可選的回調函數，用於顯示錯誤
            
        Returns:
            str: Markdown 格式的摘要報告
            
        Raises:
            ValueError: 如果轉錄內容為空
            Exception: 呼叫 Gemini API 失敗或回傳格式無法解析
        """
        if not transcript or not transcript.strip():
            error_msg = "轉錄內容為空，無法生成摘要"
            if callback_error:
                callback_error(error_msg)
            raise ValueError(error_msg)
        
        try:
            # 配置 Gemini API
            genai.configure(api_key=api_key)  # type: ignore
            model = genai.GenerativeModel(model_name=self.model_name)  # type: ignore
            
            prompt = f"{INSTRUCTIONS}\n\n以下是逐字稿原文：\n\n{transcript}"
            
            if callback_info:
                callback_info("正在生成會議摘要...")
            response = model.generate_content(prompt)
            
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

