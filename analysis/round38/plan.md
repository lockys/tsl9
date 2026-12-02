# R38 GPIO 與排程相依鏈

前輪 R37 219產品／82分析／8原生物件已 fresh audit，分類 progress；goal仍active。

本輪以真實呼叫／參照閉合 9B2C GPIO初始化、9B14狀態toggle與其五個依賴：9102完整15槽排程、9A02、18CDC完整雙組配置與RET後tails、9ACE、9AB0。7函式230指令648B。排程兩PCpair顯式連 __tsl9_scheduler_slots（原2000BE08..BEBC，180B）；callback一PCpair連實際9AB0函式，禁止猜RAM配置。

先真正RED兩語7失敗，再編譯GREEN／第9物件平台；驗4directcalls/tail包含C.JAL與C.J不同rd，以及3HI/LO pairs。保留原93functions、vector與原資料，獨立GPIO／scheduler審查，目的地重驗後封存。

全程離線：不執行或模擬原碼、不連網、不做BLE/CAN/UART/Flash，不解secret constants13EFC/13F00或dispatch13E6A。9B6C是下一函式，不混入9B2C。原機MCU／ROM／IRQ／RAM與OTA仍未證明；不宣稱可燒錄。
