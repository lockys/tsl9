# R46 原機／可燒錄條件

目標仍為可由原藍牙OTA寫入原硬體的C／C++ BIN；目前僅17物件ET_REL與靜態證據，沒有可燒錄BIN。

| 條件 | 已確認 | 尚缺 |
| --- | --- | --- |
| 來源與硬體 | 固定server V4.1.00 Runtime／BOOT hash不變 | MCU／PCB、原機V4.1.60 dump與差異 |
| 啟動與排程 | Timer／RF init三個callee接到真body，原init/vector鏈保留 | resident ROM／MMIO／GP／stack／IRQ與callback ABI、實體生命週期 |
| 資料 | Timer state2000BEBC共用；BFB4及callback13B5C／170E2引用明列 | 21layout/data綁定，allocation／fill語意與pointer有效性 |
| 相依與功能 | 7directcallee＋8callback refs保持opaque UND | 完整函式／callback契約及功能，不能只靠剩餘符號數 |
| 建置 | 182physical／192names；58520／58640B，37public＋10hidden／472reloc | final ET_EXEC、映像placement、compressed-jump range、完整BIN |
| OTA與啟動 | 固定BOOT及歷史OTA模型保留 | image metadata／checksum／BOOT相容性、合法原機BLE OTA與啟動實證 |

原raw32、截位store、fresh ROM讀、tail return與自我位址契約保留，不能宣稱實體時間、分配成功或硬體可用。無網路、目標執行／模擬或硬體動作。完整替代／混合保留原下層仍未選定，不擅自決定；不能刷入本輪ET_REL物件。
