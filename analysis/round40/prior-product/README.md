# re-tsl9

固定 TSL9 Runtime／BOOT 的 C11／C++17 重建。R39 補上持久化設定與 RAM 記錄初始化，共 10 個完整原生函式、171 條指令／456B，包括六個 Flash 控制 helper。以可讀 RV32 inline assembly 保留原暫存器、CSR／MMIO 與 stack／ROM 呼叫次序。**尚無可原機啟動或藍牙燒錄的 BIN**；來源是 server V4.1.00，並非原機 V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_config_storage.c)／[介面](experiments/tsl9-contract-model/src/target_config_storage.h)：9E2C 設定初始化與 14A54 記錄初始化有實際本體；9D76／9D9E wrapper、9B6C 與五個控制 helper 同步重建。
- 935C 保持明確外部依賴，未展開其身分資料鏈。RAM `__tsl9_config_records` 僅連結原2000C790位置的觀察窗口，沒有猜測配置。
- [本輪報告](analysis/round39/README.md)、[原機條件](analysis/round39/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地實測](verification-local.json)、[產品清單](export-manifest.json)。

C／C++ unit 各3388B，2公開定義／2 UND／11 relocation；十物件 platform 為28256／28376B，21公開定義／26 UND／192 relocation，無 writable allocated section。26 UND是10個配置／資料及16個直接功能callee，不是全部剩餘工作量；本輪接上兩個caller，同時明列一個函式與一個資料新依賴。原100函式與向量另證保存。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-config-storage-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-config-storage-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

ROM4004C 的 a2=8 單位不明；底層確實前向處理64個word／256B，因此來源範圍、stack初始化及08077B00映射仍未證。Flash status輪詢沒有timeout，本輪未補猜測行為。原MCU／ROM／IRQ／RAM／stack、所有功能、final link與OTA相容性均未完成。全程離線，只編譯與讀ELF，不執行／模擬任何原碼或target、Flash／BLE／CAN／UART／硬體操作。[R38 封存](analysis/round38/README.md)保留。
