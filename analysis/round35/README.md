# R35：原生 CAN／Timer 完整中斷鏈

本輪把剩餘兩個觀察向量目標接成 C11／C++17 RV32 函式。完整6函式共263條／810B，原有74函式另作保存核對。仍是 ET_REL，沒有可藍牙刷寫的 BIN。

| 原始範圍 | 本體 | 已證軟體範圍 |
| --- | --- | --- |
| 12A34..12A68 | 17條／52B | CAN pending gate、32B local、兩實際 helper、兩 MRET 路徑 |
| 18ACC..18B70 | 53條／164B | standard／extended 路徑、全部 fresh mailbox 讀取、FIFO0／1 release |
| 129D8..12A34 | 32條／92B | 32×12B first-free slot、原始 ID／DLC／ROM 呼叫及最後旗標寫入 |
| 977C..9936 | 138條／442B | 完整狀態分支、fresh reads、原始 signed DIV／wrap、ROM與callback時序 |
| 81B0..81CA | 11條／26B | ROM table0x4007C 回值的u32乘10再右移4及原RA frame |
| 93CC..93EE | 12條／34B | 原有 TIM 半字存取、停止序列、RET |

19組 AUIPC／low 以 HI20／LO12_I或LO12_S relocation表示。原RAM identities為 CAN slots0x2000C034、Timer state0x2000BEBC；新碼要求明確的 __tsl9_can_rx_slots／__tsl9_timer_state，沒有任意放置或配置假 RAM。每組均核對原始地址、寄存器、symbol＋addend及同一AUIPC anchor。

8個直接呼叫包含6個4B JAL與2個2B RV32 C.JAL，逐一核對原始target／rd與實際defined callee relocation。LLVM的c.jal遇跨section符號會擴成4B；[編譯器反例](compiler-width-failure.json)與[最小探針](probes/compressed-call.c)定位該行為，實作用.insn cj產生真正2B C.JAL＋R_RISCV_RVC_JUMP。沒有放寬 byte／width 期待值。

上述函式的非重定位位元組全部與固定 Runtime 相同；重定位立即數另由上述證明約束。單週邊C／C++ ET_REL各4,144B（2defined／2data UND／46reloc），向量各10,508B（2defined／8UND／63reloc），六物件platform18,616／18,736B（13defined／9layout UND／134reloc）。62個非零向量項目均指向實際defined函式，20個零值維持原資料，無空handler代替。

[基線](source-baseline.json)、[原碼範圍與重定位規格](native-specs.json)、[staging](verification-staging.json)、[目的目錄驗證](destination-verification.json)、[CAN獨立契約](independent-can/contract.md)、[Timer獨立契約](independent-timer/README.md)、[原機條件](native-target-status.md)、[C/C++](../../experiments/tsl9-contract-model/src/target_peripherals.c)。

## 已確認的限制與未知

CAN每次IRQ最多取一筆，FIFO release先於slot producer；full queue沒有捏造成功回值。extended路徑不初始化StdID欄，而IRQ仍讀該欄低16bit；raw DLC只&0xF、沒有clamp8。ROM0x4004C實際callee／copy ABI及輸入限制未證，不能宣稱extended／DLC所有情形安全或完整支援。ID0與空槽marker重疊及partial publish條件保持原碼。

Timer無新增DIV除零gate、snapshot或wrap-aware比較；nullable callback與ROM0x40068／0x4007C仍依原ABI。2B C.JAL最終距離、共享RAM所有使用者／初始化、實體MCU／ROM／IRQ自動context、完整Runtime入口／功能／stack與OTA相容性均待證。

來源為server V4.1.00，不是原機V4.1.60 dump。全程離線、不執行新舊IRQ、不做模擬或硬體／網路操作，既有敏感指令與13E6A body維持排除。

