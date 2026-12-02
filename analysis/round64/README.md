# R64：以原生SystemInit取代額外的模型橋接

目標仍是原機可啟動、相容原藍牙OTA的重建BIN，目前尚未達成。本輪直接處理啟動路徑的時鐘入口；沒有執行firmware、模擬、網路或硬體操作。

## 本輪變更與證據

新增 [target_system_clock.c](../../experiments/tsl9-contract-model/src/target_system_clock.c)／[介面](../../experiments/tsl9-contract-model/src/target_system_clock.h)；C11與C++17 freestanding inline assembly完整保留1849E..18588，234B／93ops。新實作仍提供sc_native_init，target_reset唯一跨component的offset120／type19 CALL_PLT綁定不變。舊startup_clock.c/h與原驗證器不改、不刪，保留host模型；platform不再編入它們的10個generated/helper函式與12B backend。

原leaf有16B frame，並非零堆疊。最前MMIO讀發生在SP配置前；SP8／SP12共10個memory sites、33個W32 MMIO sites與RET後18584/18586的fail tail均保留。原4096 poll後18510仍fresh讀bit17；PLL bit25及switch(mask12)==8等待沒有timeout。末a2=20000／a3=40021000，fail a4/a5=0/1、成功8/8；保留其他暫存器。沒有C core或額外48B shim call frame。

[父解析](system-clock-code.json)以raw slice、canonical與限定fresh r2三方核對；93個CFG nodes均有語法路徑，stack depth一致且RET恢復。原碼slice SHA256為 `e0debe8b77025cfb56144045a0aa7524b7a2cd2ad0bd3daa2d880408ad9758f5`。唯一新原始內容讀取是該234B code；沒有讀初始化payload或其他callee內容。初始capture錯誤假設leaf不動SP，獨立核對後改成嚴格16B frame／10次stack存取與全CFG一致性檢查；[原preimage](capture-before-stack-correction.py)保存。

## 獨立問題與未知

[啟動frontier](independent-startup-frontier/README.md)只用retained ELF／來源metadata，222UND逐owner分類，495未解重定位皆有原站點，0 orphan／0 unmapped。150direct-code中62只見於command dispatcher、85只見於15378，另3為18CAA／935C／13B5C；ordered-init有到18CAA／935C的可能路徑，不能證所有分支必行。922E的15個有序direct targets都已有actual definition，unported名稱不等於仍缺body。

[初始化與clock契約](independent-initialization-contract/README.md)區分155 code carriers（含5address-only）、6opaque address、6linker、55numeric point identities；與另一份150direct＋60data/layout＋5declared＋6opaque＋1ROM的分類粒度不同，均為222，沒有把數字相加。

Runtime copy1A7E0→[20004000,20004088)，136B；BSS到2000C950，35016B。BOOT copy3E90→[20004000,20004068)，104B；BSS到200099A0，22840B。GP+104..135在兩映像copy／zero不同，不能互換配置。GP84/88/92 copy只證slot初始化範圍，不證payload、pointer/provider；GP384先zero後被HAL由RAM8更新，RAM0/4/8在兩者初始化範圍外。沒有填zero或dummy替代provider。來源map checker只是下輪建議，本輪未實作。

## 原生與host驗證

[單元驗證](../../experiments/tsl9-contract-model/verify-target-system-clock-native.ps1)先以2B RET實際RED失敗，再不改驗證器以完整234B GREEN通過。兩語單元各1224B、0reloc／0UND／0RO，SHA `1c4f19290979ec8a0ef5d451003ae79b1518a14a794586b4e9d189803f29d80c`。

平台C/C++各138820B且完整SHA相同：`233fba31eb1397042818434399d3663e8be1cd3ce6a126ee73c9c4113cd2d7d9`。32components、277physical／320FUNC names、67public／43hidden、222UND、1820relocs、1441B RO。舊非clock的276本體／319名稱、31個raw component objects及82vectors保持。只有舊模型1286B code／10functions被原234B／1function替換，移除backend12B RO；函式數下降是實作替換，不是完成率變化。

276個非clock本體的『保持』是與R63產物比較，不等於全部均與原機byte相同。當前554集合為每語1個clock unit＋275個平台原body＋1個image-entry JAL核對；reset元件仍依linker契約重編，未列入這個逐body原碼比對集合。平台通過不能提升為reset、ROM或整個image相同；這是下一個啟動保真檢查重點。

[原生核對](native-readonly-audit.json)的當前unit＋platform body/entry集合共554checks；host兩語各2540checks／0failure，完整result與R63相同。53凍結C/H仍47整檔＋6完整prefix，另保留兩個完整R62 alias容器prefix。69個provenance guards中含host-only舊startup_clock.c與新增unit verifier；actual platform C/H＋PS輸入為67項，總input guards78。130列fixture仍R56來源，沒有新增時鐘host語意涵蓋。

首次host binding whitelist漏列新增單元驗證器，在執行host程式前拒絕；只加入該精確檔名，duplicate/path/hash/prefix guard保留。[修正記錄](host-binding-shape-correction.json)保存；沒有修改native oracle或C/C++實作。Readback比較亦明確依section名稱核對default IRQ，不能把因替換object而改變的ELF section index當code差異。

## 保存與原機條件

361product members／246model inputs；8個原件備份；R23..R63的41package／4675members與82個sidecar／delivery identities保持。[原機缺口](native-target-status.md)仍需MCU/PCB、resident ROM／ABI、RAM/provider、完整下游、IRQ/stack/final layout與原OTA證據。固定輸入為server V4.1.00，非截圖V4.1.60實機dump；沒有ET_EXEC或BIN。

已從指定目的地完成7項job：完整性1項、clock unit／platform／host各C與C++，全部通過。[目的地結果](destination-verification.json)及[readback audit](destination-readback-audit.json)核對361個產品檔案。目的地的[根驗證](../../verification-local.json)與[交付憑據](../round64-delivery.json)記錄交付身分；目標維持active，未宣稱可燒錄。
