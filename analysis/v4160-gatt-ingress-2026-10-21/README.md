# ID2966 GATT入口與路由重建

本輪補上上一輪缺少的888C GATT guard／跨呼叫解析器與14056路由，以及兩張有限派表的必要分支。原BIN仍固定SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；沒有跨版本填洞。

可讀 `experiments/tsl9-v4160-gatt-ingress-model/` 重建原458B／153指令的語義：GP共用狀態、fragment累積、BE16 length、mod256 checksum、live reads與失敗清state的順序。跨context片段會用收到checksum當次context。length1040指payload，不是chunk長度。原低16index/full length比較與未知callee/觀察預算界線均保留；合成host測試不等於原callback ABI或實機證據。

`native/` 的原7224B code＋32B RO與必要分支已獨立核實，C/C++ byte-equal，44個actual ELF負例拒絕。新增1A6A4五symbolic relative32表項；1A58C七項重用舊191B OBJECT原位資料，另列固定原VA契約。原31真UND不關閉。

`protocol-review/` 封存parser與兩表的原bits／讀域／分支條件；`resident-review/` 封存候選header的22項RV32 syntax assertions、原registration／callback欄位及固定12B copy的條件式精確讀域。它們沒有證明原resident身分、GP初始化或實體硬體。

完整stage使用新 `verify-gatt-ingress-extension.py` 入口，actual W receipt SHA256 `8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852`。原frozen CLI因新增relative32範圍而exit1，已保留實際失敗，未改原檔。新入口精確分區新10筆、保留舊gate，並在實際object/witness核固定7項。詳見ROOT `GATT-INGRESS.md`。`integration-review/`另獨立審查當前stage與驗證入口；不能以standalone或host通過取代完整整合。

所有操作皆本機原檔靜態分析、編譯／link與synthetic host tests。沒有執行或模擬原韌體、連網、BLE/CAN/UART/Flash I/O或對外發布；沒有可安全燒錄的重建BIN。
