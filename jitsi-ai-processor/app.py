#!/usr/bin/env python3
"""
Jitsi 會議智慧助理 - Streamlit Web 應用程式
整合語音轉錄與會議摘要功能
"""

import os
import sys
from pathlib import Path
from typing import Optional

import streamlit as st
import whisper
import google.generativeai as genai


# 配置常數
RECORDINGS_DIR = Path("recordings")
MODEL_NAME = "gemini-2.5-flash"
WHISPER_MODEL = "small"

# 摘要提示詞
INSTRUCTIONS = """
你是一個專業的中文會議助理。
特別警告：接下來的逐字稿是由 AI 初步轉錄的，完全沒有標點符號且可能包含錯字。請在分析前，先盡力理解它的上下文。
請根據逐字稿內容，輸出一份報告，必須包含以下區塊並使用 Markdown 標題格式：
# 摘要
# 關鍵決策
# 待辦事項
每個區塊請使用條列式整理重點，確保內容清晰易讀。
""".strip()


def get_mp4_files() -> list[tuple[str, Path]]:
    """
    取得 recordings 目錄下所有 .mp4 檔案，按修改時間排序（最新的在上面）。
    
    Returns:
        list[tuple[str, Path]]: (檔名, 完整路徑) 的列表
    """
    if not RECORDINGS_DIR.exists():
        return []
    
    mp4_files = []
    for file_path in RECORDINGS_DIR.glob("*.mp4"):
        mp4_files.append((file_path.name, file_path))
    
    # 按修改時間排序（最新的在上面）
    mp4_files.sort(key=lambda x: x[1].stat().st_mtime, reverse=True)
    
    return mp4_files


def transcribe_video(video_path: Path) -> str:
    """
    轉錄影片檔案為文字，如果同名的 .txt 檔已存在則直接讀取。
    
    Args:
        video_path: 影片檔案路徑
        
    Returns:
        str: 轉錄文字內容
    """
    # 檢查是否已有轉錄檔
    txt_path = video_path.with_suffix('.txt')
    if txt_path.exists():
        st.info(f"發現已存在的轉錄檔，直接讀取：{txt_path.name}")
        try:
            with open(txt_path, 'r', encoding='utf-8') as f:
                return f.read().strip()
        except Exception as e:
            st.error(f"讀取轉錄檔失敗：{e}")
            st.stop()
    
    # 進行轉錄
    try:
        st.info("正在載入 Whisper 模型...")
        model = whisper.load_model(WHISPER_MODEL)
        
        st.info(f"正在讀取音訊：{video_path.name}")
        audio = whisper.load_audio(str(video_path))
        
        st.info("正在進行語音轉錄...")
        result = model.transcribe(audio)
        
        # 確保 result['text'] 是字串
        text_content = result.get('text', '')
        if isinstance(text_content, str):
            transcript_text = text_content.strip()
        else:
            transcript_text = str(text_content).strip()
        
        # 儲存轉錄結果
        try:
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(transcript_text)
            st.success(f"轉錄完成，已儲存至 {txt_path.name}")
        except Exception as e:
            st.warning(f"轉錄完成，但儲存檔案失敗：{e}")
        
        return transcript_text
        
    except Exception as e:
        st.error(f"轉錄過程中發生錯誤：{e}")
        st.stop()
        return ""


def generate_summary(api_key: str, transcript: str) -> str:
    """
    使用 Google Gemini 生成會議摘要。
    
    Args:
        api_key: Gemini API Key
        transcript: 轉錄文字
        
    Returns:
        str: Markdown 格式的摘要報告
    """
    if not transcript:
        st.error("轉錄內容為空，無法生成摘要")
        st.stop()
        return ""
    
    try:
        genai.configure(api_key=api_key)  # type: ignore
        model = genai.GenerativeModel(model_name=MODEL_NAME)  # type: ignore
        
        prompt = f"{INSTRUCTIONS}\n\n以下是逐字稿原文：\n\n{transcript}"
        
        st.info("正在生成會議摘要...")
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
        
        st.error("Gemini 回傳格式無法解析")
        st.stop()
        return ""
        
    except Exception as e:
        st.error(f"呼叫 Gemini API 失敗：{e}")
        st.stop()
        return ""


def main():
    """主程式入口"""
    # 設定頁面標題
    st.set_page_config(
        page_title="Jitsi 會議智慧助理",
        page_icon="🎤",
        layout="wide"
    )
    
    st.title("🎤 Jitsi 會議智慧助理")
    st.markdown("---")
    
    # 取得 MP4 檔案列表
    mp4_files = get_mp4_files()
    
    if not mp4_files:
        st.warning(f"在 `{RECORDINGS_DIR}` 目錄下找不到任何 .mp4 檔案。")
        st.info(f"請確認錄影檔已放置在 `{RECORDINGS_DIR}` 目錄中。")
        return
    
    # API Key 輸入框
    api_key = st.text_input(
        "Google Gemini API Key",
        type="password",
        help="請輸入您的 Google Gemini API Key"
    )
    
    # 檔案選擇下拉選單
    file_options = [f"{name} ({path.stat().st_size / (1024*1024):.2f} MB)" 
                    for name, path in mp4_files]
    selected_index = st.selectbox(
        "選擇要分析的錄影檔",
        range(len(file_options)),
        format_func=lambda x: file_options[x],
        help="選擇要進行轉錄和摘要的 MP4 檔案"
    )
    
    selected_file_path = mp4_files[selected_index][1]
    
    # 開始分析按鈕
    if st.button("🚀 開始分析", type="primary", use_container_width=True):
        # 檢查 API Key
        if not api_key or not api_key.strip():
            st.error("❌ 請輸入 Google Gemini API Key")
            return
        
        # 顯示選中的檔案資訊
        st.info(f"📹 選中的檔案：{selected_file_path.name}")
        
        # 執行轉錄
        with st.spinner("正在處理轉錄..."):
            transcript = transcribe_video(selected_file_path)
        
        if not transcript:
            st.error("轉錄失敗，無法繼續")
            return
        
        # 顯示轉錄預覽（可選）
        with st.expander("📝 轉錄內容預覽（點擊展開）", expanded=False):
            st.text_area(
                "轉錄文字",
                transcript,
                height=200,
                disabled=True,
                label_visibility="collapsed"
            )
        
        # 執行摘要
        with st.spinner("正在生成摘要..."):
            summary = generate_summary(api_key, transcript)
        
        if not summary:
            st.error("摘要生成失敗")
            return
        
        # 顯示摘要結果
        st.markdown("---")
        st.subheader("📊 會議摘要報告")
        st.markdown(summary)
        
        # 提供下載按鈕
        st.download_button(
            label="💾 下載摘要報告",
            data=summary,
            file_name=f"{selected_file_path.stem}.md",
            mime="text/markdown"
        )


if __name__ == "__main__":
    main()

