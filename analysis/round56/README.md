# R56 C/C++ 排程回呼與封包支援閉包

本輪接回R55留下的13156與13CC8兩個回呼，未解符號120→118且沒有引入新UND。新增[來源](../../experiments/tsl9-contract-model/src/target_ble_queue_callbacks.c)與[介面](../../experiments/tsl9-contract-model/src/target_ble_queue_callbacks.h)，共4函式/105指令/258B。最終目標仍是原硬體可啟動且由原藍牙OTA寫入的C/C++ BIN；目前為26物件ET_REL，尚無可燒錄BIN。

| 原範圍（尾端不含） | 指令/bytes | 已確認的原指令契約 |
| --- | --- | --- |
| 13156..13160 | 3/10 | SB0至C790，沒有寫a0，保留incoming raw a0 |
| 13960..139BA | 42/90 | ROM40070原N；非零結果才經ROM4004C、8CFA與fresh ROM40068 tail |
| 13CAC..13CC8 | 12/28 | P與N皆非零才tail13960，其餘原引數tail8CFA；a4..a7暫存改寫保留 |
| 13CC8..13D4A | 48/130 | P0直接return；P非零讀兩個stride4紀錄，兩輪後均tailROM40068(P) |

13CC8各輪依序fresh讀C790+4i+2 sentinel、+5/+4條件；符合時再次LHU handle、讀U8[P]長度，送186/P+1/N到13CAC。第一輪結果不決定第二輪，也沒有「零eligible就不釋放」的新政策。13156不改寫回傳a0，未把清零動作改成return0。

13960分配operand是原N，沒有套用R55另一條路徑的N+1。Q為零時原樣回零；非零時copy(Q,P,N)→8CFA(A,B,Q,N)→fresh ROM40068(Q) tail，最終raw return承接該slot結果。配置/複製/釋放是由使用方式推論的角色，ROM實際語義與實體ABI未確認。

4條4B JAL（2條rd0 tail、2條rd1）及2組HI/LO（1個S/1個I）逐一檢查原目的地、rd、符號、addend與LO own-anchor。唯一資料符號為既有__tsl9_config_records(C790)，無新增資料內容或配置。兩個舊回呼HI已綁到新同名FUNC，LO anchor仍屬原caller。

8CFA重用既有完整280B private本體，新增strong GLOBAL/FUNC/HIDDEN alias tsl9_internal_ble_frame_8cfa，與LOCAL原函式同section/value/size/type，沒有第二份實作。舊254實體/280FUNC名稱/26aliases/441RO保存；原25個component中24個raw SHA不變，bridge只增加共體alias。現為258實體/285FUNC名稱、55public27hidden118UND886reloc441RO。

Unit C/C++各2300B，SHA41a157195b5dd09fb941910dfe5589e8427d57b5083f00c8967b5e96915a4963，2UND/8reloc/0RO。Platform C97336B/db5b38dd288fab2ac897ce48902e431a04b5ab45e071ec8114b5371721c095f0；C++97456B/a8123165905fc85aca9ef7a5fa1f27862bcc0327e5b2cec32d69a81beea19ffb。主502body checks（單元兩語各4＋平台兩語各247），alias新舊另8；這些不是整機完成率。

RET-only RED兩語各4body被拒；missing-alias RED兩語各2舊body仍相同、alias未達條件而拒。GREEN全部通過，無產品checker期待修正或重編補救。見[raw/canonical/fresh r2](candidate-evidence.json)、[規格](native-specs.json)、[staged檢查](staged-readonly-audit.json)、[獨立契約](independent-callback-scope/contract.md)、[獨立連結準備度](independent-link-readiness/README.md)。RED只有原始輸入路徑適配，條件不放寬，見[紀錄](red-profile-path-adjustments.json)。

獨立scope worker第一次四scope fresh核對後因最後的間接邊手算count有誤而未完整保存stdout，該歷史失敗另留紀錄；沒有重跑producer。它後續獨立核對parent完整retained fresh evidence、immutable raw及canonical，不把parent producer冒認為自己的獨立fresh producer。

[範圍與歷史預覽](scope-selection.md)披露有限canonical鄰接範圍；未選本體未重建，無新initdata/RFlookup/opaque內容。C/C++檔保留原RV32架構指令與register-level入口，並非原始C/C++源碼完整還原，也不是portable host-call ABI。

來源固定server V4.1.00，非原機V4.1.60 dump。無target執行/模擬、網路或硬體操作。[原機/BIN條件](native-target-status.md)仍未達成；ROM/GP/stack/IRQ、實際MCU/PCB、完整閉合、最終ET_EXEC/layout及BOOT/藍牙OTA都未證。產品與歷史分析保留備份，完整目標維持active。
