# v4.1.60：四個 82a8 callsite 的靜態 handoff

離線、唯讀、有限範圍；不是執行、可達性或完整 CFG 證明。Reference `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 bytes，offset 0 對應 PC 8000；完整 SHA-256 前後皆為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。本檢查固定整段 caller bytes（含前一個 call）與 callee bytes；以下指令邊界及 block 是以所列 continuation 為入口的條件式解讀，不排除外部跳入。

| PC | raw offset | little-endian | signed JAL displacement | rd | target | return PC | local entry |
|---|---|---|---:|---|---|---|---|
| 145e2 | c5e2 | ef307fcc | -49978 | x1 | 82a8 | 145e6 | 145a0 |
| 14632 | c632 | ef307fc7 | -50058 | x1 | 82a8 | 14636 | 145e6 |
| 1465c | c65c | ef30dfc4 | -50100 | x1 | 82a8 | 14660 | 14636 |
| 14676 | c676 | ef303fc3 | -50126 | x1 | 82a8 | 1467a | 14660 |

JAL 的 offset 從指令 PC 算，ra 是 PC+4。local entry 分別緊接前一個 call（1459c、145e2、14632、1465c）；不將 call 前的暫存器狀態傳過 call。

## Caller 中最近的參數寫入

只在各列 local entry 到 call 之間讀取，且以該入口順序流到 call、無外部中途進入為條件。這些是 caller 發出的指令，不是實測 runtime 值；`sp` 的數值未知，記號只是指令運算式。

| call PC | a0 | a1 | a2 |
|---|---|---|---|
| 145e2 | 145b6 `0545` c.li a0,1 | 145b4 `9545` c.li a1,5 | 145a8 `5010` c.addi4spn a2,sp,36 |
| 14632 | 1462a `0545` c.li a0,1 | 14628 `9945` c.li a1,6 | 14626 `5010` c.addi4spn a2,sp,36 |
| 1465c | 14656 `0545` c.li a0,1 | 14650 `9d45` c.li a1,7 | 1463e `5010` c.addi4spn a2,sp,36 |
| 14676 | 14670 `0545` c.li a0,1 | 1466e `8d45` c.li a1,3 | 14668 `5010` c.addi4spn a2,sp,36 |

各列記錄的寫入到 call 之間無其他 a0/a1/a2 寫入或 call；不假設其他暫存器、載入值、記憶體或先前 callee 保存 caller-saved 暫存器。特別是 145ec `9385f7ff` 寫 a1，但之後 14628 覆寫；它不構成 14632 的參數。其他 block 外或跨 call 的 a1 一律未知。

## 82a8 內的靜態 handoff（不是外部 target 的語義）

- 82a8 `b7070400` lui a5,0x40；82ac `03a3c704` lw t1,76(a5)：t1 為載入值，未知。82b0 `b147` li a5,12；82b2 `b385f502` mul a1,a1,a5。
- 82b6 `97470020` auipc a5,0x20004；82ba `938727f0` addi a5,a5,-254：僅此單一 pair 的 PC-relative 算術為 `(0x82b6 + 0x20004000 - 254) mod 2^32 = 0x2000c1b8`，不是記憶體內容。
- 82be `3287` mv a4,a2；82c0 `3146` li a2,12；82c2 `ae97` add a5,a5,a1。82c4 `01c5` beqz a0,82cc；非零分支 82c6 `be85` mv a1,a5、82c8 `3a85` mv a0,a4、82ca `0283` jr t1；零分支 82cc `ba85` mv a1,a4、82ce `3e85` mv a0,a5、82d0 `edbf` j 82ca。
- 上述四個條件式 caller 寫入 a0=1，故在該條件及無中途進入下取非零分支；僅記錄 82c6/82c8 的來源指令，handoff 的 a1 數值不作推算，標記 unknown；a0 來源 a4、a2 由 82c0 寫 12。t1 loaded、目標 unknown，JALR 清除目標最低 bit；不 dereference、不假設外部目標或其返回與 clobber 行為。ABI 的 caller-saved a0–a7、t0–t6、ra 不能跨 call 假定保持；若 a1 由 load 取得或經可能 clobber 的 callee 而無後續明確寫入，其值亦 unknown。無 sequential state simulation。

## 驗證

使用 indexed Python，從 repo root 執行：

```
python -B experiments/v4160-opaque-slot-callsite-handoff-turn26/test_survey.py
python -O -B experiments/v4160-opaque-slot-callsite-handoff-turn26/test_survey.py
python -B experiments/v4160-opaque-slot-callsite-handoff-turn26/survey.py
python -O -B experiments/v4160-opaque-slot-callsite-handoff-turn26/survey.py
```

Survey 的 global `passed` 永遠 false、exit 1，即使 `bounded_checks_passed` true；這不是全域完成聲明。測試所有 pinned window bits、每個 JAL 的所有 bits、PC/rd/target 和 caller boundary 反例；檢查前後完整 BIN hash 和兩種 Python 模式。Mutation 僅在記憶體，不寫 BIN。沒有 target 執行、硬體、clang、未索引分析工具或 src/舊實驗寫入。
