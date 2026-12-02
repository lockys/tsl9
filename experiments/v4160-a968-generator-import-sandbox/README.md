# A968 generator import：玩具原型，未批准

本實驗只執行內嵌、預先 SHA-256 pin 的 self-contained toy；**從不執行真 generator、curated verifier、candidate 或硬體**。`v4160-a968-generator-real-reject` 仍硬停用。輸出永遠 `passed: false`、`approved: false`、exit 1；`prototype_passed` 僅指玩具檢查，不能作為 generator closure 或 baseline 認證。

## 做法及邊界

- 檢查 pin、AST 頂層 imports、全新 temp 目錄 exact allowlist（只有 `driver.py`），任何額外 entry，包括 py、pyc、nested 目錄和 helper，都在 child 執行前拒絕。child 用 `-c` 執行已驗證記憶體 bytes，不重新打開 driver。負例是無害寫 marker 的 toy sentinel；測試透過 private fixture seam 注入一次性 toy 目錄，走 experiment 的最終 preflight，逐案確認拒絕原因、marker 未執行且 subprocess.run/Popen 未呼叫。nested import 案例只對該測試 payload 模擬通過 pin，以獨立驗證 AST guard；symlink 在 host 不支援時跳過。實驗正例之外沒有執行 verifier。
- child 移除 `PYTHON*` 環境、使用 `-I -B`，並根據父模式顯式指定 `-O`；實際回報 child 的 `sys.path`、`sys.flags.optimize` 和 `json.__file__`。在 child cwd 置入 benign `json.py` sentinel，檢查 marker 不存在且 json 並非該檔案；這是針對本次 `-c`、本機環境的觀察，**不是**對其他模組或腳本路徑的普遍保證。絕不假設 `-I` 排除腳本目錄；直接執行 scripts/ 裡未 pin 的檔案仍有 shadow 風險。
- 靜態盤點僅 AST 列舉 `scripts/generate-source-build-manifest.py` 和直接 `runpy` 目標 `scripts/verify-curated-source.py` 的 import 與 runpy 呼叫及當下 hash；前者直接 imports argparse、hashlib、json、pathlib、runpy，並 run_path 後者；後者另有 os、re、subprocess、sys、uuid，亦 run_path PARSER。資料依賴、動態載入、遞迴依賴、工具與 stdlib 並未閉合，盤點 hash 只是觀察不是 pin 或批准。
- 信任啟動本原型的 interpreter、host stdlib、site packages、工具及環境；結果列出的 site 路徑也可能執行啟動程式碼。假設執行期間沒有其他程序修改 Python、stdlib、目錄、Windows filesystem/reparse points 或相關工具；檢查和使用之間沒有防競態保護。這不是 OS sandbox，也不防惡意 host、同權限並發或檔案系統攻擊；不適用於不可信程式。

## 驗證

```
python -I -B experiments/v4160-a968-generator-import-sandbox/test_observe.py
python -I -O -B experiments/v4160-a968-generator-import-sandbox/test_observe.py
python -I -B experiments/v4160-a968-generator-import-sandbox/observe.py
python -I -O -B experiments/v4160-a968-generator-import-sandbox/observe.py
```

測試入口各自都檢查 normal 和 `-O` child；observe 命令即使玩具檢查成功也預期 exit 1。輸出內 path 與 optimizer 是每次實測，非可攜固定值。
