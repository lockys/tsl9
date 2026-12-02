# 後續必要證據

1. 繼續由62個materialized-only的actual source-PC與consumer ledger追用途：code pointers、資料來源、descriptor與runtime state必須分別證明。不因指標間距、setter常數或candidate SDK猜extent／prototype。
2. 優先追F4D0／F578到F498的codepointer來源與真body；這只證目前特定callback來源，不證所有incoming a5或ABI。其他ROM40048／4004C／40050／40058 slots與resident40000同樣保持未知。
3. 1AB58真read偏移1..7，basebyte0未證，generic需明示data-fragment／address-anchor模型才可合理表示。不得硬補8B或用ABS／code view消除UND。1AAE8索引生命週期、alias與缺744B仍不填補。
4. 1A430／454／478來源表的BF86 limit與BF88 pointer全生命週期尚未閉合，setter17不等於全域bound。三個copy來源窗口只在明列D／no-wrap條件下證source-read範圍，不能當實體RAM／stack已驗證。
5. 仍需逐項證明實體MCU／PCB、BOOT／resident ROM、Flash／RAM／stack／IRQ、完整必要功能及原藍牙OTA封裝／接受條件。使用者目前無法讀晶片印字，不重複要求或猜定案。

目前具名非ROM直接UND為零，只描述已捕獲程式的直接引用；不表示whole-program或hardware完成。Strict link保持fatal，所有target／BIN／OTA readiness gates為false，無原機執行／模擬／刷寫。
