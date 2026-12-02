# re-tsl9

TSL9 固定 Runtime／BOOT 的 C11／C++17 freestanding 重建。R50 補上原 82C8 紀錄篩選與 8CFA BLE 佇列封包，共2函式（165指令／470B），整合為21物件 RV32 執行層。C／C++ 函式內以明確 RV32 組語保留原指令與寄存器契約。**目前沒有可在原硬體啟動或透過藍牙燒錄的 BIN**。來源仍 server V4.1.00，尚非原機 V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_bridge_frame.c)／[介面](experiments/tsl9-contract-model/src/target_bridge_frame.h)。
- [R50 報告](analysis/round50/README.md)、[原機必要條件](analysis/round50/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)、[清單](export-manifest.json)。
- 原 12AC0→82C8 接到真實定義，內部8CFA亦已重建。舊227個實體函式、242 FUNC名稱、15 hidden aliases、353B allocated readonly data、82/62向量證據保存；20個舊 object 的 raw SHA全部相同。

兩語 unit 均1972B ET_REL，1public／2UND／5reloc。21物件 platform C／C++為76032／76152B，41public＋15hidden／55UND／615reloc，229實體函式／244 FUNC名稱。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-bridge-frame-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-bridge-frame-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

55UND＝43layout/data＋3direct callee＋9callback位址引用。新增C790狀態基址維持UND；8CFA重用既有BLE state B18C，未猜RAM配置。82C8的raw selector byte與傳送成功不同；ROMcopy之後的長度和handle保留fresh reads。8CFA保留32位迴圈計數器及low16比較、原byte checksum與metadata寫入順序，不補成功碼或額外clamp。

沒有原或重建 target 執行／模擬、網路或硬體動作。MCU／ROM／RAM／IRQ／stack、完整功能、final link／short jumps、V4.1.60差異與OTA仍未證。[R49封存](analysis/round49/README.md)保持完整。
