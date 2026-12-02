# re-tsl9

固定 TSL9 Runtime／BOOT 的 C11／C++17 重建。R40 接上真正 BLE 初始化入口8E82、排程初始化9058、事件消費者8FF8及參數wrapper85C0，4個完整原生本體186指令／540B，另有原13B唯讀廣播資料。以可讀RV32 inline assembly保留原register／ROM／GP／stack次序。**尚無可原機啟動或藍牙燒錄的BIN**；來源server V4.1.00，不是原機V4.1.60 dump。

- [本輪來源](experiments/tsl9-contract-model/src/target_ble_platform.c)／[介面](experiments/tsl9-contract-model/src/target_ble_platform.h)：R36原壓縮call現在連到真正8E82；R38登記函式與本輪runner／init共用 `__tsl9_scheduler_slots`。
- runner一次處理第一個低15位event；NULL callback也consume bit，mode0會先清slot再callback。13B廣播資料單獨驗真RO object／原bytes／無data relocation，沒有複製未知19A94表。
- [本輪報告](analysis/round40/README.md)、[原機條件](analysis/round40/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地實測](verification-local.json)、[產品清單](export-manifest.json)。

兩語unit各3468B，1public／9UND／26reloc；十一物件platform30860／30980B，22public／33UND／218reloc，無writable allocated section。33UND包含12layout/data、19個直接callee及2個候選callback位址；入口展開使實際依賴可見，不能用數字當剩餘總工作量。原110函式與向量另證保存。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-platform-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

19736／1986A／12388／173BC與87C4／85E2保持opaque；不讀身分資料或保護dispatch。ROM ABI／參數單位／callback存續性、BLE共享資料、19A94表範圍、原MCU／IRQ／stack、所有功能、final link／shortjump range與OTA均未證。全程offline只編譯與ELF核對，不執行／模擬target、網路、BLE／CAN／UART／Flash／硬體。[R39封存](analysis/round39/README.md)保留。
