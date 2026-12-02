# R56 目標與離線範圍

前一目標回合分類：progress。R55交付收據與310產品檔、221來源輸入、274分析檔已於本輪重新readback通過。

目標仍為以C/C++重建必要功能及原機執行層、證明原硬體啟動/ROM/記憶體/中斷/OTA後產生BIN。目前未達可燒錄條件。

本輪選定13156..13160、13960..139BA、13CAC..13CC8、13CC8..13D4A四個完整函式，105指令/258B。接回R55兩個callback，重用既有8CFA單一本體並增加strong hidden alias；不新增dummy或資料配置。唯一PC-relative資料引用為既有__tsl9_config_records(C790)。

選擇前有code-only canonical視窗13156..133FA、13CC8..13E6A，以及13960..139E6；未選的鄰接本體未重建，主程序不對它們fresh r2。13CAC..13CC8是已選的額外精確code scope。無新原始資料內容範圍，199FC110B、1A3344B及初始化/RFlookup仍opaque。所有R55 protected body及address-only限制保留。

C prototype承載原RV32暫存器入口；架構指令一致、ET_REL和metadata反例不構成ROM語義/實體ABI/啟動或OTA證據。ROM配置/複製/釋放標籤僅依使用方式推論。固定來源V4.1.00並非原硬體V4.1.60 dump。

完成條件：原raw/canonical/fresh-r2對齊、兩語RED/GREEN、新舊本體與單一alias精確檢查、平台原物件保存與兩個callback binding、目的地交付/readback。完整BIN仍缺120UND逐項分類與閉合、實際ROM/MCU/PCB/原機版本、記憶體/GP/IRQ/stack、最終ET_EXEC與BOOT/OTA驗證；不得把本輪子集當整體完成。
