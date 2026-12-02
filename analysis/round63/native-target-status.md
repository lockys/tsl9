# 原機與可燒錄 BIN 條件：R63

目前是可重現編譯並靜態核對的 C/C++ ET_REL，沒有ET_EXEC／BIN。原機相容目標持續active。函式數、UND數與host測試數不代表完成比例。

| 必要條件 | 現有證據 | 缺少條件／下一步 |
|---|---|---|
| 原始輸入 | server V4.1.00 runtime與BOOT身分固定 | 截圖V4.1.60的原機映像／差異仍無 |
| MCU／PCB | 先前CH32V208軟體線索 | 需要主控完整印字、PCB板號；尚無使用者實物確認 |
| Reset與ROM | 保留reset handoff與有界公開ROM片段 | residentROM身分、真正entry／provider／ABI及RAM0/4/8建立未閉合 |
| 服務相依 | 15378完整3494B與1012B table，9既有共用目標 | 85新直接callee＋2opaque refs；不假設15378是boot mandatory |
| 平台依賴 | 32components、222真UND；舊body/data/vector保存 | 新增未知要逐角色、原site與caller證據排序；不以stub湊連結 |
| 記憶體／中斷 | 有界GP witness與host模型；82vectors | allocation、pointer lifetime、physical IRQ ABI、stack上限及最終placement未證 |
| 原藍牙OTA | 先前APK格式與離線協定資料保留 | 最終image layout、BOOT相容性、更新完整性與可恢復性仍未證；無硬體連線 |

下一輪優先沿已知啟動／BLE／服務／OTA相依做有界靜態分類，區分真正初始化路徑、command-only分支與indirect未知。既有protected函式／資料不自行擴讀；目前85新callee沒有內容讀取或可調用性證明。

[完整本輪證據](README.md)／[相依分類](independent-critical-mapping/README.md)／[原生核對](native-readonly-audit.json)。全部為離線證據；host模型通過不代表原機或OTA通過。
