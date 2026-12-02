# 後續必要證據

1. 真正執行鏈仍受 resident 的 GATT registration／回呼 ABI、原 slot words、RAM 初始化與 IRQ 條件約束。本輪只納入命令本體與必要相依，不能把 raw pointer 鏈全稱為已驗證的整機執行層。
2. 四份BOOT有實際回覆差異，尤其W empty/1026 echo。需要本顆裝置的合法版本／來源證據，才能確認哪套BOOT與App、Runtime、Flash/ROOT配合；不能依頁面大小或版本標籤猜選ID2815燒錄。
3. 未知 provider 包含身份來源、copy/alloc/free、排程、TX及Flash quarter效果。原guard與順序保留，下一步逐項接到原機實作時仍需證明ABI／部分效果／回傳，不能用合成provider代替。
4. Native仍有31真UND。Code views不代表C函式簽名或原canonical契約完成；舊bounded資料讀域也不能因新模組通過而推廣到任意indirect/RAM alias。
5. 完整燒錄要求仍需硬體、boot/ROM/stack/IRQ/clock、實體Flash、傳輸接受、更新復原及重啟必要功能證明。使用者無法讀晶片印字，不重複索取；維持既有離線範圍，不額外連網或操作硬體。
