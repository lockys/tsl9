# R60：完整 BLE event handler 的獨立靜態契約

只核對核准 code `11844..12388`：**2884 bytes／915 instructions**，raw、fresh r2、原 canonical 的地址／大小／bytes／opcode 全部一致。沒有編譯或執行／模擬 target、連網、碰硬體、改動 stage／產品／canonical，也沒有讀 initialized、identity、RF、version payload 或其他 callee body。

基線仍是 sealed **R59，331 files／231 inputs**，manifest `764c53a16d465a9b7ca746f5482be7df393d1649374ff4c106b57e0525af0f68`。固定 Runtime SHA 為 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，canonical SHA 為 `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。所有計數由 [audit_static.py](audit_static.py) 計算；完整資料與實際工具／輸入 hashes 見 [static-evidence.json](static-evidence.json)，寄存器層契約見 [contract.json](contract.json)。

## 已確認的完整範圍與 CFG

48B frame 恰保存 RA、s0..s10 共12 words，沒有 s11 存取。SP 只在入口減48、`122C8` 加48；唯一 RET 是 `122CA`，共同 epilogue 為 `122AE`。RET 後 `122CC..12388` 是同一函式的其他分支，最後仍回跳函式內，沒有從 END fall through。

程式化 CFG 有 **915 instruction nodes、1086 edges、282 basic blocks**，915 nodes 全部 syntactically reachable。172 個 conditional branches 和42個 local direct jumps 都落在本範圍的指令起點。42個 jump 包含34個2B、8個4B。此圖將 opaque calls 視為可能返回的邊界，沒有證明條件可同時成立、callee 返回、迴圈終止或實體執行。

15個 direct calls 都是4B JAL rd1，目的與次數為：`111D2×2、17DFA×5、10D2E×3、10BDC×1、10CFE×1、9102×1、10C48×1、8386×1`。只保存呼叫地址／原始參數來源，不擴讀其 body。

## Event 優先序與回傳寬度

**優先序為 `8000 → 2 → 4 → 8 → 16 → 1`**。每次處理第一個符合的分支便返回。入口以 `slli/srai16` 檢查 low16 的 signbit，也就是 bit15；但 `11864` 的 s1 保存完整 raw32 a1。

處理過的分支回傳 **完整32-bit `s1 XOR selected_bit`**。`122C6` 只有 `mv a0,a5`，沒有最終 uint16 截位；不能套用其他 handler 的低16 remainder 契約。如果沒有這六個 bit，`121E8` 設 a5=0，直接回傳0，不是保留所有未知 bit。

| 選定 bit | 可確認行為，ROM 名稱／ABI 持續 opaque |
|---|---|
| `8000` | `11870` 用 fresh slot`4006C` 取得指標至s0。NULL 直接 consume8000；非NULL先讀 header byte，比對 raw176，之後解析多條件分支。connection halfwords 位於`2000BFEA/BFF6/C002`，record base`2000BFE8`。路徑可經`1229E` slot`4012C`（顯式a0=s0+8，a1=R8[s0+4]），再`122A8` slot`40068`（a0=s0）；不把這些叫作已證 allocation/free／ownership API。 |
| `2` | slot`401B4(3,1,0)` raw結果非零時呼叫`40058(saved-entry-a0,2,1600)`，為零時呼叫`4005C(saved-entry-a0,2)`；兩者都 XOR2 返回。 |
| `4` | fresh slot`4019C` 呼叫後 XOR4；沒有替未明示的參數補值。 |
| `8` | byte`2000BFDD` 為零會跳過呼叫，仍 consume8；否則 slot`401BC` 的顯式參數為`(1,0,R8[2000BFDE],address2000BFDF)`。 |
| `16` | slot`4017C` 的顯式a0=`FFFF`；再讀 W32`2000BFD8`。非零才依序呼叫`10BDC、10CFE(3)、9102(address94E6,0,100,0)`。之後清 byte`2000BFDC`、呼叫`10C48`、XOR16。`94E6` 僅地址引用，角色與 body 未讀。 |
| `1` | fresh slot`401B0`，a1/a2 為 opaque addresses`1A300/1A30C`；XOR1 返回，未讀其內容。 |

上述高事件路徑會讀入指標所指的欄位並呼叫多個 raw providers；這不建立實際 buffer extent、輸入格式有效性或 provider lifetime。也不將 raw provider 回傳值統一解釋成成功或失敗。

## PC pairs、截位與 fresh accesses

全部 **46 個 adjacent AUIPC pairs** 都是連續4B HI＋4B LO，同 base register；獨立依 raw I/S immediate 計算 original target。36 I-form／10 S-form，包含24 address-only、12 read（3×LHU、9×LBU）、10 write（6×SB、2×SW、2×SH），共32個不同目標地址。機器資料的「address only」表示本次沒有解讀 target contents；它不否認程式本身記錄的讀寫寬度。

外部常數地址、state addresses 及94E6都維持 opaque reference；沒有因為附近格式或名字而讀取 payload、推定 allocation、加入 table bounds 或自動綁 linker。

32個 indirect calls 全是2B `jalr a5`。每個 call 在自己的 basic block 中都找得到 fresh `LW a5`，其間沒有 a5 重定義；證據逐筆列出 load PC／base operand。這只證 local freshness，不證 loaded word 可呼叫、數值 base 恰為實體 ROM，或 opaque callees 維持 s-reg／GP。不可把重複 loads hoist 成一次 provider 假設。

原始 field 截位也須分開保留：例如`1220C/1221C/1221E/12224` 將 halfword 加1後以 SLLI16／SRLI16 形成 u16 wrapping；`119A8` 將一個 byte-sum mask255，再參與低32-bit 組合。這些局部截位不等於 event remainder 也截16。未新增 packet bounds／格式正常化或更寬的位址證明。

## 尚未成立的結論

這份證據確立 bounded code／CFG／raw register operations。ROM 的真正實作和 ABI、傳回指標內容／長度／ownership、callee preservation、payload 識別、硬體行為、可呼叫性及 ET_EXEC／BIN readiness 都仍未因此成立。

[final-audit.json](final-audit.json) 封存前只重核 input/tool/source hashes、產品 manifest、count／contract 和本包六檔，不重跑已成功 producer，不編譯或觸碰 destination build。封存後停止修改。
