"""
標點恢復服務 - 為中文文本添加標點符號
"""
from typing import Optional
import re

try:
    from transformers import AutoModelForTokenClassification, AutoTokenizer, pipeline
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False


class PunctuationService:
    """處理中文標點恢復服務"""
    
    # 標點符號標籤映射（常見的中文標點恢復模型標籤）
    PUNCTUATION_LABELS = {
        0: '',      # O - 無標點
        1: '，',    # COMMA - 逗號
        2: '。',    # PERIOD - 句號
        3: '？',    # QUESTION - 問號
        4: '！',    # EXCLAMATION - 驚嘆號
        5: '；',    # SEMICOLON - 分號
        6: '：',    # COLON - 冒號
    }
    
    def __init__(self, model_name: str = "yeyupiaoling/PunctuationModel"):
        """
        初始化標點恢復服務
        
        Args:
            model_name: Hugging Face 模型名稱
        """
        self.model_name = model_name
        self._model: Optional[AutoModelForTokenClassification] = None
        self._tokenizer: Optional[AutoTokenizer] = None
        self._pipeline = None
        self._max_length = 512  # BERT 模型的最大輸入長度
    
    def _get_model(self):
        """取得標點恢復模型（延遲載入）"""
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError(
                "transformers 和 torch 未安裝。請執行: pip install transformers torch"
            )
        
        if self._model is None or self._tokenizer is None:
            try:
                self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                self._model = AutoModelForTokenClassification.from_pretrained(self.model_name)
                self._model.eval()  # 設置為評估模式
            except Exception as e:
                raise Exception(f"載入標點恢復模型失敗：{e}") from e
        
        return self._model, self._tokenizer
    
    def add_punctuation(self, text: str) -> str:
        """
        為文本添加標點符號
        
        Args:
            text: 無標點的文本
            
        Returns:
            str: 添加標點後的文本
        """
        if not text or not text.strip():
            return text
        
        # 如果 transformers 不可用，返回原文本
        if not TRANSFORMERS_AVAILABLE:
            return text
        
        try:
            model, tokenizer = self._get_model()
            
            # 處理長文本：分段處理
            if len(text) > self._max_length:
                return self._process_long_text(text, model, tokenizer)
            else:
                return self._process_text(text, model, tokenizer)
        
        except Exception as e:
            # 如果處理失敗，返回原文本
            print(f"標點恢復處理失敗：{e}，返回原文本")
            return text
    
    def _process_text(self, text: str, model, tokenizer) -> str:
        """處理單段文本"""
        # 移除現有標點符號（如果有的話），只保留中文字符和空格
        cleaned_text = re.sub(r'[，。？！；：、]', '', text)
        
        if not cleaned_text.strip():
            return text
        
        # 使用 tokenizer 進行編碼
        inputs = tokenizer(
            cleaned_text,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=self._max_length,
            add_special_tokens=True
        )
        
        # 進行預測
        with torch.no_grad():
            outputs = model(**inputs)
            predictions = torch.argmax(outputs.logits, dim=-1)
        
        # 解碼並插入標點
        input_ids = inputs["input_ids"][0].cpu().numpy()
        predicted_labels = predictions[0].cpu().numpy()
        
        # 構建帶標點的文本
        result = []
        for i, (token_id, label) in enumerate(zip(input_ids, predicted_labels)):
            # 跳過特殊 token
            if token_id in [tokenizer.cls_token_id, tokenizer.sep_token_id, tokenizer.pad_token_id]:
                continue
            
            # 獲取 token 文本
            token = tokenizer.convert_ids_to_tokens([token_id])[0]
            
            # 跳過特殊 token
            if token in ['[CLS]', '[SEP]', '[PAD]', '<s>', '</s>', '<pad>']:
                continue
            
            # 移除 ## 前綴（WordPiece tokenization）
            clean_token = token.replace('##', '').replace('▁', ' ')
            
            # 獲取標點符號（根據模型標籤）
            punct = self._get_punctuation_from_label(int(label))
            
            # 添加 token 和標點
            if clean_token:
                result.append(clean_token + punct)
        
        # 合併結果
        punctuated_text = ''.join(result)
        
        # 清理多餘的空格，但保留必要的空格
        punctuated_text = re.sub(r'\s+', ' ', punctuated_text).strip()
        
        # 如果結果為空，返回原文本
        if not punctuated_text:
            return text
        
        return punctuated_text
    
    def _get_punctuation_from_label(self, label: int) -> str:
        """根據標籤 ID 獲取標點符號"""
        # 嘗試從預定義映射獲取
        if label in self.PUNCTUATION_LABELS:
            return self.PUNCTUATION_LABELS[label]
        
        # 如果標籤超出範圍，返回空字符串
        return ''
    
    def _process_long_text(self, text: str, model, tokenizer) -> str:
        """處理長文本：分段處理"""
        # 按固定長度分段（考慮 token 長度）
        segment_length = self._max_length - 50  # 預留一些空間
        results = []
        
        # 按字符分段（簡單分段，實際可以更智能）
        for i in range(0, len(text), segment_length):
            segment = text[i:i + segment_length]
            if segment.strip():
                processed = self._process_text(segment, model, tokenizer)
                results.append(processed)
        
        return ''.join(results)

