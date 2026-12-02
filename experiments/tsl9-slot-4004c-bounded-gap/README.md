# 0x4004c 有界間隔 raw writer 排查

在 repo 根目錄離線執行：

```sh
python -B experiments/tsl9-slot-4004c-bounded-gap/test_scan.py
python -B experiments/tsl9-slot-4004c-bounded-gap/scan.py
```

沿用相鄰掃描的固定原廠 decoded 影像與 SHA-256：BOOT ID2580 `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`，範圍 `[0x1000,0x4000)`；APP ID2966 V4.1.60 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，範圍 `[0x8000,0x1ac00)`。本次兩者均為 **0 raw 候選**。

每個半字位置嘗試標準 LUI（rd 非零），接 0–3 條白名單指令，再接相同 base 的 SB/SH/SW 或 C.SW；依 32-bit 數值位址判斷任何寫入 byte 是否重疊 `[0x4004c,0x40050)`。白名單僅 C.NOP 及標準 ADDI（rd 不得為 LUI base，包括可寫 x0）；混合 16/32 位長度依序解析。其他指令一律停止，包括分支、跳躍、呼叫、載入、store、未知或截斷編碼；不追蹤經 ADDI 複製出的別名，也不追蹤跨越其他 store 的序列。

這是原始位元組模式搜尋，包含資料和非指令邊界，並不建立可達性、控制流、排除外部跳入中間位置或證明 LUI 與 store 必定連續執行；即使出現候選也不是執行證據。零候選只排除完整位於兩個固定檔案中的上述模式，不排除其他 base 的別名、不同指令、超過三條間隔、間接或批次寫入、DMA、物理別名、MMIO 副作用、中斷、其他映像或 resident 的 writer。數值地址不證明物理地址對應；兩份檔案不包含原機 resident 內容。測試為合成編碼，非硬體驗證。本工具不連接裝置、不產生或刷寫韌體。
