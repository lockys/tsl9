# R60：完整藍牙事件handler原生重建

新增[來源](../../experiments/tsl9-contract-model/src/target_ble_event_handler.c)、[介面](../../experiments/tsl9-contract-model/src/target_ble_event_handler.h)、[驗證器](../../experiments/tsl9-contract-model/verify-target-ble-event-handler-native.ps1)。原11844..12388完整2884B／915指令，以C11／C++17 freestanding及RV32 inline assembly保留原register entry；不是portable host函式，歷史unported symbol現在真defined。

**尚無原藍牙OTA可燒錄BIN**，目標active。固定輸入server V4.1.00，不是原機V4.1.60；未產ET_EXEC/BIN或硬綁地址。

## 原碼與行為

[code capture](event-handler-code.json)核完整raw bytes；[獨立契約](independent-event-contract/README.md)另以fresh r2／raw／canonical核915ops、CFG915nodes／1086edges／282blocks。172conditional、42localjumps、唯一RET122CA，所有direct noncall邊皆在本體內。opaque call假設return的syntactic reachability不代表可行path、執行結果或ABI。

事件優先8000→2→4→8→16→1，每次只處理一個選定分支返回。entry用低16位sign判8000，但s1保存incoming a1完整32位；common return是mv a0,a5，已處理flag回傳raw32 XOR remainder，**沒有最終u16截位**。沒有已列bit則回0。48B frame保存RA及s0..s10。原message釋放、fresh狀態、邊界與分流次序保持。

15條4B JAL、32條2B indirectcalls與46對PC pairs（36I/10S）完整核對。32個indirectcalls在各basic block均有fresh LW a5且中間未改a5；這不證明ROM table內容、指標callability或物理ABI。

[獨立映射](independent-event-mapping/README.md)用R59已存在的address evidence及ELF/source核：14RAM target分別落BFC4／BFD0／BFE8，以三既有UND symbol與原addend重用，沒有配置資料或憑名稱宣稱allocation。111D2(236B)／10C48(182B)新增兩strong hidden alias共用私有完整本體；9102沿用既有300B alias，無複製code。

17個Flash地址1A240..1A30C、94E6 callback address及5個callee8386／10BDC／10CFE／10D2E／17DFA維持真依賴；沒有讀內容或新callee。17DFA只保留原五次呼叫，不推斷用途。這解開11844原先opaque函式，不代表其下游功能已閉合。

## 編譯／整合／host證據

[RED C](native-red-c.json)／[C++](native-red-cpp.json)實編ret stub，只有2B、0reloc、body與全部引用失敗、exit1。之後[GREEN C](native-green-c.json)／[C++](native-green-cpp.json)各8108B ET_REL，2884B、15JAL、46pair／own-anchor、107reloc／29真UND通過；unit SHA8c0b247f…f1bb9283。

[platform C](platform-c.json)／[C++](platform-cpp.json)109680／109800B，29components、275實體／310名稱、60public／35hidden、142UND／1028reloc、441B RO。[唯讀audit](staged-native-readonly-audit.json)核舊274實體／307名稱、27raw components、全部RO與82vector紀錄保持；原12388裡的handler地址pair已defined。source事件容器只append aliases，完整原source prefix保持。

[shared服務 C](services-c.json)／[C++](services-cpp.json)另核新兩alias同section/value/size。主530body checks是當前unit＋platform兩語cohort，不能與歷史加總成BIN完成率；UND120→142＝消除11844＋揭露5callee與18address refs，未以dummy或任意binding消除未知。

[host C](host-c.json)／[C++](host-cpp.json)各2540checks／0failure。[binding](../../evidence/round60-memory-native-binding.json)核60current native來源／腳本、50frozen全檔與3完整原source prefix，69suite inputs。130row fixture仍是R56來源子集；新handler／flags／GP存取沒有冒充新增fixture覆蓋。

## 原機缺口與交付

[原機／BIN條件](native-target-status.md)、[範圍](scope-admission.md)。未讀新initialized/identity/RF/version payload；18CAA、1A7A0與其他先前protected bodies保持。只執行compiler、r2靜態解碼與metadata host工具，沒有網路/API/upload/install、韌體execution/emulation、硬體或BLE/CAN/UART/SPI/Flash。

MCU／PCB／ROM身分、RAM0/4/8建立與callability、原機V4.1.60差異、完整功能與依賴、layout／stack／IRQ ABI、final link、BOOT/OTA接受仍待證。公開ROM僅R59盤點的966unique selected code/data bytes，6DD04目標未保存，不能代替實機ROM。

[REA會話](rea-session-summary.json)是本輪實際binary_session回應摘要，native providers仍未配置或不支援主機；未開target session、安裝引擎或複製工具清單。本輪使用既有local r2、canonical與compiler。

[目的地驗證](destination-verification.json)／[目的地唯讀audit](destination-readonly-audit.json)已通過指定目錄9項檢查、337檔／234模型輸入、10備份、37個舊package／4435成員回讀；兩語物件hash與stage相同。ET_REL與本機綠燈不代表原機啟動或OTA成功。
