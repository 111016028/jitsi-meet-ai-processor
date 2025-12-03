#!/bin/bash

# 錄影檔案清理腳本
# 功能：限制錄影目錄中最多保留5個錄影資料夾，超過時自動刪除最舊的
# 使用：此腳本會在每次錄影完成後由 Jibri 自動執行

set -euo pipefail

# 錄影目錄路徑（從環境變數取得，預設為 /config/recordings）
RECORDINGS_DIR="${JIBRI_RECORDING_DIR:-/config/recordings}"

# 最大保留數量
MAX_RECORDINGS=5

# 日誌函數
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >&2
}

# 檢查錄影目錄是否存在
if [ ! -d "$RECORDINGS_DIR" ]; then
    log "ERROR: 錄影目錄不存在: $RECORDINGS_DIR"
    exit 1
fi

log "開始清理錄影檔案，目錄: $RECORDINGS_DIR"

# 找出所有錄影資料夾（排除隱藏檔案和當前目錄）
# 使用 find 找出所有目錄，然後過濾出包含 .mp4 檔案的資料夾
declare -a recording_dirs=()

while IFS= read -r -d '' dir; do
    # 檢查資料夾是否包含 .mp4 檔案（表示是錄影資料夾）
    if find "$dir" -maxdepth 1 -type f -iname "*.mp4" -print -quit | grep -q .; then
        recording_dirs+=("$dir")
    fi
done < <(find "$RECORDINGS_DIR" -mindepth 1 -maxdepth 1 -type d -print0 2>/dev/null || true)

# 如果沒有找到錄影資料夾，直接退出
if [ ${#recording_dirs[@]} -eq 0 ]; then
    log "未找到任何錄影資料夾"
    exit 0
fi

log "找到 ${#recording_dirs[@]} 個錄影資料夾"

# 按建立時間（ctime）排序，最舊的在前面
# 使用 stat 取得 ctime，然後排序
declare -a sorted_dirs=()
declare -a ctimes=()

for dir in "${recording_dirs[@]}"; do
    # 取得資料夾的建立時間（ctime）
    # 在 Linux 上，stat -c %Z 取得 ctime（狀態變更時間），對於新建立的目錄通常就是建立時間
    ctime=$(stat -c %Z "$dir" 2>/dev/null || echo "0")
    
    sorted_dirs+=("$dir")
    ctimes+=("$ctime")
done

# 使用關聯陣列排序（按 ctime 升序，最舊的在前面）
# 建立索引陣列並排序
declare -a indices=($(seq 0 $((${#ctimes[@]} - 1))))

# 使用冒泡排序或簡單排序（按 ctime 排序）
for ((i=0; i<${#ctimes[@]}-1; i++)); do
    for ((j=0; j<${#ctimes[@]}-i-1; j++)); do
        if [ "${ctimes[j]}" -gt "${ctimes[j+1]}" ]; then
            # 交換 ctime
            temp_ctime="${ctimes[j]}"
            ctimes[j]="${ctimes[j+1]}"
            ctimes[j+1]="$temp_ctime"
            
            # 交換目錄
            temp_dir="${sorted_dirs[j]}"
            sorted_dirs[j]="${sorted_dirs[j+1]}"
            sorted_dirs[j+1]="$temp_dir"
        fi
    done
done

# 計算需要刪除的數量
total_count=${#sorted_dirs[@]}
delete_count=$((total_count - MAX_RECORDINGS))

if [ $delete_count -le 0 ]; then
    log "錄影資料夾數量 ($total_count) 未超過限制 ($MAX_RECORDINGS)，無需清理"
    exit 0
fi

log "需要刪除 $delete_count 個最舊的錄影資料夾（總數: $total_count，限制: $MAX_RECORDINGS）"

# 刪除最舊的資料夾
deleted_count=0
for ((i=0; i<delete_count; i++)); do
    dir_to_delete="${sorted_dirs[i]}"
    dir_name=$(basename "$dir_to_delete")
    
    # 顯示資料夾資訊
    # 使用 stat -c %z 顯示 ctime（狀態變更時間，通常就是建立時間）
    if ctime_readable=$(stat -c %z "$dir_to_delete" 2>/dev/null); then
        log "刪除錄影資料夾: $dir_name (建立時間: $ctime_readable)"
    else
        log "刪除錄影資料夾: $dir_name"
    fi
    
    # 遞迴刪除整個資料夾
    if rm -rf "$dir_to_delete"; then
        deleted_count=$((deleted_count + 1))
        log "成功刪除: $dir_name"
    else
        log "ERROR: 刪除失敗: $dir_name"
    fi
done

log "清理完成，已刪除 $deleted_count 個錄影資料夾，目前保留 $((total_count - deleted_count)) 個"

exit 0

