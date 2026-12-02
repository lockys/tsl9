# 10402 formal guard delta：靜態、未批准

本目錄只讀取目前工作樹，不執行正式 generator/verifier、source scripts、target、firmware 或硬體，不產生或修改正式檔案。`probe.py` 輸出始終 `passed: false`、exit 1；即使成功定位也是未授權的診斷。固定 SHA-256 是本地漂移偵測，不是外部認證。檢查前後各讀一次，非原子快照；信任腳本、Python、OS 及無並行修改。缺檔、pin、關聯或結構錯誤均無 proposal。

## 實際 guard 和關聯

* `scripts/verify-curated-source.py` 的 `metadata()` 要求 destination 唯一且完整涵蓋 src C/C++，限定 origin 在 experiments、destination 在 src，核對兩端 hash，對正規化 origin 逐項套用唯一 replacement 後精確等於 destination；另核對 native unit 的 origin hash。這不是接受任意 hash 更新的政策。
* `scripts/generate-source-build-manifest.py` 呼叫上述 metadata 及 `flags()`，投影 files/native_units，要求 files=173、units=125、data=13；`scripts/source-build-support.py` 再固定 build manifest hash、parser、inventory 及檔案 hash。`scripts/verify-source-aggregate.py` 對 alias 和未解析符號另有數量與關係 guard。以上只靜態讀取並 pin，沒有執行或更改它們。
* 唯一 ordinary record 的 origin 是 `experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c`，destination 是 `src/native/receive/state_leaf_reads.c`；兩者目前 SHA-256 都是 `28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487`，replacements 為空。唯一 native unit 為 `state-leaf-reads`，profile `queue-consumer-a0-a5`。目標 `experiments/tsl9-state-callbacks/spec-v1.json` 的 source/curated_source 指向相同 pair；這不是 generator 使用的 13 個 data spec 之一。這個 unit 原有 scope 和 formal receipt 不自動涵蓋新 leaf。
* build manifest 的同一 file hash 和 unit/profile 對應被核查；輸出完整 C/C++ flags，原 profile 包含 `-mno-relax`、固定 x3 等。不能據此宣稱新 witness 的 GP 相對定址會被滿足，也不應直接替共用 profile 增加 flags。`src/compact-layout.json` 的 `tsl9_events_external_10402 → tsl9_state_leaf_entry_10402` 已封存於輸出；保持名稱不代表 alias/link 已驗證。`integration-v1.json` 亦已 pin，並非新 proposal 的核准。

## 最小可辨識影響，非可套用變更集

本次 snapshot **未讀取或驗證實際 caller 與 reference BIN**，亦未驗證其 hash 或 JAL；不得繼承鄰案的 caller/reference 結果。下述只使用本次 pin 的 source 與 leaf，不構成完整 patch。

以本次 pin 的來源計算，offset 14770 的 187 bytes 替換為 44 bytes declaration；原 unit 候選 SHA-256 `50c9880d57ad1d679c2a2a9a3c586149c772f3e0e59771b94e2510242a1b4a83`。新 leaf 僅取前案 `snapshot/leaf.c`，SHA-256 `1738aa9c65a2520f21b0d545f7422a21263962c421b6b54a06b0d308e38b6623`，提議路徑 `src/native/receive/state_leaf_10402.c`；本工具不檢查該路徑能否安全建立，也不建立它。輸出完整 old/new bytes。

僅就現行 guard 的結構而言，需要處理原 record 唯一 replacement 和 destination hash、新 leaf 的來源與 file record、新 unit/profile、build file hash 與 inventory/unit counts；現行固定 build-manifest pin 也會阻擋新 manifest。這些是影響清單，不是提出修改 guard 的授權或確定的完整 delta。需獨立決定 spec/scope/receipt、compiler profile、alias/aggregate、資料與鏈結關係，不能將 hash 當 provenance。

逐項未解決（任一即 fail closed）：
1. **provenance**：leaf origin、replacement、既有 scope/receipt 的延伸與獨立授權尚無證明。
2. **GP**：live GP、實際地址及 RAM 所有權沒有證明。
3. **witness**：定義、placement、relaxation 及 C/C++ codegen/link 均未證明。
4. **guard acceptance policy**：沒有獨立審核者的接納政策或批准；本工具不能自核。
5. **integration**：沒有執行新 build、aggregate、image 或 runtime 驗證。
6. **caller/reference**：本次未驗實際 caller 和 reference BIN，也沒有靜態 JAL 關聯證據。

## 重播

```
python -B experiments/v4160-10402-formal-guard-delta/probe.py
python -O -B experiments/v4160-10402-formal-guard-delta/probe.py
python -B experiments/v4160-10402-formal-guard-delta/test_probe.py
python -O -B experiments/v4160-10402-formal-guard-delta/test_probe.py
```

測試載入實際 pin 快照，在記憶體直接呼叫內層語義分析，不靠外層 pin 攔截：檢查 spec source hash 與實際 origin bytes、單元 name/origin/curated 各自唯一且為同一 record，並測試錯誤 hash、同名異路徑、重複 origin/curated、修改實際 origin 等精確錯因。replacement bytes/hash、leaf path/hash、alias 與 scope 使用獨立硬編碼本地回歸常數；常數不是外部認證。另跑兩種 CLI 模式確認 false/exit 1。測試成功 exit 0，沒有建立候選或改動舊實驗。
