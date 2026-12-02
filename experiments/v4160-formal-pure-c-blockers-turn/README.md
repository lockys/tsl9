# V4.1.60 formal pure-C blockers：靜態 inventory

`probe.py` 只讀資料、不執行專案 scripts、編譯器、target 或硬體；成功盤點仍為 `passed: false`、exit 1，不是純 C 完整映像驗證。輸出 JSON 列出每個命中路徑／行、manifest unit 對照、每個 opaque gap 的位址與長度、payload 區間及 object/witness 清單。`snapshot.json` 是固定的本地 SHA-256 基準，不是在執行時自動更新的 pin，也不是外部認證。

快照涵蓋整棵 `src/` 檔案集合、兩個 manifest、compact layout、所選正式建置／鏈結 scripts、歷史 layout object、原始 decoded BIN 和標示 NOT-FLASH-VALIDATED 的診斷 BIN。檢查 path set、全部 hash、build manifest file hash、語法結果及整份 inventory；輸入讀兩次，不是原子快照，信任本機 Python/OS 且假設無並行修改。未 pin 的其他 scripts、歷史來源與工具鏈不在本次依賴閉包的保證內，不執行它們。不可由此推論 provenance 或映像等價。

## 明確阻礙與界限

* `src/native/receive/opaque_allowed_gaps.c`：31 個原始型別及行為未知的位元組範圍，逐項結果見 JSON。C byte array 不等同完整 C 語意。`src/native/tx_candidate/full-image-payload.json` 的 `[0x14056,0x14c8a)`、`[0x1a69c,0x1a6a0)` 為 payload bytes；腳本對其長度/hash 作核對，但不將 payload 當作已還原實作。
* 全部已 pin 的 `src/native/` 中 `.c/.h/.cpp/.hpp/.inc` 使用逐字詞法掃描（`.inc` 作 C fragment，即使不是完整 translation unit；輸出 `c_fragments_scanned` 列出全部）：移除 phase-2 換行拼接，遮蔽 C 註解及字串/字元常值，辨識 `asm`、`__asm`、`__asm__` 後接可選 volatile 與左括號；分記 macro definition、同一行 register asm label、其餘 asm syntax。它不是 C parser，不展開 macro、不求值條件編譯，包含 inactive branches；不涵蓋其他編譯器指令、宏間接生成、C++ raw string 或跨行 register 宣告語意。行號是拼接後邏輯行。header/fragment 命中不表示每個 unit 都實際展開。`include_references` 列出上述檔案內字面 `#include` 的路徑、邏輯行、目標和引號/尖括號形式；包含 inactive branches，不展開 macro include、不搜尋 include path、不解析或遞迴歸屬，亦不涵蓋 scripts 對 fragment 的直接引用。例：已 pin 的 `scripts/source-ota-epilogue.py:176` 直接引用 `ota_ad_1417a.inc`。manifest `units` 提供直接單元對照，不能把 header 自動歸屬所有使用者。
* `scripts/verify-source-aggregate.py:42` 與 `scripts/verify-source-layout.py:27` 讀取 `experiments/tsl9-original-layout/build/event-word-table-data-v1/c/split-C-payload.o` 作歷史符號/section mapping；這是輸入物件，不代表它提供 C 實作。aggregate 自己編譯 140 個單元，TX 分支還組合 `NOT-FLASHABLE-tx-composite-{c,cpp}.o`。`scripts/verify-conditional-full-payload-link.py:150-174` 從資料生成 `.s`/`opaque-provider-{c,cpp}.o`；不是預存 import object 或純 C 編譯證明。此清單是所選腳本明確靜態可見的物件，不聲稱涵蓋所有舊實驗。
* `scripts/verify-source-layout.py:54-57,102-110` 的七個數值 witness 與地址逐項列於輸出；strict undefined 才以 `--defsym` 補位。數值不提供原始實作或 RAM/ABI 證明。conditional full payload 腳本另以 `tsl9_boot_resident_40000=0x40000` 作 witness。診斷映像不是可燒錄或完整韌體結論。

## 重播

```
python -B experiments/v4160-formal-pure-c-blockers-turn/probe.py
python -O -B experiments/v4160-formal-pure-c-blockers-turn/probe.py
python -B experiments/v4160-formal-pure-c-blockers-turn/test_probe.py
python -O -B experiments/v4160-formal-pure-c-blockers-turn/test_probe.py
```

測試從已 pin 的 `ota_ad_1417a.inc` 刪除一個 asm token，並在實際 `.c` bytes 插入 asm；直接比較完整詞法結果與精確的 path/line/token/kind 增減，確認其他所有列不變，不依賴外層 hash guard。另檢查 pin、註解/字串不誤報、缺檔與 inventory drift。測試 exit 0；probe 故意 exit 1。未修改 src 或舊 run。
