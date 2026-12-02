# R81 最新進度

以C/C++接回由原啟動指令解出的初始SP位址常數`0x20010000`，未配置任何stack儲存空間。實驗未解析相依3→2，771個FUNC、5654條重定位與4685B RO保持。兩語離線編譯通過，**仍沒有可藍牙燒錄BIN**。

[本輪證據](analysis/round81/README.md)／[原機剩餘條件](analysis/round81/native-target-status.md)。位址數值已知與實體RAM／stack有效性是不同證據；ROM入口與19D10資料仍嚴格連結失敗。原下載完整75頁，欠缺272B的原因已排除抽取器裁切；APK巢狀內容與updater未讀部分仍屬未知。入口仍是 `pwsh -NoProfile -File ./experiments/tsl9-lookup-domain-closure/verify-native.ps1`（可加 `-Cpp`），舊R77主驗證11 UND保持原樣。

---

# R80 最新進度

以C/C++補入BLE比較資料的52B差集，與既有2152B合併成單一2204B配置；提供1572B有條件的原始資料視窗。實驗未解析相依4→3，771個FUNC錨點與5654條重定位保留。C與C++離線編譯通過，**目前仍沒有可藍牙燒錄BIN**。

[本輪證據](analysis/round80/README.md)／[原機剩餘條件](analysis/round80/native-target-status.md)。1572B範圍依賴正常ROM返回、callee-save、byte-count與不超讀等模型前提，尚未證實實體ROM讀取範圍。入口仍為 `pwsh -NoProfile -File ./experiments/tsl9-lookup-domain-closure/verify-native.ps1`（可加 `-Cpp`）；舊R77主驗證的11 UND收據保持原樣。以下歷輪報告對應各輪來源快照。

---

# R79 最新進度

以 C/C++ 加 RV32 inline assembly 補入 BLE 回呼相依程式：41個入口視窗、23段實體配置，共9868B／3323條原始指令；共享尾段只配置一次。四份回呼描述資料保留8個真實函式指標及4個原始空指標，兩張既有跳轉表96B升級為語意重定位。實驗未解析相依8→4；**仍沒有可藍牙燒錄BIN**。

[本輪證據](analysis/round79/README.md)／[剩餘原機條件](analysis/round79/native-target-status.md)。本輪C與C++靜態檢查均通過，並不表示已於原硬體執行。入口仍為 `pwsh -NoProfile -File ./experiments/tsl9-lookup-domain-closure/verify-native.ps1`，可加 `-Cpp`。舊R77主驗證保持原樣，其11 UND收據與本輪4 UND流程分開記錄；下方歷輪報告是各輪來源快照。

---

# R78 最新進度

新增[C/C++ 查表與記憶體重建實驗](experiments/tsl9-lookup-domain-closure/README.md)：三個有限 lookup views、初始化資料唯一配置，實驗 memory 未解析符號11→8，保留618個函式本體與4591條重定位。仍無可藍牙燒錄 BIN，原硬體／啟動／ROM／IRQ／stack／OTA 條件尚未證實。

本輪驗證入口：`pwsh -NoProfile -File ./experiments/tsl9-lookup-domain-closure/verify-native.ps1`，可加`-Cpp`。既有 R77 主驗證保持原樣，其11 UND報告與本輪8 UND實驗收據分開記錄。

---

# R77 最新進度

已將兩個首次讀取前有索引界限的查表資料加入C/C++：432B聯集、兩個精確OBJECT views。原618個函式本體與4591個重定位保持，memory未解析符號13→11；仍無可藍牙燒錄BIN。[本輪證據](analysis/round77/README.md)／[剩餘條件](analysis/round77/native-target-status.md)。

程式採C/C++加RV32 inline assembly保留原暫存器ABI；固定原始映像為V4.1.00，尚未執行於原硬體。驗證：`pwsh -NoProfile -File ./verify.ps1 -Suite target-dependency-closure-native`（可加`-Cpp`）。以下保留歷輪紀錄，以R77收據判斷目前狀態。

---

# R76 最新進度

以 C/C++ 加入37個必要回呼／helper（2276B／738指令）及30個有界資料視窗（27群組／546B）。整合618個函式本體，未解析memory符號70→13；嚴格最終連結仍拒絕產出韌體，尚無可藍牙燒錄BIN。[本輪證據](analysis/round76/README.md)／[原機缺口](analysis/round76/native-target-status.md)。

程式使用C/C++與RV32 inline assembly保留原暫存器ABI；並非完整原始C還原。證據來自固定V4.1.00原始BIN及本機靜態核對，尚未執行於原硬體。驗證入口：`pwsh -NoProfile -File ./verify.ps1 -Suite target-dependency-closure-native`（可加`-Cpp`）。下方保留歷輪記錄，以R76證據判斷目前狀態。

---

# R75 最新進度

已加入199個必要程式區塊的C/C++重建（24,500B／8,011指令）及10張有界跳躍表（1,036B）。兩語靜態驗證通過，整合581個實體本體，memory未解析符號137→70；嚴格連結仍拒絕產生最終韌體，尚無可藍牙燒錄BIN。[本輪證據](analysis/round75/README.md)／[原機條件](analysis/round75/native-target-status.md)。

驗證：`pwsh -NoProfile -File ./verify.ps1 -Suite target-dependency-closure-native`，可加`-Cpp`。程式採C/C++與RV32 inline assembly保留原暫存器ABI；尚未完整還原成原始C，也未在硬體執行。下方歷輪數字僅適用於各輪收據，以R75判斷目前狀態。

---

# R74 最新進度

新增66個必要程式區塊的C/C++原生重建（3400B／1124指令），既有C/H保持不變。整合後382個physical bodies、137個未解析memory符號，尚無可燒錄BIN。完整範圍、收據統計更正與限制見 [R74分析](analysis/round74/README.md)。

入口：`pwsh -NoProfile -File ./verify.ps1 -Suite target-settings-accessors-native`（可加`-Cpp`）。下方保留歷輪說明，以R74實際收據判斷目前狀態。

---

# R73 最新進度

已加入 30 個必要 callback/helper 的 C/C++ 原生重建（2,064B／708 指令），並重用七個既有私有函式；兩語編譯及靜態指令／重定位比對通過。整合後有 316 個 physical bodies、164 個未解析 memory 符號，仍無可燒錄 BIN。完整範圍、限制與目的地收據見 [R73 分析](analysis/round73/README.md)。

新入口：`pwsh -NoProfile -File ./verify.ps1 -Suite target-startup-callbacks-native`（可加 `-Cpp`）。原有歷輪說明保留在下方；以 R73 的收據判斷目前進度。

---

# TSL9 C/C++ 重建：R72

已在既有BLE C/C++模組完整27660B前綴後重建 `87C4..8A3C` callback：632B／217原指令、15次間接呼叫與5組PC-relative位址配對。原8ED0／8F5A／8F6C三個callback地址引用已有真實函式本體。[本輪證據](analysis/round72/README.md)／[原機條件](analysis/round72/native-target-status.md)。

平台286physical／330FUNCnames／72public／44hidden／218UND／1840relocs；記憶體層增加同一RAM容器中的zero-size BDF8位址標籤，38bindings，仍180UND。未知唯讀資料19A78保持UND，沒有讀取或填值。已知直接初始化圖的地址缺口7/9→6/6，另列新callback的19A78依賴；不能把這當整個啟動圖完成。

兩語unit5348B、平台142676B、code-only layout137392B、記憶體層137808B，各自同SHA。原285個physical函式與RO保持，沒有新增storage bytes；最終link仍被180個真實UND拒絕。MCU／ROM／BOOT／IRQ／stack／最終配置及原OTA尚未證明，沒有可安全藍牙燒錄的BIN。

以下保留R71與更早紀錄，各輪數字只適用於當輪證據。

# TSL9 C/C++ 重建：R71

已在原 feature-init C/C++ 模組完整保留 27069B 前綴後，新增原 callback `0xAEEC..0xAF18`：44B／14 指令，兩語機器碼完全相同。原 AF44 callback 地址現在有真實函式本體；沒有新增外部呼叫、ROM stub 或資料 provider。[本輪證據](analysis/round71/README.md)／[原機條件](analysis/round71/native-target-status.md)。

原生平台 285 physical／329 FUNC names／71 public／44 hidden／217 UND；套用 37 個既有記憶體綁定後仍有 180 UND。所有 1830 筆 relocation 只將 AF44 的 U target 改為原 AEEC；舊函式與 RO 保留。初始化地址缺口 8／10→7／9；callback 是否由 ROM 實際呼叫及事件意義仍未知。

兩語原生 unit9152B、平台141496B、code-only layout136240B、記憶體層136656B，各自同SHA。Host 各2540／0，fixture不變；這些離線結果不能證明原硬體可開機。180個真實未解符號仍阻止最終連結，尚無可安全藍牙燒錄的BIN。

以下保留R70與更早紀錄，各輪數字只適用於當輪證據。

# TSL9 C/C++ 重建：R70

已加入獨立的原生記憶體配置層：以 C11／C++17 translation unit 配合 RV32 assembler，配置原 reset 使用的 35152B NOBITS RAM，並原樣保留 136B 初始化來源。37 個有一致原位址證據的符號已綁定到對應 section；沒有填入 ROM stub 或推定堆疊配置。[本輪證據](analysis/round70/README.md)／[原機條件](analysis/round70/native-target-status.md)。

兩語記憶體層 ET_REL 均為 136508B、同一 SHA256；保留全部 284 個實體函式、328 個函式名稱、1830 筆 relocation 與原 1441B RO。未解符號 218→181；已知初始化圖中的地址義務 41／80→8／10（符號／site）。原平台與原 code-only layout 保持不變。

原資料僅作 opaque 保留，沒有恢復 C 型別、物件 extent 或指標語意。最終 VMA／LMA、堆疊、ROM provider、RAM0／4／8、實際 MCU／PCB／晶振、BOOT／IRQ 與 OTA 尚未證明；嚴格最終連結仍拒絕全部 181 個未解符號。尚無可安全藍牙燒錄的 BIN。

新增驗證入口：`pwsh -File .\verify.ps1 -Suite image-memory-relocatable`（加 `-Cpp` 驗證 C++）。只編譯與靜態連結，不執行原韌體或操作硬體。

以下保留 R69 與更早紀錄；數字與結論各自對應當輪證據。

# TSL9 C/C++ 重建：R69

已在既有BLE平台C/C++模組追加ROM callback入口85E2：406B／140原指令、4個直接呼叫與1個PC配對皆核對；共用原85C0 helper與13B資料，不另建成功stub。[本輪證據](analysis/round69/README.md)／[原機條件](analysis/round69/native-target-status.md)。

兩語平台141336B、layout136092B，皆各自同SHA；34components／284physical／328FUNC names／70public／44hidden／218UND／1830relocs／1441B RO。原283個本體與33個未改component保持相同。

有序初始化的已知直接圖已閉合120個body／159sites，但41個地址義務及未知ROM間接行為仍未閉合。578項原生cohort核對、568項layout保存及host每語2540/0皆為離線證據，不能代替MCU／ROM／BOOT／IRQ／OTA。尚無可安全藍牙燒錄BIN。

以下保留R68與更早紀錄。

# TSL9 C/C++ 重建：R68

已補上原初始化檢查鏈 `935C→9312→9298/926E`：四個函式、216B／87條原指令及六個直接呼叫，在C11與C++17原生建置產生相同機器碼。保留原比較與false結果，沒有使用實際UID產生啟用值。[本輪證據](analysis/round68/README.md)／[映像狀態](analysis/round68/native-target-status.md)。

這是含RV32 inline assembly的C/C++原生實作，尚非完整高階原始碼。共34components／283physical／327FUNC names，未解符號220→219；平台140640B、相對layout135424B。兩語主機模型各2540/0，ROM／MCU／最終記憶體配置／IRQ及原OTA仍未驗證，沒有可安全藍牙燒錄的BIN。

以下保留R67與更早紀錄；各輪數字僅代表當輪證據。

# TSL9 C/C++ 重建：R67

新增啟動識別來源函式18CAA：原50B／14指令的兩次LW32、六次SB與register效果完全保留，呼叫端檢查不變。沒有讀取實機識別值。[R67證據](analysis/round67/README.md)／[映像狀態](analysis/round67/native-target-status.md)。

C/C++平台139476B、layout134352B，兩語言各自SHA相同；舊32components不變，未解依賴221→220。最終連結仍被220UND拒絕，MCU／ROM／記憶體／IRQ及OTA未驗證，沒有可原機藍牙燒錄的BIN。

以下保留R66與更早紀錄。

# TSL9 C/C++ 重建：R66

已拆開兩個原位址不同卻共用 section 的dispatch函式，並新增已知code／RO配置契約與linker檢查，將reset四段合為連續148B。詳見 [R66證據](analysis/round66/README.md) 與 [映像狀態](analysis/round66/native-target-status.md)。

C/C++平台139232B、layout134120B，兩語言各自SHA相同。全部278個已編入實體函式及1441B RO保留；221個未解依賴仍會阻止嚴格最終連結。ET_REL內的相對配置已驗證，最終Flash位址、原機啟動與藍牙燒錄尚未驗證，沒有可燒錄BIN。

以下保留R65及更早紀錄。

# TSL9 C/C++ 重建：R65

本輪加入原始 reset 指令相容的 C11／C++17 實作：GP/SP、六組位址配對、data copy／BSS clear、CSR、4B clock JAL 與 ROM tail。詳見 [R65 分析](analysis/round65/README.md) 與 [原硬體映像狀態](analysis/round65/native-target-status.md)。

C/C++ 平台物件皆 138924B，278 個已編入實體函式都有不重疊的原位址證據；仍有 221 個未解依賴。兩語言主機模型各2540/0，這些是離線物件與模型驗證，尚未產出完整可啟動／可藍牙燒錄 BIN。

下列保留 R64 與更早紀錄。

# TSL9 C/C++ 重建：R64

本輪將平台時鐘初始化換成 [原指令 C/C++ 實作](experiments/tsl9-contract-model/src/target_system_clock.c)：1849E..18588 的234B／93指令、原16B leaf frame與全部MMIO／stack順序，沒有子呼叫。C11／C++17 freestanding inline assembly取代舊48B橋接與C core；舊 startup_clock 模型、介面與測試完整保留，平台不再編入該模型。

[單元比對](experiments/tsl9-contract-model/verify-target-system-clock-native.ps1)與整合平台均通過；兩語平台產物現在完全同SHA。原clock的4096次poll、之後fresh讀取及兩個無界等待保留，未猜時脈或增加timeout。

32components、277physical／320FUNC names、67public／43hidden、222UND／1820relocs／1441B RO。函式數減少是將10個舊模型／橋接helper換成1個原leaf；非clock的276本體／319名稱及31個raw components保持相同，僅移除舊backend12B RO，82vectors未變。所有原C/H檔案保留。

- [本輪分析與限制](analysis/round64/README.md)
- [原機與BIN條件](analysis/round64/native-target-status.md)
- [交付憑據](analysis/round64-delivery.json)
- [實際本機驗證](verification-local.json)

當前兩語554個unit／platform body/entry checks通過；host各2540checks／0failure。69個來源／驗證guard含保留的host-only模型與新單元驗證器，實際平台C/H＋腳本輸入67項；總input guards78。R56的130列fixture沒有增加新時鐘語意覆蓋，554也不能換算完成率。

目標仍為原硬體可啟動、相容原藍牙OTA的BIN。目前無ET_EXEC／BIN；MCU/PCB、ROM/ABI、RAM0/4/8與GP指標provider、完整依賴、IRQ/stack/final placement及OTA未證。輸入仍是server V4.1.00，非截圖V4.1.60實機dump。全程離線，沒有執行／模擬firmware或連線／燒錄硬體。

以下保留歷史輪次，舊數字以各輪次為準。

# TSL9 C/C++ 重建：R63

目標為原硬體可啟動、相容原藍牙 OTA 的 BIN，目前尚未達成。本輪以 C11／C++17 freestanding 原暫存器 inline assembly 重建 [15378 服務分派](experiments/tsl9-contract-model/src/target_service_dispatch.c) 的完整 3494B／1419 指令，以及 253 個 signed32 相對跳表項（1012B、171 個不同目標）。C/C++ 檔案保留 RV32／RVC 指令，尚非高階 C 語意模型或最終映像。

先分類全部舊 136 UND 與 313 次未解重定位，才選擇已知服務事件的 15378 相依；這不能證明它是開機必要路徑。9 個目標共用既有本體，新增 4 個 strong hidden alias；85 個新直接目標與兩個地址引用仍為真未解符號。舊 15378 已閉合，但未知依賴由 136 變成 222，沒有填入成功 stub。

平台 32 components、286 physical／329 FUNC names、69 public／43 hidden、1825 relocations、1453B readonly。舊 285 本體／324 名稱、29 個未增 alias 的舊物件、441B 舊 readonly 與 82 vector records 保持相同。新表格 253 個 ordinal 逐一以 ADD32／SUB32 真重定位驗證，沒有以重複目標去重遺失分支。

- [本輪分析與限制](analysis/round63/README.md)
- [原機與 BIN 條件](analysis/round63/native-target-status.md)
- [交付憑據](analysis/round63-delivery.json)
- [原生單元驗證器](experiments/tsl9-contract-model/verify-target-service-dispatch-native.ps1)
- [實際本機驗證](verification-local.json)

本輪 C/C++ 單元＋平台所選 552 個 body/entry checks 通過；兩語 host 各 2540 checks／0 failure、66 native／75 total input guards。這是當前檢查集合，不能換算完成率或加總舊輪次。130 列 R56-source fixture 沒有新增語意覆蓋；47 整檔＋6 完整前綴保存原 53 C/H，另證兩個 alias 容器的完整 R62 source 前綴。

MCU／PCB、resident ROM／ABI、RAM8 初始化、IRQ／堆疊／最終配置與原 OTA 相容性仍未證。固定輸入為伺服器 V4.1.00，並非截圖 V4.1.60 實機 dump；全程離線，沒有執行或模擬 firmware、連線硬體或燒錄。尚無 ET_EXEC 或可燒錄 BIN。

以下保留歷史輪次，舊數字以各輪次為準。

# TSL9 C/C++ 重建：R62

目標仍為可在原硬體啟動並相容原藍牙OTA的BIN，目前未達成。新增 [target_ble_dependencies.c](experiments/tsl9-contract-model/src/target_ble_dependencies.c) 的兩個原暫存器入口：17A22..17A84及95EC..9636，合172B／53指令。使用C11／C++17 freestanding inline assembly，保留原本stack讀寫及兩條compressed call/tail。

既有12864、93EE與9388本體可直接共用，無需新alias或資料配置；17A22與95EC兩個舊UND已閉合。平台31components、285physical／324FUNC names、68public／39hidden、1106relocs、136UND。所有舊283本體／322名稱及30個舊component物件bytes保持相同，441B readonly與82vector records未變。

本輪單元＋平台C/C++共552個body/entry checks，兩語host memory checker各2540checks／0failure。552與R61的560所選單元集合不同，不能拿來當完成率或退步／進步百分比。原130列R56-source fixture不變，新增函式沒有新增host語意覆蓋；64當前native guards、47整檔＋6完整prefix保存原53C/H。

- [本輪分析與限制](analysis/round62/README.md)
- [交付憑據](analysis/round62-delivery.json)
- [新增函式驗證](experiments/tsl9-contract-model/verify-target-ble-dependencies-native.ps1)
- [實際本機驗證](verification-local.json)

17A22有partial stack record及先讀後寫，不能自行補零或刪讀。95EC的回傳指標、scheduler結果、記憶體ownership及實際回呼成功仍未知。MCU/PCB、resident ROM/ABI、RAM8初始化、IRQ、最終短跳／記憶體配置及原OTA相容性仍未證。固定來源為伺服器V4.1.00，並非截圖V4.1.60實機dump。沒有ET_EXEC或BIN，未執行／模擬firmware、連線或燒錄硬體。

以下保留歷史輪次內容，數字以各輪次為準。

# TSL9 C/C++ 重建：R61

目標仍是原硬體能啟動、並相容原藍牙 OTA 的 BIN；目前尚未達成。本輪更新已選事件相依函式的 C11/C++17 freestanding 實作，以 C/C++ 檔案中的 RV32/RVC inline assembly 保留原暫存器與指令語意。這些是 ET_REL 靜態比對成果，沒有最終可燒錄映像。

新增 8 個函式、1,252B／442 指令：8386、10BDC、10CFE、10D2E、17DFA、94E6，以及內部 10AF6、17D52。四個 strong hidden alias 共用舊本體，不複製 timer／settings／BLE queue 函式。整合平台有 30 components、283 physical bodies、322 FUNC names、66 public exports、39 hidden aliases、138 個明確未解符號。舊 275 本體／310 名稱、441B readonly 內容與82向量紀錄完整保留。

本輪 C 與 C++ 共560項 native body/entry 比對通過；這是當前檢查集合，不是可燒錄完成百分比，也不和先前輪次加總。兩語 host memory checker 各2540 checks／0 failures，仍採凍結130列 R56-source fixture；新增函式沒有增加該 fixture 的語意涵蓋。

- [本輪分析與限制](analysis/round61/README.md)
- [本輪交付憑據](analysis/round61-delivery.json)
- [新增 C 原碼](experiments/tsl9-contract-model/src/target_ble_event_helpers.c)
- [單元靜態比對](experiments/tsl9-contract-model/verify-target-ble-event-helpers-native.ps1)
- [本機驗證結果](verification-local.json)

硬體晶片／PCB、resident ROM、RAM8初始化、指標配置與回呼 ABI、IRQ、最終配置及原 OTA 完整相容性仍待證明。17D52 的遞迴保留16B框架，未證終止或堆疊上限。來源仍為伺服器 V4.1.00 映像，並非截圖 V4.1.60 的實機 dump。全程離線，沒有執行 firmware、連線硬體或燒錄。

以下保留舊輪次記錄，舊數字以其輪次為準。

# re-tsl9

以C11／C++17 freestanding重建TSL9，原register entry使用RV32 inline assembly。R60補上11844完整藍牙事件handler，2884B／915指令。**尚無可在原硬體啟動或經原藍牙OTA燒錄的重建BIN**；固定來源為server V4.1.00，非原機V4.1.60。

[來源](experiments/tsl9-contract-model/src/target_ble_event_handler.c)／[介面](experiments/tsl9-contract-model/src/target_ble_event_handler.h)／[驗證器](experiments/tsl9-contract-model/verify-target-ble-event-handler-native.ps1)／[本輪證據](analysis/round60/README.md)／[原機缺口](analysis/round60/native-target-status.md)／[功能盤點](FEATURE-COVERAGE.md)／[交付驗證](verification-local.json)。

原事件優先8000→2→4→8→16→1，處理單一分支返回，保留完整32-bit raw flags XOR remainder；沒有最終u16截位。46組HI/LO（36I/10S）、15JAL與32fresh indirectcalls保留。

共用兩個既有服務本體、既有scheduler alias與三個既有RAM symbol。17個Flash內容、5個直接callee、94E6 callback本體保持真依賴，沒有猜內容、最小配置或dummy。29物件、275實體／310名稱、60public／35hidden、142UND／1028reloc；舊274實體與82vector保持。

~~~powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-event-handler-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-event-handler-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-service-events-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout -Cpp
~~~

兩語unit各8108B ET_REL；platform109680／109800B。host各2540checks／0failure、60current native guards、50frozen全檔＋3完整source prefixes；130row fixture仍為R56來源子集。

仍缺MCU/PCB/ROM身分、RAMJT建立與ROM/IRQ ABI、V4.1.60差異、layout/stack、完整依賴、final image及BOOT/OTA證據。全程離線，無韌體執行/模擬、硬體或Flash，目標active。
