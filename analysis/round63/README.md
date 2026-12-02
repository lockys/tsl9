# R63：服務分派與真實相依展開

本輪延續以 C/C++ 產出原機相容 BIN 的目標，交付完整 15378 原暫存器入口與相對跳表。所有測試限本機編譯、ELF／指令比對及 host 整數模型；沒有 firmware 執行、模擬、網路或硬體操作，尚無可燒錄映像。

[實作](../../experiments/tsl9-contract-model/src/target_service_dispatch.c)使用 C11／C++17 freestanding inline assembly，保留原 RV32/RVC 指令；[驗證器](../../experiments/tsl9-contract-model/verify-target-service-dispatch-native.ps1)分別檢查非重定位 bytes、真重定位、跳表與別名。[原機缺口](native-target-status.md)及[本機核對](native-readonly-audit.json)界定結果。

## 選擇依據與範圍

[獨立相依分類](independent-critical-mapping/README.md)核對舊136 UND、31 component owners、313未解重定位，0孤兒／0缺原站點。分類為60 data/layout、1 resident-ROM handoff、4 opaque address、66 direct-code callee、5 declared-code-address。67 body-direct occurrences涉及66 symbols，其中62只見於14AF8直接分派。232來源標記indirect sites不是完整機器呼叫圖。

因此選已知111D2服務事件的15378相依；不能推定它是開機必要路徑。111D2只使用R55保留證據，未重讀；a0為255或candidate byte0/1，取決於保留分支條件，其他暫存器觀察不構成formal ABI。

唯一新增原始碼讀取範圍是15378..1611E（3494B／1419ops）及必要唯讀表1A378..1A76C（1012B／253 signed32 relative ordinals）。152D2、99C6只保留地址，85新直接callee本體未讀。舊protected函式／資料邊界未擴大；原整包只作不透明身分／拷貝。

## 確認的靜態結果

- computed switch：153F6 LW、153FA ADD、153FC JR，無JR fallthrough。253 ordinal映射171不同目標，重複ordinal完整保留；表SHA256為 `17e17bcfd59251eafc6b2d9427c21149f7b60328b680b3d4ca90adfaa7e24e54`。
- 37 direct calls＋170 external tails，207條皆4B JAL；2條本地2B jump、14 conditional branches、15544唯一RET。3 PC pairs皆I-type，沒有S-type。
- GP操作位於1537C（addi +84）、1539E（LBU +357）、153AC（SB +357）、15DDC（LBU +356）。未據此推定物件大小、ownership或韌體功能名稱。
- 在opaque calls返回、保留SP的語法抽象下，1419nodes皆可達，253ordinal多重邊1514／去重邊1432；16B frame於171出口復原。這不證路徑可行、callee返回、終止或實體stack容量。
- 94 unique external direct targets中9個共用舊本體；4個strong hidden alias共用843A／9770／17048／12F58既有code，沒有重複body。
- 新85直接目標不與舊136 UND的numeric targets重疊，另有152D2／99C6兩個opaque address。真依賴為136−1＋85＋2＝222；不提供dummy或成功回值。

[獨立指令／CFG／表格契約](independent-service-contract/README.md)由獨立靜態解碼與canonical交叉核對。原producer通用欄位把表pair的target_contents_read記為false；已在contract/final-audit明確校正為true，保留原producer及SHA，不改寫證據。另份mapping producer僅修正hex string／integer比較，記錄原preimage hash；沒有改native oracle。

## 原生與 host 驗證

單元兩語物件各25580B，SHA `120353c43be1aaa2604116490d5a7c096fdd987eab514dd13d2a816064057e35`：1 body／3494B、719 relocations（207 JAL＋6 PC-pair＋506 table ADD32/SUB32）、96 UND。表格以253個local-label差值建構並逐ordinal驗證，未硬填原table word。

整合平台32components、286physical／329FUNC names、69public／43hidden、222UND、1825relocations、1453B RO。保留全部舊285bodies／324names、29未改alias的舊raw components、441B舊RO及82vector records；兩個alias容器的原code與完整R62 source前綴另核。

| 語言 | 平台ET_REL bytes | SHA256 |
|---|---:|---|
| C11 | 140280 | `388932e69c1b0a22a731d844fc8f28603617c51c093a505854658fb29b94ea76` |
| C++17 | 140400 | `db62b18acf1735ff404ad269553d8e4c8a543b86c1fb8f703ac2838541a17be5` |

RED使用2B RET、253ordinal全部指向該RET，body與全部表項檢查均失敗；GREEN不改單元驗證器通過。[RED來源](native-red-input/target_service_dispatch.c)與native-red／green receipts保存實際證據。

初次整合遺漏舊dispatchReadonly總量441B。先核ELF證實僅新增1012B，再修為1453；[修正記錄](readonly-total-correction.json)及preimage保存。修前後產物SHA完全相同，未改原碼／table／逐指令檢查。歸檔preimage曾缺兩個尾端LF，核對原host hash後補回，沒有弱化guard。

當前所選單元＋平台C/C++合552 body/entry checks，非完成百分比、不得加總歷史。Host兩語各2540checks／0failure、66 native／75 total input guards；130列fixture仍是R56來源，沒有新增服務語意覆蓋。53凍結C/H為47整檔＋6完整prefix，另證兩個容器的完整R62前綴。

## 原機限制與保存

固定runtime是server V4.1.00（76800B、SHA `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`），不是截圖V4.1.60實機dump。MCU／PCB、residentROM／ABI、RAM0/4/8 population、完整callee graph、IRQ／stack／final placement及OTA仍未知。CH32V208只是先前軟體線索。

已從指定目的地完成11項job：完整性1項，服務單元、兩個alias容器單元、平台與host兩語各1項。全部通過，[目的地驗證](destination-verification.json)與[readback audit](destination-readback-audit.json)保存結果。552為服務單元＋平台body/entry的指定集合；另兩個alias單元各語12／13個body核對不加進該集合。

355product members／243model inputs；12個原件備份，R23..R62的40個分析package／4607members與80個sidecar／delivery身分保持。[根驗證](../../verification-local.json)與[本輪交付憑據](../round63-delivery.json)記錄交付身分；本階段維持goal active。[下一輪靜態frontier](next-static-frontier.json)保留94個直接目標及207站點，沒有讀取85個新callee內容。
