# re-tsl9

以固定TSL9 Runtime／BOOT為證據重建的C11／C++17程式。R27新增freestanding A0報文與DA→RP直接C呼叫鏈。**尚無可原機啟動或經藍牙燒錄的替代BIN**；來源是server V4.1.00，非使用者V4.1.60裝置dump。

- [dnd_actions.c](experiments/tsl9-contract-model/src/dnd_actions.c)：免打擾core／actions／提示與mode0控制，32個辨識入口。
- [report_packet.c](experiments/tsl9-contract-model/src/report_packet.c)／[介面](experiments/tsl9-contract-model/src/report_packet.h)：13160的76-byte A0報文、live reads與兩slot auth分支。
- [dnd_report.c](experiments/tsl9-contract-model/src/dnd_report.c)／[介面](experiments/tsl9-contract-model/src/dnd_report.h)：DA直接C呼叫RP，無舊VA函式指標cast。
- [general_deep.c](experiments/tsl9-contract-model/src/general_deep.c)：A0主機adapter共用同一RP來源；B0既有路徑保留。
- [本輪報告](analysis/round27/README.md)、[原機條件](analysis/round27/native-target-status.md)、[呼叫／buffer合約](analysis/round27/callback-binding.md)、[功能盤點](FEATURE-COVERAGE.md)、[產品清單](export-manifest.json)、[目的目錄實測](verification-local.json)。

R27 staging：19項host suite，C11／C++17各182組、91,387 checks、0失敗。另有獨立packet每語言5,168、GD adapter484、binder958 checks。目的目錄重跑範圍以verification-local.json為準；歷史全套未全部重跑。

RP物件C／C++為4,816／5,008 bytes；DA＋RP＋DR部分連結15,528／16,708 bytes、8個C ABI exports、19個已定義重定位、零undefined與writable allocated section。ET_REL仍需最終連結；function-pointer providers不會列為undefined，並未因此驗證原機依賴。

Windows PowerShell7／MSVC14.44.35207；RV32使用既有NDK27.1.12297006 LLVM，換機需核對工具路徑。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite report-packet
pwsh -NoProfile -File ./verify.ps1 -Suite dnd-report -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-native
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-native -Cpp
```

仍缺原生8CFA queue／87C4通知consumer、實體ROM／BLE、精確MCU／PCB、startup／linker／IRQ、外設與OTA接受／恢復。完整Runtime或混合策略尚待決定。只讀固定BIN、執行自製測試；離線、不呼叫第三方API、不執行／模擬原BIN、不連BLE／CAN／Flash、不刷寫。[R26封存](analysis/round26/README.md)保留。
