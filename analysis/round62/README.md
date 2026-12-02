# R62：事件相依的訊息與timer入口

本輪在 [target_ble_dependencies.c](../../experiments/tsl9-contract-model/src/target_ble_dependencies.c) 以C11／C++17 freestanding inline assembly補上17A22與95EC，閉合兩個原有UND。目標仍為原硬體可啟動且相容原藍牙OTA的BIN；目前只有ET_REL靜態證據，沒有ET_EXEC／BIN或硬體成功。

## 窄範圍與實際觀察

| 半開區間 | bytes | ops | 轉移／PC pair |
|---|---:|---:|---|
| 17A22..17A84 | 98 | 29 | 17A7A 4B JAL ra→12864；17A32 I-pair→2000C91C |
| 95EC..9636 | 74 | 24 | 95F2 2B C.JAL ra→93EE；962E 2B C.J x0→9388；95F4 S-pair→2000BECC |

原始最大窗內另有多個entry，沒有把整窗當成函式。完整保留RET9634與其可達零指標分支。合172B／53ops、3direct、2PC pairs、無本輪GP操作或ROM間接呼叫。[原code擷取](dependency-code.json)、獨立[fresh r2/raw/canonical審查](independent-dependency-contract/README.md)、[符號metadata對應](independent-dependency-mapping/README.md)分別記錄來源、控制流程與現有符號關係；語法CFG採callee正常返回的抽象，不能證明實際路徑或回呼執行。

17A22先配置32B stack。17A28把1267寫為SP+4 halfword，17A2E把3寫入SP+6。17A3A載入既有feature_state C91C+8的32位snapshot，依位移把四個位元組寫至SP+7..10；SP+15明確寫零，但SP+11..14沒有本函式的顯式初始化。SP+7/+8/+9/+10均先LBU再SB；17A7A呼叫時a3仍為舊SP+9，a4為舊SP+10，不能當成死讀刪除或補零。

原本已驗證的 [target_can_transmit.c](../../experiments/tsl9-contract-model/src/target_can_transmit.c) 內12864（86B）接收a0=SP+4。12874讀record+11，這對應本入口清零的SP+15；在1286E gate允許的路徑，12878不會走非零的SPI分支。12892指向record+3，ROM4004C copy與189F8 mailbox的實際效果、gate條件及總線傳送仍未驗證；不把局部寫入當成傳送成功。此處只閱讀既有重建C來源，未fresh讀取callee raw或ROM內容。

95EC以a0=3呼叫原93EE，並把原回值寫入既有timer_state+16（BECC）。回值零時直接返回；非零時按原順序寫halfword offsets0/2/6/4/8/10/12，再尾至9388。這不是指標有效、配置大小或scheduler成功的證據，未寫欄位不能推定為零。

## C/C++與保留檢查

單元兩語各1964B，SHA `6c100259e3623ea54150928edee1728158a4eddf5e90c6f9d723d1a093f0fb89`。兩本體172B、7真重定位、5UND；兩條compressed transfer保留type45及原2B寬度。[C](native-green-c.json)／[C++](native-green-cpp.json)通過；[RED C](native-red-c.json)／[RED C++](native-red-cpp.json)則是兩個RET stub的真失敗，正式原碼只在RED後補入，verifier保持不變。

31component平台C115752B，SHA `078216954ace2e4501d54160d655aee53353d51ccfc2f43a96e085af5e4c517f`；C++115872B，SHA `5022ece9d545d33a495fc77ff016680bfb972af60db83c351668b810151357b9`。285physical／324FUNC names、68public／39hidden、136UND、1106relocs。舊283本體／322名稱、全部30個舊component raw物件、441B readonly與82vector records保持相同。12864 public及93EE/9388 hidden同體alias均沿用，無新alias／data allocation。[平台C](platform-c.json)、[平台C++](platform-cpp.json)、[native audit](native-readonly-audit.json)可核對。

本輪unit＋platform兩語552 body/entry checks的選定集合，與R61的560含不同單元，不是進度百分比，也不能跨輪相加。host兩語各2540checks／0failure、130列R56-source fixture未變，64native／73total guards，原53C/H以47整檔＋6完整prefix保留。[C host](host-c.json)／[C++ host](host-cpp.json)與[來源綁定](../../evidence/round62-memory-native-binding.json)沒有新增本輪函式的host語意覆蓋。

父方初始擷取的預期pair count與沿用總計欄位、staging輸出receipt路徑曾不正確，已按實際rows及R61已核對身分修正；[metadata修正](producer-metadata-corrections.json)保留差異。原target code／canonical未改，native verifier未放寬。獨立審查的host checker Path typo也在該封存自己的final receipt中保留，靜態producer未重跑。

## 尚未能燒錄的原因

固定映像仍為伺服器V4.1.00 Runtime76800B/base8000/SHA32639d7d…及BOOT12288B/base1000/SHA650cbb62…，並非截圖V4.1.60實機dump。MCU完整印字與PCB板號、resident ROM身分／ABI、RAM0/4/8建立、動態指標／ownership／邊界、IRQ與完整stack、最終位置及compressed jump距離、BOOT/原OTA接受及恢復路徑都未證。先前17DF6遞迴終止與stack上限仍未知。CH32V208僅是程式線索，未確認實物。

全程離線，未上傳內容、存取第三方API、連線BLE/CAN/UART/SPI/Flash或執行／模擬firmware；沒有假stub充當ROM或未解本體。來源保存與編譯比對不等於原硬體相容。

重跑：`./verify.ps1 -Suite target-ble-dependencies-native`，加`-Cpp`測C++；平台使用`image-platform-native`，記憶體使用`runtime-memory-layout`。[目的地驗證](destination-verification.json)記錄實際專案檢查；[最終交付憑據](../round62-delivery.json)在封存外綁定三個摘要。
