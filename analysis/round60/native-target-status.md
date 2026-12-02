# R60 原機／BIN條件

**尚無原藍牙OTA可燒錄BIN，目標active。**

|條件|目前證據|仍缺|
|---|---|---|
|事件執行層|11844完整2884B／915ins，46pairs/15JAL/32fresh indirectcalls，raw32回值保持|5direct callees、17Flash內容、94E6 callback，ROM真內容/ABI/實體行為|
|共用／記憶體|14RAM targets重用既有三symbol，2shared aliases，全部舊274本體保持|分配／layout／GP/SP/stack/IRQ ABI及其餘142UND閉合|
|RAMJT／ROM|R58 RAM8→GP384；R59公開966selected bytes，reset→未保存6DD04|RAM0/4/8 population／值／時序／callability，實機ROM身分|
|硬體／版本|server V4.1.00 Runtime/BOOT固定hash|MCU/PCB/容量、原機V4.1.60 dump與差異|
|更新|歷史離線OTA研究保留|final image、BOOT接受、擦寫界線、實際重啟/功能/OTA|

沒有配置最小storage／dummy、ET_EXEC/BIN、韌體執行/模擬、網路或硬體。host與native證據不能宣稱可燒錄。
