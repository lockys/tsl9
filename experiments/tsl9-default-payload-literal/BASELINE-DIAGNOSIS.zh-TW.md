# Literal integration baseline 差異：離線診斷

執行 `python -B experiments/tsl9-default-payload-literal/diagnose-baseline.py`。所有輸入都檢查長度及 SHA-256；只讀取檔案、不輸出映像或執行目標。預設使用留存 baseline，不重新建置；也可用 `--baseline <fresh-builder-output.bin>` 驗證新建置輸出必須與 baseline hash 完全相同。本次沒有重新執行需要 LLVM 的完整 builder。

| 比對 | 76,800 bytes 中不同數 |
|---|---:|
| baseline vs ID2966 V4.1.60 decoded | 93 |
| baseline vs integration reference | 73,592 |
| ID2966 decoded vs integration reference | 73,597 |
| baseline vs ID2966 server-encoded | 76,800 |

**73,592 是與另一版本 reference 的差異，不是與 ID2966 decoded 官方映像的差異。** 修正前 `verify-integration.py` 的 reference 固定 hash `32639d7d…`，逐 byte 等於封存的 ID2581 V4.1.00 decoded；其角色是既有 candidate 對照，並非 ID2966 官方原始檔。現已改為固定 ID2966 decoded；本文件保留原診斷紀錄。版本標籤為伺服器標籤，不代表硬體適用性。ID2966 decoded 的 hash 為 `0ee64183…`，baseline 為 `28697eab…`。封存來源及版本限制見 `firmware-downloads/legacy-options-2026-10-20/README.md`。

Builder 在 `scripts/build-v4160-source-candidate.py` 將位址索引的 source spans 與 payload 直接串接，沒有整體 XOR；本次固定 hash 產物與 ID2966 decoded 僅差 93 bytes，證實它是 decoded 座標的資料，而非 server-encoded。ID2966 留存的 server bytes 逐 byte XOR `0xB7` 恰等於 decoded；baseline 直接對 encoded 全部 76,800 bytes 不同。這是檔案層面的 encoding，並不推論裝置內部或傳輸執行時格式。

映像以 VA `0x8000` 對應檔案 offset 0，範圍 `[0x8000, 0x1ac00)`；literal VA `0x1a69c` 對應 offset `0x1269c`，兩份均為 `31 32 33 34`。Builder 的三段 source spans 與兩段 payload 明確按該地址排列；並非將 VA 直接當檔案 offset。93 個差異全部落在 TX `[0x8a56,0x8b6e)`，首末 VA 為 `0x8a7f`、`0x8b6b`；既有 `experiments/tsl9-tx-reference-diff/README.md` 記錄指令差異及局部等價限制，不能因此推論功能等價。

測試包含錯把 encoded 當 decoded、錯把 ID2966 當 reference、baseline 位移一 byte、單 byte 變異與截斷 reference，均須拒絕；正向測試也驗證 literal、兩版本 reference 身分及精確差異數。這些是固定樣本的離線證據，不是獨立完整來源重建、修復、OTA 接受或硬體驗證；builder 仍含 opaque 原始資料與條件式連結假設。沒有修改產品。
