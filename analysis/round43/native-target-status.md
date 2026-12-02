# R43 原機／可燒錄條件

目標仍為可由原藍牙OTA燒入原硬體的C／C++ BIN；目前只有十四物件ET_REL及靜態證據，沒有可燒錄BIN。

| 條件 | 已證範圍 | 尚缺 |
| --- | --- | --- |
| 固定來源／原硬體 | server V4.1.00 Runtime／BOOT hash未變 | MCU／PCB、原機V4.1.60 dump與差異 |
| 初始化／向量 | 舊gp/sp、data/BSS operands、原native IRQ／82word vector；922E→179CA新鏈已接 | 實體ROM／CSR／IRQ／stack ABI、vector placement、init生命週期 |
| RF底層及佇列 | R42六body632B及本輪十一body1222B；兩傳送callsite接到真1730E；9102共用真300B本體 | C612及其他上游、動態callback、scheduler/radio實際效果 |
| 資料與依賴 | queue2000C8A8／lookup1A76C／slots2000BE08位址引用明示；39UND分類 | 18layout/data＋16callee＋5callbackrefs完整閉合，RAM alias／表長／外部pointer有效性 |
| 建置 | 146physical／149FUNCnames；C／C++平台45560／45680B；28public＋3hidden／367reloc | entry=0 ET_REL，無final ET_EXEC／映像／BIN；最後短跳距離與配置 |
| ROM／SDK | 原caller operand、fresh slot讀取；留存SDK提供條件性宣告 | resident ROM/table/version綁定與callee效果 |
| OTA與硬體 | 歷史OTA模型及固定BOOT證據保留 | 映像layout／checksum／metadata／BOOT相容性、合法原機BLE OTA實測 |

沒有執行或模擬任何原／重建target；沒有網路或硬體操作。不能把編譯、本體一致、alias、向量或Host測試視為原機通過。完整替代或保留原下層混合方案仍未選定；不擅自選擇。不能直接刷入本輪ET_REL物件。
