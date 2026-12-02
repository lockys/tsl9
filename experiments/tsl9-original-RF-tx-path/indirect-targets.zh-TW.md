# 四個 APP RF TX 函式：有界 indirect target 說明

範圍是 `evidence-v1.json` 的 APP LLVM 指令 listing：sender `1753a..175e8`、task `17476..174ee`、completion `173ee..17442`、retry `17442..17476`，上界皆 exclusive。下表是 listing 的全部 11 個非 return 間接轉移；`indirect-targets.py` 直接按指令編碼列出，並在出現額外或缺少既列 PC 時拒絕。位址是讀取指標的**來源**，不是已證明的執行目標。JALR 實際目的為 `(register + immediate) & ~1`；此處 immediate 均為零。原始位元組與診斷 ELF 的核對方法見 `audit-v1.py`，此 inventory 本身不重做該核對。

| PC / 指令 | 來源回溯（load PC；base + offset） | 類別 |
|---|---|---|
| 175ae `jalr a5` | 17596 `lui s0,0x40`；175a2 `lw a5,76(s0)` → `[4004c]` | call |
| 175b6 `jalr a5` | 同 s0；175b0 `lw a5,512(s0)` → `[40200]` | call |
| 175c8 `jalr a5` | 同 s0；175b8 `lw a5,88(s0)` → `[40058]` | call |
| 175d6 `jalr a5` | 同 s0；175ca `lw a5,80(s0)` → `[40050]` | call |
| 17490 `jalr a5` | 1748a `lui s1,0x40`；1748e `lw a5,108(s1)` → `[4006c]` | call |
| 17496 `jalr a5` | 同 s1；17494 `lw a5,104(s1)` → `[40068]` | call |
| 174b4 `jalr a5` | 174ac `lui s1,0x40`；174b0 `lw a5,464(s1)` → `[401d0]` | call |
| 174d2 `jalr a5` | 同 s1；174b6 `lw a5,460(s1)` → `[401cc]` | call |
| 17406 `jalr a5` | 173ee `lui a5,0x40`；173f2 `lw a5,92(a5)` → `[4005c]` | call |
| 17438 `jr t1` | 17418 AUIPC + 1741c ADDI → `2000c7a0`；17420 `lw t1,4(a5)` → RAM `[2000c7a4]` | conditional tail |
| 17474 `jr t1` | 17460 `lui a5,0x40`；17464 `lw t1,88(a5)` → `[40058]` | tail |

跨 call 使用的 s0/s1 base 依賴被呼叫方保留 callee-saved 暫存器；無此 ABI 假設時其後來源也不能確定。這些來源讀取的是當時的內容；即便候選 SDK 表具有命名條目，也不證明裝置安裝的 ROM、執行時 slot 內容或回呼的目標。completion 先測試 t1 非零、清除 RAM slot、釋放 frame 再 tail；這些是 listing 關係，不證明 callback 一定發生或終止。

## return 與未解關係

各 `jalr` call 的架構 link 分別為 `175b0,175b8,175ca,175d8,17492,17498,174b6,174d4,17408`；只有外部 callee 正常以未破壞的 link 返回時才到達該位置，並非證明其會返回。`175e2,175e6,174a4,17440` 是 canonical `ret`，以當時 RA 為動態目的；前三個有函式內 RA 恢復或 guard 路徑，仍須有效入口 RA、堆疊及無破壞等前提。retry 的 `1745c` 是直接 tail 到 completion，`17474` 和 `17438` 則為未知間接 tail；它們不是可無條件接續下一指令的 call。未靜態確定的目標與返回行為均 unresolved。

**不建立完整 CFG、支配或安全性證明。** 現有 `whole_cfg` 預設仍 fail closed；本次沒有更改或放寬外部 call fallthrough 政策，也沒有把 indirect jump 當作 return。來源表是人工對 listing 的有界回溯，並非通用資料流分析器。離線測試：`python -m unittest discover -s tests -p test_rf_tx_indirect_targets.py -v`；測試涵蓋標準與 compressed transfer、EBREAK／保留編碼、額外及遺漏 transfer。未執行目標或使用硬體。
