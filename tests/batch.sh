#!/bin/bash
# 同時跑多張截圖：tests/batch.sh 截圖資料夾 輸出資料夾 編號...
cd "$(dirname "$0")/.."; I=$1; O=$2; shift 2; export PYTHONUTF8=1; n=0
for k in "$@"; do timeout 45 .venv/Scripts/python.exe -m temple_overlay.preview "$I/$k.webp" "$O/o$k.png" > "$O/r$k.txt" 2>&1 & n=$((n+1)); [ $((n%4)) = 0 ] && wait; done; wait
