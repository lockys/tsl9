# re-tsl9

以固定TSL9 Runtime／BOOT為證據重建的C11／C++17程式。R31加入原生reset與完整時鐘初始化C，包含RV32 volatile MMIO後端及保存原暫存器效果的naked shim。**尚無可原機啟動或藍牙燒錄的BIN**；固定來源server V4.1.00，非使用者V4.1.60 dump。

- [startup_clock.c](experiments/tsl9-contract-model/src/startup_clock.c)／[介面](experiments/tsl9-contract-model/src/startup_clock.h)：原1849E..18588完整93條指令範圍，ordered MMIO、初始4096次等待、fresh ready重讀與後續等待。
- [target_reset.c](experiments/tsl9-contract-model/src/target_reset.c)／[介面](experiments/tsl9-contract-model/src/target_reset.h)：真正RV32 naked reset，先gp/sp，再data／bss／CSR、原生C clock與ROM handoff；保留8個必須完成的linker symbols。
- [gatt_runtime.c](experiments/tsl9-contract-model/src/gatt_runtime.c)與[gatt_parser.c](experiments/tsl9-contract-model/src/gatt_parser.c)：既有R30接收、portable callback與共用RAM執行鏈保留。
- [本輪報告](analysis/round31/README.md)、[原機與連結條件](analysis/round31/native-target-status.md)、[register handoff修正](analysis/round31/register-handoff.md)、[功能盤點](FEATURE-COVERAGE.md)、[精確清單](export-manifest.json)、[目的目錄實測](verification-local.json)。

R31 staging重跑時鐘及GATT整合，C／C++各8組458 checks、0失敗；時鐘自身5組153 checks。原生時鐘C／C++ ET_REL為2,736／2,856 bytes、3exports、0undefined；reset+clock為3,816／3,936 bytes、4defined exports及8個明確未定義layout symbols。沒有dummy main/vector、最終linked ELF或BIN。候選SDK型別核對不等於physical ROM ABI通過；新的48B shim與巢狀C stack／IRQ時序仍需驗證。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite startup-clock
pwsh -NoProfile -File ./verify.ps1 -Suite startup-clock -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite startup-clock-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-reset-native -Cpp
```

環境為Windows／PowerShell7／MSVC14.44.35207與NDK27.1.12297006 LLVM，換機須核對路徑。僅執行自製測試／編譯；無網路、原BIN執行／模擬、BLE／CAN／UART／Flash或實機刷寫。[R30封存](analysis/round30/README.md)保留。
