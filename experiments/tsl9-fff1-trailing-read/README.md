# FFF1 相鄰後兩 bytes：有限靜態讀者搜尋

**結論：尚不能證實有指令直接讀取 `0x1ab46..0x1ab47`，也不能證明不存在讀者。** 本次僅搜尋下列有限編碼，未建立命令分派至該位址的路徑，也未證明 callback 必然執行。不給兩 bytes 指派用途或 padding 語義。

## 固定證據

固定原廠 decoded APP `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長度 76800、映射 `[0x8000,0x1ac00)`、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。`0x1ab44..0x1ab47` 為 `f1 ff 00 00`。這是相鄰四 bytes，不是已證實的四 byte 型別。

既有 [`tsl9-fff1-parameter-body`](../tsl9-fff1-parameter-body/README.md) 的固定反組譯及逐指令原始 bytes 見證指出：`0x88ce` 經 `GP+36` 載入指標，`0x88d0` 對指標 `lhu`，`0x88d4` 比較；在初始化指標仍為 `0x1ab44` 時讀取前兩 bytes，並不讀後兩 bytes。指標初始化的 copy 和其可被改寫的限制見 [`tsl9-carrier-1ab44-flow`](../tsl9-carrier-1ab44-flow/README.md) 和 [`tsl9-carrier-1ab44-followup`](../tsl9-carrier-1ab44-followup/README.md)。callback 後續有條件呼叫 `0x14056`；這不證明 dispatcher 讀取此資料。

## 本次可重播搜尋

`python experiments/tsl9-fff1-trailing-read/verify.py` 固定上述完整 hash 與四 bytes，對整個 APP（含資料及重疊解碼）做：

* 每 byte 起點四 byte little-endian literal，尋找值 `0x1ab46` 或 `0x1ab47`：**0**。
* 每兩 byte 起點，連續兩條標準 32-bit 指令：`LUI/AUIPC` 再由同一 register 的 `ADDI` 形成目標位址，或 `LB/LBU/LH/LHU/LW` 的讀取範圍與目標相交：**0**。
* 同樣起點與指令寬度，連續 `LW rd,36(gp)` 及同一 register 為 base 的上述 load，假設該指標為 `0x1ab44` 且讀取範圍相交：**0**。

這不是反組譯或 CFG；命中亦可能是資料。限制包括壓縮／廠商指令、非相鄰指令、暫存器傳遞、其他載入常數、間接指標、動態索引、跨影像 resident、DMA、修改後指標均不在範圍；尤其既有 callback 的指標載入包含壓縮指令，本次 alias 模式不涵蓋它。literal 搜尋亦不涵蓋指向前方再加偏移的任意資料別名。不能從零命中推定全部命令無讀者或硬體行為。

驗證另在記憶體中插入 literal、直接 load 與 GP alias load，檢查掃描有命中；將 halfword load 改為剛好不相交則須不命中。這些 mutation 不依賴 hash，僅測掃描器的正負邊界，不是 ISA 執行。既有 callback 驗證的局部 byte／語義 mutation 可另以 `python experiments/tsl9-fff1-parameter-body/verify.py` 重播。未修改原檔、未執行目標或刷寫硬體。
