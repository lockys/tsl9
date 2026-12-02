# 保留原目標的後續工作

完整goal仍是C/C++必要功能與原機執行層，以及經證明可由原BLE OTA寫入原硬體的BIN；本輪case closure與symbolic table不取代該目標。

1. 從最新actual ELF挑69個ordinary direct UND，對原bits／r2 CFG、舊226配置、共享tail與真指令邊界做盤點，再捕獲真body。向外無link edge仍是控制依賴，不可假RET或猜C ABI；已有storage要真section view／provider引用，不重配bytes或用ABS冒充實作。
2. 22個materialized身份繼續依consumer分類。新1069E也是未提供身份，不因像code便擅定型別。1AAE8仍有首次index與ROM／alias／writer生命週期缺口，不能猜填table或借其他版本。
3. 沿用本輪三張表的有限域與已捕獲targets，不重做已通過的純盤點。後續每新增body可能揭露新間接域或caller依賴；對table expressions保完整同址RELA multiset、initial word與addends，並以實際link核原值，不能只檢查最終sum而漏掉額外抵消pair。
4. 原chip／PCB印字目前不可讀；BOOT／resident ROM、physical memory／stack／IRQ、全部必要功能與OTA封裝／驗收仍須實際證據。固定GP／SP、候選SDK、compiled objects、host模型與numeric witness不能替代原機相容性。

持續離線、不執行／模擬RV32、不刷寫、不造stub／假ROM；所有原機gate未證前，target_ready、native_bin、ota_verified保持false。
