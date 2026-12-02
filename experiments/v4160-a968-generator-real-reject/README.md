# A968 generator 觀察：已停用

`observe.py` 預設 fail-closed：不載入 input driver/model、不啟動 child Python，輸出 `passed: false`、`approved: false` 並以 exit 1 結束。full scripts 目錄的 imports 未完全 pin，child 繼承 Python 環境亦有任意程式執行風險；`python -I` 不能單獨解決腳本目錄 shadow import。這不是 candidate 批准，也不是 baseline 認證。

## 歷史觀察（不是現有可驗證 receipt）

先前曾記錄 normal 與 `-O` 的 baseline：173 files、125 code units、13 data units，輸出 SHA-256 `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`；candidate 曾記錄以 `ValueError: Exact recorded adaptations: src/native/receive/state_leaf_reads.c` 拒絕。舊流程未完整驗證執行依賴或隔離環境，這些是歷史敘述，不是現在可重播或可信的證明。13 個本地 spec pin 也不是獨立歷史認證。

## 重新啟用前缺項

- 建立可信、完整的 executable import closure，以 exact verified snapshot 的最小 scripts 允許清單 pin 所有可執行依賴；拒絕未知 script、pyc 與任何 shadow stdlib，確保執行的是驗證過的相同 bytes，並安全隔離，處理 TOCTOU。
- 清除繼承的 `PYTHON*` 環境，設定 dontwritebytecode；實際查詢 child `sys.flags.optimize`，不能僅依 parent 模式推斷。
- 安全執行真正的原 generator baseline/candidate；baseline stdout 尚缺完整 strict fixture，若含絕對暫存路徑須只對該路徑做確切 normalization 並比對完整 expected，不得放寬。仍需嚴格驗證 baseline exit、stderr 和輸出逐 byte；candidate exit、完整 stderr、stdout 和輸出不存在，並加上真實情境的異常 stderr、exit、output existence 負例。
- 以上尚未完成；目前沒有宣稱 generator 或上述負例已通過。不得僅靠 `-I` 或刪除部分庫宣稱 closure 完整。

## 驗證停用

```text
python -B experiments/v4160-a968-generator-real-reject/test_observe.py
python -O -B experiments/v4160-a968-generator-real-reject/test_observe.py
```

兩種模式測試均在載入入口前攔截 `subprocess.Popen`，精確要求零呼叫，並檢查 fail-closed 結果；不執行 driver、generator、target 或硬體。測試假設啟動測試本身的 Python 與標準庫可信。
