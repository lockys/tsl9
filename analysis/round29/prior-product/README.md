# re-tsl9

以固定TSL9 Runtime／BOOT為證據重建的C11／C++17程式。R28加入原生BLE queue、完整87C4事件本體，以及DA→RP→queue的直接C呼叫鏈。**目前仍沒有可原機啟動或藍牙燒錄的替代BIN。** 固定來源server V4.1.00，非使用者V4.1.60裝置dump。

- [runtime_ble.c](experiments/tsl9-contract-model/src/runtime_ble.c)／[介面](experiments/tsl9-contract-model/src/runtime_ble.h)：免打擾／A0／BLE的同一backend綁定，實際呼叫DR與BT。
- [ble_transport.c](experiments/tsl9-contract-model/src/ble_transport.c)／[介面](experiments/tsl9-contract-model/src/ble_transport.h)：8CFA同步frame builder、87C4完整事件優先與raw32 remainder、分塊／配置／重試／submit流程。
- [dnd_actions.c](experiments/tsl9-contract-model/src/dnd_actions.c)、[report_packet.c](experiments/tsl9-contract-model/src/report_packet.c)、[dnd_report.c](experiments/tsl9-contract-model/src/dnd_report.c)：既有DA／RP／DR原生來源保持。
- [本輪證據](analysis/round28/README.md)、[原機條件](analysis/round28/native-target-status.md)、[生命週期及ABI](analysis/round28/callback-binding.md)、[功能盤點](FEATURE-COVERAGE.md)、[產品清單](export-manifest.json)、[目的目錄實測](verification-local.json)。

新host整合測試以同一RAM將82-byte A0 frame經20-byte分塊提交給自製provider並逐byte比對。這是本機合成測試，未送出無線訊號。RTB_API_VERSION=1／BT_API_VERSION=1；ROM76 returned需明示完成effects，HALT／TRANSFER保留prefix。backend及machine需位址穩定且不可重入，providers不能擅自保留borrowed buffer。

本輪staging重跑5項host suite，C／C++各36組12,621 checks、0失敗；並非重跑所有歷史suite。目的目錄實測另以verification-local.json為準。BT RV32物件4,932／5,180 bytes，3 exports、0relocations；五物件部分連結21,260／22,920 bytes，15 C ABI exports、39defined relocations、0undefined／writable allocated section。Function-pointer providers仍是外部依賴，零undefined不證明其實作。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite ble-transport
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-ble -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-ble-native
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-ble-native -Cpp
```

工具為Windows／PowerShell7／MSVC14.44.35207及既有NDK27.1.12297006 LLVM；換機需核對路徑。原機尚缺精確MCU／PCB／ROM、startup／linker／IRQ、callback table binding、外設runtime及OTA接受／恢復。只讀固定BIN、執行自製程式，維持離線，不執行／模擬原BIN，不呼叫第三方API、不連硬體、不刷寫。[R27封存](analysis/round27/README.md)保留。
