# R58：C/C++ HAL初始化與LLE provider cache

新增[原生C/C++來源](../../experiments/tsl9-contract-model/src/target_ble_hal_init.c)與[介面](../../experiments/tsl9-contract-model/src/target_ble_hal_init.h)。原19736現在是完整308B／106指令重建，直接依賴的18E5A helper為30B／12指令。兩者以C11／C++17 freestanding編譯；暫存器入口與架構操作使用RV32 inline assembly，沒有宣稱portable host或實體ABI。

**尚無可經原藍牙OTA燒錄的重建BIN。** 本輪是必要原機執行層進展，目標維持active；來源仍是固定server V4.1.00，而非原機V4.1.60。

## 關鍵已確認事實

原始[14B prefix證據](independent-writer/prefix-evidence.json)直接解碼以下鏈：

| PC | 動作 |
|---|---|
| 19736 | a5=20000000 |
| 1973A | 從20000008讀4B到a5 |
| 1973C／1973E | SP減96並保存s0，不改a5／GP |
| 19740 | 將a5寫4B到GP+384 |

兩次存取間沒有ROM或外部呼叫。若入口GP仍為reset的20004000，目的地就是20004180。這證明cache writer與來源地址，不證明RAM8的實際值、建立者、可呼叫性或GP跨外部呼叫的實體保持。

[獨立原碼／writer核對](independent-writer/README.md)另把舊651個unresolved source stores細分成426 stack-relative、109 symbol/linker-relative、116 base仍未知。舊26個native來源沒有固定或partial-overlap critical writer；reset的GP384清零是條件式zero初始化，不是有效callback建立。新增19740是本輪新原碼事實，不能與舊範圍的陰性結論混為一談。

[公開WCH參考](independent-rom-reference/README.md)保留commit／rawSHA／retained lines：RAMJT0／1／2對應RAM0／4／8；WCHBLE_Init先cache LLE指標，之後version check、cfg、BLE_LibInit、CRC與IRQ。scheduler使用global load後JALR。這支持用途對照；不單憑公開SDK證明TSL9型號、global型別／地址、ROM版本或執行結果。

## 原生實作與限制

HAL保留原2條4B JAL、6個AUIPC/ADDI own-anchor pair、三個failure self-loop1975C／19834／19844、96B frame、所有fresh ROM/MMIO accesses及先後次序。外部結果只保留原6次byte複製，未讀取值。18E5A是40021014的OR／AND-not masked update，對照公開CRC/AHB clock步驟；不是IRQ priority helper。

- 原8EA6 caller已解析至真正19736定義。
- 1950C用既有strong hidden alias共用6B本體，不複製。
- 1A7A0版本資料內容、2000418C記憶體配置、18CAA reader及194EE／19512／19544 callback本體保持外部依賴。未讀版本字串、身份內容或這些callee。
- 2000418C與raw SH7000存在；若以byte單位解釋，數值端點為既有BLE_state base2000B18C。這只是條件式鄰接，不是已證allocation或ROM實際參數單位。
- 原ROM4003C結果、raw21／64、ROM400A4結果分流與三個failure loops全部保留，沒有硬編成功或繞過版本／初始化檢查。

[原生驗證器](../../experiments/tsl9-contract-model/verify-target-ble-hal-init-native.ps1)與[最終C](native-green-c.json)／[C++](native-green-cpp.json)各產2256B ET_REL，物件SHA f53fac06…8dc9f；兩本體338B、2JAL、6真HI23/LO24與own-anchor逐核。最初[RED C](native-red-c.json)／[C++](native-red-cpp.json)的兩個ret stub各只有2B，兩本體與reloc均失敗；沒有把編譯失敗當RED。

[統計欄位更正](verifier-summary-correction.json)保存初次GREEN的舊4/2輸出與preimage；當時body子項已核2/6，之後改從子項計數並重新跑兩語GREEN，未改原生碼。獨立worker另在自己的目錄以相同輸入跑兩語producer及不同ELF/parser核對，不是只讀父pass欄位。

## 整合與回歸

[整合C](platform-c.json)／[C++](platform-cpp.json)為98720／98840B，27物件、260實體／287名稱、56public／27hidden、123UND／900reloc、441B RO。[原生唯讀稽核](staged-native-readonly-audit.json)核舊258實體／285名稱、全部26raw components、共享1950C及RO保持；82筆vector紀錄也逐項保持。

UND由118變123：原19736消除，展開的六個依賴新增。這是揭露原opaque函式內部尚缺條件，沒有以數值綁定、最小storage或dummy壓低UND。主502body checks為兩語當前platform及新unit的本輪cohort，不能相加為整個BIN完成率。

[記憶體C](host-green-c.json)／[C++](host-green-cpp.json)各2540檢查／0 failure。舊130-row fixture與[R57輸入](../../evidence/round57-memory-witness.json)保持原樣；[新R58 binding](../../evidence/round58-memory-native-binding.json)核56個當前native來源／腳本、53個舊C/H保持，共65個suite輸入guard。fixture仍是R56來源子集，不把本輪HAL writer冒充成fixture新增row或全部GP覆蓋。

~~~powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-hal-init-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-hal-init-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout -Cpp
~~~

以上指令從專案根目錄執行。[實際目的地驗證](destination-verification.json)與[最終唯讀稽核](destination-readonly-audit.json)分開記錄compiler/host與硬體層級。

## 範圍與封存

[必要code admission](scope-admission.md)明列原19736由全opaque改為只重建其HAL code，18CAA身份reader及資料仍opaque。本輪原始code解碼範圍共3222B：HAL308＋helper30＋未採用的BLE11844候選2884B；prefix／exit preview都在上述範圍內，未把候選當成已重建函式。其餘先前protected bodies、1A334與199FC opaque邊界保持。原輸入完整檔案只作opaque copy/hash與指定code核對，未解讀新initialized／identity／RF payload。

[REA實際會話](rea-session-summary.json)確認本會話server6.4.0真的回應；native引擎未配置、firmware provider不可用，沒有以設定通過代替連線或安裝額外引擎。本輪使用已存在canonical code／本機compiler／靜態ELF核對，沒有啟動target session。

兩個獨立worker在產品仍為R57時封存。writer核R57全部319members；public-reference worker核317非target檔案內容，兩個BIN只核metadata，兩者範圍不同。父流程另完整核產品／備份／舊封存，未把較窄的worker guard說成319全檔內容驗證。[封存身分](independent-seals.json)保留。

[尚缺原機/BIN條件](native-target-status.md)：RAM0／4／8自身population、ROM內容／ABI、身份與callback依賴、完整功能、layout／stack／IRQ、實體型號及原機V4.1.60、BOOT接受與OTA均待證。全程無網路/API、韌體execution/emulation、硬體或Flash動作；只執行compiler及整數metadata host工具，沒有產出可燒錄BIN。
