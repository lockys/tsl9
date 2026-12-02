# re-tsl9

以固定TSL9 Runtime／BOOT為證據重建的C11／C++17程式。R29加入BLE生命週期、App註冊表處理，以及使用真實C函式指標的portable role descriptor。**尚未產生可原機啟動或藍牙燒錄的BIN**；固定來源server V4.1.00，非使用者V4.1.60 dump。

- [ble_lifecycle.c](experiments/tsl9-contract-model/src/ble_lifecycle.c)／[介面](experiments/tsl9-contract-model/src/ble_lifecycle.h)：原8A3C、8778、85C0、13C22完整本體，保留live source／RAM、raw32與部分效果。
- [ble_role.c](experiments/tsl9-contract-model/src/ble_role.c)／[介面](experiments/tsl9-contract-model/src/ble_role.h)：BR接同一RAM的RTB／BL；攔截ROM420交typed role_start provider，兩個C callback及NULL保留欄。
- [runtime_ble.c](experiments/tsl9-contract-model/src/runtime_ble.c)：既有DA→RP→queue／consumer來源保持。
- [本輪報告](analysis/round29/README.md)、[callback界線](analysis/round29/callback-binding.md)、[原機條件](analysis/round29/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[產品清單](export-manifest.json)、[目的目錄實測](verification-local.json)。

BR descriptor是明定context的portable介面，**不是原ROM可直接呼叫的表**。table大小／prototype／無context native thunk仍未證明；不能cast傳ROM。新callback/table/context可在caller machine存活時保留，RP及BL的U8／U16資料只同步borrow。啟動、IRQ、ROM與OTA驗證仍未完成。

R29 staging重跑5個host suite，C／C++各23組1,633 checks、0失敗；其餘歷史全套未全部重跑。另有獨立state及parameter／BR fixture，各自收據不等於原BIN覆蓋率。BL RV32 C／C++4,268／4,560 bytes，5 exports、0relocations；七物件部分連結27,236／29,460 bytes、27exports、67defined relocations、0undefined／writable allocated section。兩個R_RISCV_32指向新C callback；function-pointer providers仍未閉合。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite ble-lifecycle
pwsh -NoProfile -File ./verify.ps1 -Suite ble-role -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite ble-role-native
pwsh -NoProfile -File ./verify.ps1 -Suite ble-role-native -Cpp
```

工具是Windows／PowerShell7／MSVC14.44.35207及NDK27.1.12297006 LLVM，換機需核對路徑。只讀原BIN、執行自製測試；不網路、不執行／模擬原BIN、不連BLE／CAN／Flash、不刷寫。[R28封存](analysis/round28/README.md)保留。
