# R53 原機／可燒錄條件

最終目標仍是原藍牙 OTA 可寫入原硬體的 C/C++ BIN，目前是23物件 ET_REL。

| 條件 | 已有證據 | 尚缺 |
| --- | --- | --- |
| 共用支援 | 8完整函式104指令／284B、原fresh reads／raw returns、4個下游已接回 | 65直接下游、9callback地址、2opaque地址的完整閉合 |
| 共用實作 | 1049A20B strong hidden alias、舊函式／RO／向量保存 | 實體resident ROM4004C內容與操作語義、ROM ABI |
| 記憶體 | 既有state base的−4／0／+512數值引用，無新配置 | 42 layout/data最終配置、initialized payload、stack／IRQ／GP完整契約 |
| 建置 | 239實體／256名稱，兩語23物件嚴格編譯 | 所有UND閉合、最終地址／短分支、ET_EXEC、BIN |
| 原硬體 | 固定server V4.1.00 Runtime／BOOT | MCU／PCB／resident ROM、原機V4.1.60 dump與相容性 |
| 原OTA | 既有更新通路的離線研究 | BOOT接受的layout／metadata／checksum、實體BLE更新與啟動實證 |

新source的C prototype僅承載原register-level入口，並非portable host-call ABI。未把ET_REL或原指令一致宣稱為原機可用；完整替代／混合原下層方案仍未決定。本輪沒有target執行、模擬、網路或硬體操作，尚無可燒錄BIN。
