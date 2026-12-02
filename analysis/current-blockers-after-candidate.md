# TSL9 完整目標：候選交付後的必要輸入

目前完整目標未完成：以 C/C++ 重建 TSL9 必要功能與原機執行層，最終產出可由原藍牙 OTA 寫入原硬體的 BIN，並逐項證明硬體、啟動／ROM、記憶體／中斷與更新相容性。

## 本輪重新核對

- 已交付候選 BIN 保持 76,800 bytes，SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，位於 `candidate-bin/ch32v208-2026-10-20/tsl9-ch32v208-candidate.bin`。
- `analysis/candidate-ota-2026-10-20/manifest.json` 所列 13 個分析檔的大小與 SHA256 全部與目的地檔案一致。
- 候選及 OTA 收據仍明列 `target_ready=false`、`ota_verified=false`、`physical_platform_proved=false`、`ROM_ABI_proved=false`；lookup tail 仍缺 272 bytes。
- 自該 OTA 分析包交付以來，交付專案的 `evidence/` 與 `apk-analysis/` 沒有新增檔案；本輪也未收到新的晶片／板號標示或 ROM／Flash 來源。這是所查目錄與會話的邊界，不聲稱整台電腦不存在其他資料。
- 本輪只有本機檔案與雜湊核對，沒有執行候選／APK、模擬硬體、網路或 BLE／CAN／UART／Flash 操作。

## 受阻稽核

使用者要求採最強候選產 BIN，已重新開啟完整目標，並實際完成候選產物。接著的第一個自動延續回合完成 75 頁候選／保存下載頁面、APK framing 與 BOOT 數值接收契約核對。這兩個回合均是 **progress**，不能稱為沒有工作。

然而，相同的原硬體／ROM／實體執行與 OTA 證據條件，在上述候選交付回合、OTA 資料鏈回合及本次重新核對回合中持續缺少。現在已達三個連續目標回合。本次分類為 **no progress after revalidation**：現有成果保持，但沒有新增能改變實機證明的來源；沒有正在等待的已確認程序或硬體工作 handle。

候選最終連結已成功，不能再把歷史 two-UND 嚴格失敗當成目前新候選沒有 BIN 的理由。真正未解的是兩個 ABS 地址沒有實體 ROM／資料 provider 證明，以及其餘原機條件。重跑相同模型、校驗或重新命名原始資料，不能證明這些條件。目標應標記 **blocked**，不是 complete 或使用者未要求的 paused；完整範圍保持。

## 能改變下一步的最小資料

1. 本顆模組的主晶片完整料號、PCB 版號及晶振標示。文字即可；不需要 UID、VIN 或憑證。這些資料先用於確認平台，單靠料號仍不能完成所有硬體證明。
2. 若已有合法取得且可對應版本的 BOOT／ROOT／resident ROM／完整 Flash 檔案，提供既有本機路徑與版本／來源說明。需能處理 ROM 入口 `0x40000`、ROOT／低 RAM 初始化與 ABI，以及資料缺口 `[0x1AC00,0x1AD10)`；不能用其他型號或填值替代。

留存 Runtime 僅關聯 V4.1.00，不是截圖 V4.1.60 的原機 dump。後續仍須分別證明 stack／IRQ／clock、Flash／BOOT 配合、更新恢復、重新開機與必要功能；來源資料與本機核對不等於實機驗收。

候選 BIN、C/C++ 來源與全部分析成果均保留。此記錄不修改歷史封存或安全限制，也不提供未驗證的燒錄程序。
