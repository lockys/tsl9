# ID2966 main／直接 callee 依賴重建

本輪在上一輪真正clock/vector/IRQ整合上新增main18B與八個callee bodies366B。七個原UND直接入口以及main由真實section-backed FUNC提供，沒有使用dummy或ABS代替；19296的尾跳目標19282另保留20B實體本體。

原生來源與最新驗證入口位於`../../experiments/tsl9-v4160-startup/verify-dependencies.py`，功能、來源地址與剩餘依賴見同目錄`DEPENDENCIES.md`。固定原映像SHA256為`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

- `main-review/`：從原bits／r2核對18B main、兩呼叫引用與ROM→mepc交接限制；另列9250初始化鏈與8180重複loop，沒有把bounded view當完整跨地址閉包。
- `callees/`：七入口加必要tail leaf的完整本地CFG、366B／8sections、10reloc，單獨C/C++元件與原始來源取證；ROM4007C與4004C的pointer未知，另有C038資料base，三者清楚區分。
- `integration-review/`：獨立審閱真正ELF／原bits及新舊引用，避免把producer的passed欄位當作完整證明。
- `destination-verification.json`：交付到指定專案後，fresh編譯、檔案讀回與受保護舊檔檢查；只有存在且passed才表示該交付完成。

工作區整合已通過1706B code＋456B RO＝2162B原bytes、26allocations、223relocations與35160B單一NOBITS carrier。八個RAM views同section，不供應假runtime值。嚴格link仍因8180／9250／ROM40000三個直接依賴失敗，不產可執行成品或BIN；這三項不是整份韌體的總缺口。

六處已納入元件的間接call、另見於8180的RAM0呼叫、所有resident ROM／IRQ／硬體與BLE OTA條件保持未證實。精確晶片印字目前無法取得；舊V4.1.00／R81及其272B缺口保持原有範圍。原goal仍未完成，本輪不執行／模擬目標、不操作裝置、不發API請求。
