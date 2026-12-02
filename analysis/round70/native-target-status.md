# 原機可執行與藍牙 OTA gates

R70已具備原reset的136B source保留與35152B RAM storage表示。這降低地址義務，仍不是可燒錄韌體。產品沒有生成BIN，嚴格最終link因181UND拒絕。

|條件|狀態與界線|
|---|---|
|原Runtime code保存|已編入284physical、328FUNC names，未涵蓋所有原始code/opaque區|
|RAM copy/zero邊界|數值與ET_REL backing已核對；不證物理RAM或各alias的型別/extent|
|initializer|136B opaque byte equality已核對；其中pointer未分類，沒有生成其relocations|
|stack|原top點20010000已知，容量/相容性/越界/中斷使用未知；符號保留UND|
|resident ROM、RAM0/4/8|handoff、ABI、callability及provider值未知；不補值或stub|
|實體硬體|主MCU完整型號、PCB版號、晶振文字資料已詢問，尚未收到|
|BOOT/root|原BOOT有限存在性證據不等於缺失0000..0FFF root或完整鏈可用|
|IRQ/時計/記憶體配置|靜態原指令/相對配置證據；物理ABI與最終VMA/LMA未驗證|
|輸入版本|server V4.1.00，不能宣稱等於實機V4.1.60|
|原OTA|接受格式/版本/簽章與完整image相容性未驗證，未連線BLE或寫Flash|

收到硬體文字資料後只縮小硬體匹配缺口；它本身不證resident ROM/installed BOOT。後續先補有證據的本機C/C++與storage契約；不得以忽略UND、fake providers、跳過原檢查或更動安全規範換取BIN輸出。
