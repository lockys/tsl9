# re-tsl9

以固定TSL9 Runtime／BOOT為證據重建的C11／C++17程式。R32加入真正RV32 BLE BB／LLE naked中斷入口，C與C++輸出各自通過完整原函式12B／134B逐byte比較。**尚無可原機啟動或藍牙燒錄的BIN**；固定server V4.1.00並非使用者V4.1.60 dump。

- [target_irq.c](experiments/tsl9-contract-model/src/target_irq.c)／[介面](experiments/tsl9-contract-model/src/target_irq.h)：原BB／LLE入口、29暫存器save/restore、128B frame、RAM callback與mret。只編譯／靜態檢查，從未執行IRQ。
- [target_reset.c](experiments/tsl9-contract-model/src/target_reset.c)與[startup_clock.c](experiments/tsl9-contract-model/src/startup_clock.c)：保留R31的原生reset、時鐘及暫存器shim。
- [本輪報告](analysis/round32/README.md)、[IRQ邊界](analysis/round32/irq-boundary.md)、[原機條件](analysis/round32/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[產品清單](export-manifest.json)、[目的目錄實測](verification-local.json)。

C／C++ IRQ單物件部分連結均1256B、2exports、0UND／reloc；reset+clock+IRQ三物件為4288／4408B、6defined exports、8個明確layout UND及21relocs，皆無writable allocated section。這些是ET_REL；沒有dummy main/vector、最終linked image或BIN。RAM callback安裝、physical ROM／PFIC IRQ ABI、整機stack／中斷及OTA仍未驗證。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-irq-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-irq-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite platform-native -Cpp
```

環境為Windows／PowerShell7／MSVC14.44.35207及NDK27.1.12297006 LLVM。無網路、原BIN執行／模擬、BLE／CAN／UART／Flash或實機刷寫。[R31封存](analysis/round31/README.md)保留。
