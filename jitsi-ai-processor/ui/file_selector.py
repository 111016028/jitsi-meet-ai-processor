"""
檔案選擇器 - 處理錄影檔選擇的 UI 邏輯
"""
import os
from pathlib import Path
from typing import Optional

from config import RECORDINGS_DIR


class FileSelector:
    """處理錄影檔選擇的 UI 邏輯"""
    
    @staticmethod
    def get_mp4_files() -> list[tuple[str, Path]]:
        """
        取得 recordings 目錄下所有 .mp4 檔案（包含子目錄），按修改時間排序（最新的在上面）。
        
        支援多種大小寫變體（.mp4, .MP4, .Mp4 等）以處理不同檔案系統的大小寫敏感性。
        
        Returns:
            list[tuple[str, Path]]: (檔名, 完整路徑) 的列表
        """
        # 檢查目錄是否存在
        if not RECORDINGS_DIR.exists():
            return []
        
        # 檢查目錄權限
        if not os.access(RECORDINGS_DIR, os.R_OK):
            # 沒有讀取權限，返回空列表
            return []
        
        if not os.access(RECORDINGS_DIR, os.X_OK):
            # 沒有執行權限（無法進入目錄），返回空列表
            return []
        
        mp4_files = []
        found_paths = set()  # 使用 set 避免重複
        
        # 優先使用 rglob，因為它更簡單可靠
        try:
            for file_path in RECORDINGS_DIR.rglob("*.mp4"):
                if file_path.is_file():
                    found_paths.add(file_path)
        except Exception:
            # 如果 rglob 失敗，嘗試使用 os.walk 作為備用方案
            try:
                for root, dirs, files in os.walk(RECORDINGS_DIR):
                    # 過濾掉沒有讀取權限的目錄
                    dirs[:] = [d for d in dirs if os.access(Path(root) / d, os.R_OK | os.X_OK)]
                    
                    for file in files:
                        if file.lower().endswith('.mp4'):
                            file_path = Path(root) / file
                            if file_path.is_file():
                                found_paths.add(file_path)
            except Exception:
                # 如果兩種方法都失敗，返回空列表
                pass
        
        # 轉換為列表並處理相對路徑
        for file_path in found_paths:
            try:
                # 使用相對路徑作為顯示名稱，包含子目錄結構
                relative_path = file_path.relative_to(RECORDINGS_DIR)
                mp4_files.append((str(relative_path), file_path))
            except ValueError:
                # 如果無法計算相對路徑（不應該發生），使用檔名
                mp4_files.append((file_path.name, file_path))
        
        # 按修改時間排序（最新的在上面）
        try:
            mp4_files.sort(key=lambda x: x[1].stat().st_mtime, reverse=True)
        except (OSError, PermissionError):
            # 如果無法取得檔案資訊，保持原始順序
            pass
        
        return mp4_files
    
    @staticmethod
    def format_file_option(name: str, path: Path) -> str:
        """
        格式化檔案選項顯示文字
        
        Args:
            name: 檔案名稱
            path: 檔案路徑
            
        Returns:
            str: 格式化的選項文字
        """
        size_mb = path.stat().st_size / (1024 * 1024)
        return f"{name} ({size_mb:.2f} MB)"
    
    @staticmethod
    def get_recordings_directory() -> Path:
        """
        取得錄影檔目錄路徑
        
        Returns:
            Path: 錄影檔目錄路徑
        """
        return RECORDINGS_DIR

