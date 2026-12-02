# 原機與原藍牙 OTA gates

R72新增必要87C4 callback與RAM位址標籤，並保留未知19A78資料引用。因此整合後總180UND未下降；新code是具體進展，沒有證明完整啟動或任何原ROM呼叫成功，沒有可燒錄BIN。

|條件|目前證據／缺口|
|---|---|
|code|286physical已編入，原285保持；632B callback原機器碼/relocs核對，未知其他code與opaque區未補|
|RAM|原35152B NOBITS、136B copy destination與BSS邊界保持；BDF8僅zero-size section-relative point；extent與physical容量未證|
|資料來源|原136B initializer保持；19A78／19A94／1A7A0／1A334等未因此提供內容或完整pointer覆蓋|
|ROM／RAM0/4/8|供應callback地址不是invocation；resident版本/prototype/callability/provisioned值未知|
|SDK候選|兩版官方retained header可解釋JT63/92和CB型別；不能代替原residentABI與原資料extent|
|MCU／PCB／晶振|完整文字資料已問、尚未收到，沒有推定物理型號|
|BOOT／IRQ／stack／final placement|root/installedBOOT、物理IRQ ABI、stack容量、最終VMA/LMA未證；ET_REL sh_addr0只是link plan|
|版本／OTA|固定server V4.1.00非V4.1.60實機dump；原image接受/簽章/版本/完整性與藍牙寫入未驗證|

下一步依實際剩餘六個init地址及新19A78 callback資料缺口取得必要範圍證據，再擴大原始讀取。保留所有比較、failure條件與真UND；不能用任意data填值、絕對符號、成功stub或忽略unresolved換取BIN。沒有連線硬體或對第三方正式API測試。
