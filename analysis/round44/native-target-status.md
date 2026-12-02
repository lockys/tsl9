# R44 原機／可燒錄條件

目標仍為可由原藍牙OTA燒入原硬體的C／C++ BIN；目前只有十五物件ET_REL及靜態證據，沒有可燒錄BIN。

| 條件 | 已證範圍 | 尚缺 |
| --- | --- | --- |
| 固定來源／原硬體 | server V4.1.00 Runtime／BOOT hash未變 | MCU／PCB、原機V4.1.60 dump與差異 |
| 初始化／向量 | 原gp/sp、data/BSS operands、native IRQ／82word vector與已移植init鏈 | 實體ROM／CSR／IRQ／stack ABI、vector placement與生命週期 |
| CAN／SPI本體 | R44新增17body1728B；四個callee閉合；26B clock／92B enqueue共用真本體 | 實體控制器／SPI硬體、callback／記錄生命週期、傳輸效果及安全性 |
| 資料與依賴 | 新2000C28C獨立UND，原slots／queue／lookup引用明示 | 19layout/data＋12directcallee＋5callbackrefs完整閉合、RAM alias及pointer有效性 |
| 建置 | 163physical／168FUNCnames；C／C++平台51104／51224B；32public＋5hidden／404reloc | entry=0 ET_REL，無final ET_EXEC／映像／BIN；最後短跳距離與配置 |
| ROM／SDK | 原caller operand、fresh讀取及順序保存 | resident ROM/table/version綁定與callee效果 |
| OTA與硬體 | 歷史OTA模型及固定BOOT證據保留 | 映像layout／checksum／metadata／BOOT相容性、合法原機BLE OTA實測 |

保留原raw DLC／fresh length，不擅自clamp；位元一致不能證明硬體安全或功能正確。沒有執行或模擬任何原／重建target，沒有網路或硬體操作。完整替代或保留原下層的混合方案仍未選定，不擅自決定。不能直接刷入本輪ET_REL物件。
