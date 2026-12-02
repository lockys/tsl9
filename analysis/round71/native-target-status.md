# 原機與藍牙燒錄條件仍未完成

本輪新增真實AEEC callback，消耗一個地址UND；沒有證明ROM會實際執行它。平台217UND、套用原記憶體storage後180UND；嚴格最終link仍拒絕，沒有可燒錄BIN。

|條件|目前證據與缺口|
|---|---|
|code／RO|已編入285physical；保留舊code/RO並新增44B，其他opaque code/data仍缺|
|data／BSS|原136B initializer原樣保留、35152B NOBITS backing；pointer分類、object extent、物理RAM未知|
|ROM／RAM0/4/8|callability／prototype／resident provisioned值未證，不補值或stub|
|stack／IRQ／VMA/LMA|stacktop仍UND，實際使用量、IRQ ABI、最終Flash/RAM放置未證；ET_REL地址0不能當完成|
|BOOT/root|原BOOT有限存在性檢查不等於完整0000..0FFF root／installedBOOT相容|
|MCU／PCB／晶振|完整文字型號已詢問、尚未收到，沒有重複要求或推定硬體|
|版本／OTA|server V4.1.00非實機V4.1.60dump；原藍牙接受格式與完整image相容性未驗證|

下一步依[current frontier](current-init-frontier.json)七個地址與必要provider缺口選擇有範圍證據的工作，保留原比較／failure條件。硬體文字資料本身也不能證明resident ROM或原OTA可用；目前不執行target、不模擬target、不連線硬體，不產生偽裝ready的BIN。
