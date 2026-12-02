# R59 原機／BIN條件

**尚無可藍牙OTA寫入原硬體的重建BIN，目標active。**

|條件|目前證據|仍缺|
|---|---|---|
|HAL|三callback與11helper共978B；3HAL pair接真定義，Flash/ADC次序保持|ROM內容/ABI、GP值、實體結果，return0不證成功|
|RAMJT|R58 RAM8→GP384；R59公開966unique bytes，reset→6DD04|RAM0/4/8 population、值、時序與callability；6DD04未保存|
|依賴|28objects、274實體、120真UND|其餘功能/data/callback閉合，不可dummy或任意原址綁定|
|啟動/layout|原GP/SP/copy/zero/82vector紀錄保持|MCU/PCB/容量/ROM身分、VMA/LMA/GP/SP、stack及物理IRQ ABI|
|版本|server V4.1.00 Runtime/BOOT固定hash|原機V4.1.60 dump及差異；公開SDK版本不是實機版本|
|更新|歷史離線OTA格式證據保留|final link、BOOT接受、擦寫界線、實際重啟/功能/OTA|

無ET_EXEC/BIN、韌體執行/模擬、網路或硬體。Flash原碼忽略status、固定256B讀取及無timeout polling未改成假成功；native/host結果不能證明燒錄安全。
