# V1.31 候選 resident 的 0x40038 表項

既有 [QingKe 手冊／SDK 追蹤](qingke-mode3-sync-exception/README.md) 已固定來源並指出：`EXC_IRQn=3` 和 `HardFault_IRQn` 別名並不能證明同步 load fault 路由至 slot 3；SDK slot 5 的 machine ECALL 也不能直接套用 mcause 5。現存資料不足以閉合硬體映射，不作猜測。

另一個有界靜態入口：固定的 WCH V1.31 SDK 稀疏 carrier 在 `0x40038` 的小端 word 為 `0x433a8`，該位址起始 16 bytes 為 `411126c2b747024006c622c483a4c720`。既有 [APP ROM driver 分析](rom-driver-family-2026-10-24/README.md) 記錄 APP 使用 0x40038 表項；此處只核對候選表項及入口 prefix，並未證明兩者在原機實際相接，也不推定函式語意或完整控制流。

`python -m unittest discover -s tests -p test_resident_slot_40038.py -v` 使用既有固定 source-map hash 與逐 segment hash 檢查載入候選，並分別變更或移除表項及入口 prefix 的首末 bytes，直接檢查拒絕。未填補稀疏缺口；未執行韌體或操作硬體。候選來源不是原機 resident 證據，表項、記憶體映射、ABI 與執行時狀態仍須獨立證明。
