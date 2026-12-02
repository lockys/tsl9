# 原機與OTA條件

本輪產物是可編譯、可進行靜態位元與重定位驗證的C/C++重建程式。最終連結仍因70個真實未解析符號失敗，沒有標為可燒錄的BIN。

已確認：原有382個本體保持；新增199個程式區塊；10張有界相對跳躍表；原38個RAM位址標籤、136B initializer與35,152B NOBITS保持。這些證據來自本機檔案、編譯器、ELF與host整數fixture，沒有實體執行證據。

仍缺：主晶片完整型號、PCB版號與晶振標示；完整BOOT/root範圍與resident ROM ABI/callability；RAM0/4/8的真實用途；IRQ約定、stack上界、最終VMA/LMA、原機更新封裝與接受條件。APK、截圖、既有應用BIN均不能單獨證明以上事項。

繼續工作時仍先處理可由既有證據確認的依賴；不以stub、零表、absolute假provider或忽略未解析符號產生看似完整的BIN，不修改原有比較或失敗路徑。沒有對BLE／CAN／UART／SPI／Flash或第三方服務執行任何操作。
