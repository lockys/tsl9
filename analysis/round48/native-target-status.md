# R48 原機／可燒錄條件

目標仍為可由原藍牙OTA寫入原硬體的C／C++ BIN；目前僅19物件ET_REL與靜態證據，沒有可燒錄BIN。

| 條件 | 已確認 | 尚缺 |
| --- | --- | --- |
| 來源與硬體 | server V4.1.00 Runtime／BOOT身份固定 | MCU／PCB、原機V4.1.60 dump與差異 |
| 原生啟動功能 | 9242→12FDC接到13個真body及既有page helper | 5directcallee＋8callback refs、完整功能與生命週期 |
| 資料 | 六新RAM與一opaque常數均為明確UND，addend逐證 | 28layout/data的原機綁定、pointer有效性、alias／init來源 |
| Provider／Flash | 原copy/clear參數、post-clear fresh reads、short-copy尾段保存 | ROM/table/version、copy單位／效果、Flash mapping／polling及原stack契約 |
| 建置 | 200physical／214names，66936／67056B／551reloc | final ET_EXEC、memory placement、short-branch範圍、完整BIN |
| IRQ／OTA | 353B RO、82/62vector與舊原生內容保存 | GP／stack／IRQ及callback ABI、image metadata／checksum／BOOT相容性、授權實體BLE OTA與啟動實證 |

不把ROM參數當成功實測、不補未初始化尾段、不猜RAM或匯出opaque常數內容。沒有原或重建target執行／模擬、網路或硬體操作。完整替代／混合保留原下層仍未決，不擅自決定；本輪ET_REL不可刷入原機。
