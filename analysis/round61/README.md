# R61：C/C++ 事件相依函式重建

新增的 C11/C++17 freestanding 實作已整合至 [target_ble_event_helpers.c](../../experiments/tsl9-contract-model/src/target_ble_event_helpers.c)。原始 register-level RV32/RVC 指令使用 C/C++ inline assembly 保存；本輪產物為 ET_REL 可重定位物件，**沒有可藍牙燒錄的 BIN**。最終目標維持 active。

## 可核對成果

| 原始半開區間 | bytes | instructions |
|---|---:|---:|
| 8386..843A | 180 | 68 |
| 10BDC..10C16 | 58 | 22 |
| 10CFE..10D2E | 48 | 16 |
| 10D2E..10F74 | 582 | 207 |
| 17DFA..17E26 | 44 | 13 |
| 94E6..952C | 70 | 23 |
| 10AF6..10B5C | 102 | 40 |
| 17D52..17DFA | 168 | 53 |

[callee-code.json](callee-code.json)記錄8段1,252B／442條指令。獨立[控制流程審查](independent-callee-contract/README.md)使用fresh r2/raw/canonical；[符號對應審查](independent-callee-mapping/README.md)僅讀既有metadata，未冒認fresh raw證據。語法CFG採被呼叫者正常返回的抽象，不能證明路徑可行、終止或間接呼叫有效。

單元 C/C++ 物件各6528B，SHA256 `96302d797928ed6f075a3bd2bb72b8b1cee5b29fe4416e1d2581140ef8c9613f`。8個本體、15直接轉移（12×4B、3×2B）、28PC pairs（I19/S9）、71真重定位與13明確UND均通過。[C](native-green-c.json)／[C++](native-green-cpp.json)保留完整驗證結果。

平台C物件114872B，SHA `ae44a9bae051759284e228df00409c4d96e35d291a28a252ccbbcc1b44a54b71`；C++114992B，SHA `f32f8661af36edab61f031acb2f5e63e0b5ffafa30b2945036759c665ca739df`。30components、283physical／322FUNC names、66public／39hidden、1099relocs、138UND；舊275physical／310names與26個未改component保持原bytes，441B readonly與82vector records也未改。[平台C](platform-c.json)／[平台C++](platform-cpp.json)及[native audit](native-readonly-audit.json)可核對。

共用現有8CFA與9102別名；新增13CAC、12EF6、93EE、9388四個strong hidden同體alias，沒有重複本體。舊事件處理器5個direct callee符號與94E6地址引用已綁到實際本體。新 `tsl9_runtime_unported_17a22` 與地址限定 `tsl9_event_reference_95ec` 仍明確UND，沒有讀取或虛構內容。

## 語意與工具陷阱

- 8386以32位shift/OR組合直到83F0的SH才截16。輸入65536時原低16結果256；先cast uint16的byteswap會變0，不能改寫。
- 10D2E使用GP+92載入的指標，維持43B步距掃描。ROM4003C/40040回值保留原樣，未命名為成功／失敗。
- 17D52在17DF6遞迴時仍保留16B框架；不改成tail，也沒有證明終止或stack上限。
- 94E6的9524為C.J尾至9388；9526是後續LW RA，不是callsite。17E22是4B JAL x0，範圍須至17E26；952A RET須保留至952C。
- 初次編譯檢查實際失敗：94E6的兩條compressed transfer被展寬，17D52兩組self HI/LO與self C.JAL被提早解析，僅66重定位。保留[失敗C結果](native-before-relocation-fix-c.json)與[原始實作](native-before-relocation-fix/target_ble_event_helpers.c)。正式修正以原始2B opcode skeleton加真R_RISCV_RVC_JUMP relocation，self HI/LO也顯式保留type23/24。沒有放寬verifier或mask，未用舊絕對位址塞值。最終位置仍需滿足compressed jump的距離限制，ET_REL成功不證最終link可行。
- [RED C](native-red-c.json)／[RED C++](native-red-cpp.json)為8個RET stub的真失敗。驗證條件在修正前後不變。

C/C++當前native cohort共560項body/entry checks通過，不能相加舊輪次或當作功能完成率。host memory checker兩語各2540checks／0failures，130列R56-source fixture不變；62個當前native guards、47整檔加6完整prefix保留原53C/H，合計71input guards。[C host](host-c.json)／[C++ host](host-cpp.json)與[來源保存](../../evidence/round61-memory-native-binding.json)區分證據層級。

## 原硬體燒錄尚缺條件

來源仍是伺服器V4.1.00 Runtime（76800B、base8000、SHA32639d7d…）與BOOT（12288B、base1000、SHA650cbb62…）；不是截圖V4.1.60實機dump。MCU/PCB完整印字、resident ROM內容與ABI、RAM0/4/8人口／初始化、實際指標與配置範圍、IRQ執行、最終記憶體／短跳配置、原OTA接受與回復路徑仍未知。先前CH32V208只是程式線索，並非實物型號確認。

全程僅本機靜態反組譯、C/C++編譯、ELF整數metadata檢查與host合成資料測試。未呼叫第三方API、未上傳內容、未連BLE/CAN/UART/SPI/Flash、未執行或模擬firmware，未產生ET_EXEC/BIN。依賴仍使用真UND，沒有以stub宣稱硬體成功。

重跑本機單元：`./verify.ps1 -Suite target-ble-event-helpers-native`，加`-Cpp`測C++。平台使用`image-platform-native`；memory使用`runtime-memory-layout`。結果只證明上述離線層級。

實際目的地檢查見[destination-verification.json](destination-verification.json)，最終[交付憑據](../round61-delivery.json)在封存外綁定產品、分析與驗證三個摘要。
