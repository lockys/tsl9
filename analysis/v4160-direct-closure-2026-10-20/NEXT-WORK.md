# 原機BIN目標與後續證據

完整目標仍是C/C++必要功能與原機執行層，以及經證明可由原BLE OTA寫入原硬體的BIN。直接callee本體的補齊不代表全部程式、間接目標、資料或原機契約已還原。

1. 以最新actual ELF的引用用途重新分類UND。即使ordinary direct-control UND只剩ROM，也仍須追loaded pointers、callback、相對dispatch表及未知callee／ROM副作用；不以call名稱清空當成程式閉包。
2. 沿用本輪materialization-review已證的1A680／1A6B8有限域：各28B、索引0..6，分別6／7個不同原目標，guard、word、mod32目標計算與首指令均已核。下一步是實際捕獲這些目標的CFG與有界RO視窗，並在C／C++物件表示每筆target-minus-base語意；不能將raw相對offset當成可任意移動的完整實作。共享code只能有一次物理配置，缺少provider仍須fatal；新實作需另驗與這份原始證據一致。
3. 原1AAE8 index只有正常reset清零與已知writer寫0..6的條件式證據，實際生命週期不變量尚未證。其他materialized地址須追實際consumer；傳給未知ROM的數字參數不能直接當extent或ABI證明。不能猜填資料、借其他版本、把似code的bytes當成執行證據或假建C原型。
4. MCU／PCB印字目前無法讀取；原BOOT、resident ROM、physical memory／stack、IRQ及OTA封裝／驗收仍需實際證據。候選晶片、固定GP／SP、靜態編譯與numeric witness均不能替代原機相容性。

維持離線、不執行／模擬RV32、不接觸硬體或刷寫；全gate未證前保持target_ready、native_bin與ota_verified=false。
