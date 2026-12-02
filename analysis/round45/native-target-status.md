# R45 原機／可燒錄條件

目標仍是可由原藍牙OTA寫入原硬體的C／C++ BIN；目前僅16物件ET_REL與靜態證據，沒有可燒錄BIN。

| 條件 | 已確認 | 尚缺 |
| --- | --- | --- |
| 來源與硬體 | 固定server V4.1.00 Runtime／BOOT hash未變 | MCU／PCB、原機V4.1.60 dump與差異 |
| 啟動與周邊 | CAN／SPI init兩入口及5helper已移植，原callers已defined；原init／vector鏈保留 | 實體ROM／MMIO／GP／stack／IRQ ABI、pin配置與生命週期 |
| 資料 | 原CAN slots、aux及status位址關係明列，無新配置 | 20layout/data完整綁定、alias及ROM填入語意 |
| 相依與callback | 10directcallee＋6callback refs明確UND | 16C6C及其他callback內容、契約與安全生命週期，完整功能 |
| 建置 | 170physical／177names；53980／54100B，34public＋7hidden／427reloc | final ET_EXEC、映像placement、short-branch range、完整BIN |
| 更新與啟動 | 固定BOOT與歷史OTA模型保留 | metadata／checksum／BOOT相容性、原機合法BLE OTA與啟動實證 |

未把CAN scalar回值、固定poll budget、SPI DIVU或相似暫存器layout宣稱為硬體成功。無網路、目標執行／模擬或硬體操作。完整替代或混合保留原下層仍未選定，不擅自決定；不能把本輪ET_REL當成可刷寫韌體。
