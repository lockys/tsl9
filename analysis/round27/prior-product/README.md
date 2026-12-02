# re-tsl9

以固定 TSL9 Runtime／BOOT 為證據重建的 C11／C++17 程式。R26 將免打擾 core、actions、提示資料及mode0回報控制整合到同一份 freestanding C 來源；既有 BLE／kernel／共用 RAM 橋接使用這些來源。

**目前有主機測試與 RV32 物件，尚無可在原硬體啟動或經藍牙燒錄的完整替代 BIN。** 來源為固定 server V4.1.00，不是使用者V4.1.60裝置dump。[本輪報告](analysis/round26/README.md)與[原機條件](analysis/round26/native-target-status.md)記錄證據和缺口。

## 程式

- [dnd_actions.c](experiments/tsl9-contract-model/src/dnd_actions.c)／[介面](experiments/tsl9-contract-model/src/dnd_actions.h)：32入口共用來源，只有stdint；沒有主機RAM陣列、heap或實體MMIO操作。
- [general_helpers.c](experiments/tsl9-contract-model/src/general_helpers.c)：主機RAM／ROM／MMIO／schedule adapter，移除已遷移的mode0／pending／clock與pattern helper本體。
- [獨立effects測試](experiments/tsl9-contract-model/tests/test_dnd_effects.c)與[核心測試](experiments/tsl9-contract-model/tests/test_dnd_freestanding.c)：只編譯共用module即可執行，不需要tf_model。
- [功能盤點](FEATURE-COVERAGE.md)、[交付清單](export-manifest.json)、[目的目錄驗證](verification-local.json)。

B57E→16F4A、170E2→A212、1049A→908E、DND→9432／13B5C均在共用模組內執行。13160報文建構仍是明示的本地callee，ROM／RAM／MMIO／排程也需要真正目標backend。DA_EFFECTS_API_VERSION=2保留value／known、prefix及HALT／TRANSFER；原VA仍是邏輯身份，沒有自動成為新linked函式指標。

## 驗證

Windows、PowerShell7、MSVC14.44.35207 x64；RV32使用既有NDK27.1.12297006 LLVM。換機需核對腳本內工具路徑。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite dnd-effects
pwsh -NoProfile -File ./verify.ps1 -Suite dnd-effects -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite dnd-native
pwsh -NoProfile -File ./verify.ps1 -Suite dnd-native -Cpp
```

R26主代理在staging執行16項host suite，每種語言150組／24,363項、0失敗；其中effects8／1,240、freestanding9／472、core19／612、actions14／10,958。兩份獨立契約測試及GH／TA adapter測試另有收據。歷史全套未全部重跑；目的目錄的重跑範圍以verification-local.json為準。

RV32 C／C++物件為10,280／11,100 bytes，ET_REL、entry0、4個C ABI exports；無undefined symbol／writable allocated section，唯一重定位指向已定義da_run_pair。這是需要連結與原機backend的功能物件，尚不是韌體映像。

## 原機缺口

13160必要下游、精確MCU／PCB／resident ROM、target startup／linker／IRQ、BLE／radio／Flash／CAN／watchdog runtime、必要consumer／設定事件鏈及更新接受／恢復規則尚未完成。使用者尚未選擇完整Runtime或保留原下層的混合映像。原機backend與實體驗證不能由主機測試替代。

固定BIN僅作唯讀資料；測試只執行自行重建的程式。維持離線、不呼叫第三方API、不執行／模擬原BIN、不連接BLE／CAN硬體、不刷寫。先前[R25](analysis/round25/README.md)與[R24](analysis/round24/README.md)封存保留。
