# R55 C/C++ 服務事件與排程支援

目標仍是可由原藍牙OTA寫入原硬體的C/C++ BIN。本輪接回112BE與196B0兩個既有註冊入口，新增[原生來源](../../experiments/tsl9-contract-model/src/target_ble_service_events.c)與[介面](../../experiments/tsl9-contract-model/src/target_ble_service_events.h)。目前是25物件ET_REL，尚無可燒錄BIN。

| 原範圍（尾端不含） | 指令/bytes | 已確認契約 |
| --- | --- | --- |
| 10C16..10C48 | 16/50 | 三個16bit sentinel依序返回首個位置0/1/2或3 |
| 10C48..10CFE | 65/182 | BFDD清零、BFDC fresh read、42槽與3紀錄掃描、兩種tail |
| 111D2..112BE | 83/236 | 狀態短路、42x6掃描、15378原呼叫與排程/尾呼叫順序 |
| 112BE..1135E | 55/160 | 事件優先2→1→16→8→4，每次處理一bit並回原mask XOR該bit |
| 133FA..13474 | 40/122 | 短路讀取、C790寫入及300排程，回1不依賴scheduler結果 |
| 13AF0..13B5C | 44/108 | raw長度、ROM配置/複製、條件延遲、排程結果與釋放tail |
| 196B0..19736 | 49/134 | bit15→bit0→bit13→bit14優先與原ROM/RTC順序 |

共7函式/352指令/992B、12條rd1 JAL與22組HI/LO（15I、7S）。[raw/canonical/fresh r2](candidate-evidence.json)、[規格](native-specs.json)、[主ELF稽核](staged-readonly-audit.json)、[獨立契約](independent-service-events-contract/contract.md)及[獨立建置](independent-service-events-link/README.md)保留證據與限制。來源以C11/C++17檔承載原RV32暫存器入口，架構相關指令保留；這些宣告不構成portable host-call或已證實的實體ABI。

112BE保留32bit原mask與每次單bit回傳；bit8把原entry a0完整保存交給ROM40058(originaltask,4,2)。196B0的bit13路徑在ROM401EC前a0已是原mask XOR1，之後1950C與ROM40058(U8[gp+388],0x2000,192000)，回原mask XOR0x2000；未知bit不改成新政策。

10C48入口清的是BFD0+13（BFDD），條件讀BFD0+12（BFDC），tail task讀BFD0。111D2另用BFC4/BFC5，並在非零flag路徑清BFDC後呼叫10C48；各fresh read及重複store保持。10C16讀BFE8+2/+14/+26，不把首個sentinel位置解讀為連線總數。

133FA不是無副作用predicate：滿足任一組原條件時寫C790+0，再9102(13156,0,300,0)，忽略schedule結果回1。C790共用既有__tsl9_config_records；原14A5E/62地址運算另核同址，未讀資料內容、未猜配置。

13AF0先ROM40070(raw N+1 mod32)，SB低8位N，再ROM4004C(Q+1,P,N)，133FA決定10/100，9102(13CC8,0,delay,Q)。scheduler回0不free而回0；非零tail ROM40068(Q)，承接其raw return。未依直覺反轉成功/錯誤含義，未加clamp或假成功。

配置、複製、釋放等名稱是依暫存器引數與使用方式推論的角色；ROM slot實際語義與ABI尚未確認。服務層註冊來源也不構成所有下游都是藍牙協定的證明。

1950C共用既有完整6B本體，以一個strong GLOBAL/FUNC/HIDDEN alias接入；未增加第二份本體。原247實體/272名稱/25aliases/441B RO與vector82/62、IRQ/MEPC契約保存。原24個component中23個raw SHA不變，BLEservices只改共體alias容器。

Unit C/C++各5640B/2public/9UND/56reloc/0RO。Platform C95948B、C++96068B，25component/254實體/280名稱/53public+26hidden/120UND/878reloc/441RO。兩個舊回呼位址引用已綁到新入口，同時保留新15378、13156、13CC8下游引用。

同一修正版checker的RET-only RED兩語各7body失敗，GREEN全通過；missing/present alias兩語exit1/0，15個舊本體都保持。主4次編譯500body checks，alias另60；舊跳表每語22槽，合計44表項檢查，另2項舊AD資料檢查。這些是靜態驗證數量。

[檢查程式修正](producer-corrections.json)保留初始R54清單殘留；[平台profile修正](platform-profile-correction.json)保留首次五個binding期待不符與完整失敗收據。只修正單元/平台的UND或defined期待，所有opcode、rd、addend、anchor、body與計數條件保持；平台native object前後SHA一致。

本輪曾以有限canonical預覽106EC..109DC記錄修改器與15378部分dispatcher，未重建它們，也未讀lookup/branch-table內容。11844仍只有局部預覽，未取得完整本體。13156/13CC8只記位址。既有104AE歷史canonical預覽披露、所有protected-body/opaque/initdata限制保持。見[scope紀錄](scope-selection.md)及[原機/BIN條件](native-target-status.md)。

固定來源仍是server V4.1.00而非原機V4.1.60 dump。無target執行/模擬、網路或硬體操作；ROM/GP/IRQ/stack/最終layout、ET_EXEC/BIN與實體BLE OTA仍未證。

