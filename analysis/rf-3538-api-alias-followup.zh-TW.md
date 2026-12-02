# RF API：0x20003538 的間接 alias 後續追查

## 結論

**找到需要保留的條件性間接寫入候選，尚未找到固定的非零 pointer 初始化入口。** 候選 SDK `RF_Tx` 可在特定路徑經 `[0x20003534]` 間接寫記憶體；如果該 word 當時指向 `0x20003538`，就會覆蓋目標。現有證據沒有建立這個相等關係、路徑可達性或指標容量；不能將條件式寫入說成已觀察到的初始化，也不能據此排除其他 writer。startup zero 的獨立條件仍見 [初始化覆蓋](rf-3538-init-coverage.zh-TW.md)。

## 固定來源與逐指令見證

候選 carrier `analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin`，長度 0x2EA66，SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`，offset 0 為 0x40000；header `original-dec2023/wchble_rom.h` SHA-256 `647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c`。header 的 index 102 對應 `RF_Tx(txBuf, txLen, pktTxType, pktRxType)`；`rfStatusCB` 的 `rxBuf` 是接收 buffer，但 header **沒有**說明它儲存於哪個全域 word 或由誰分配。APP 已知以 slot `0x401CC` 呼叫，candidate slot 對應 `0x64CEC` 的連結仍需 resident 身分成立，見 [TX path](../experiments/tsl9-original-RF-tx-path/README.md)。

以同一候選 image 的原始指令為準，完整 listing 可查該 TX path 的 `evidence-v1.json`：

| PC | bytes | 指令／條件意義 |
|---|---|---|
| 64D14、64D22 | `37340020`、`13044451` | `s0=0x20003000+0x514=0x20003514` |
| 64E0E | `0850` | `lw a0,32(s0)`，讀取 pointer word `0x20003534`，**不是**讀取 target word |
| 64E10 | `63080c0c` | `beqz s8,0x64EE0`；s8 在 `64D20` 由傳入 a0 複製，仍依控制流及 ABI 條件 |
| 64E14、64E18 | `23007501`、`04b1` | 非零分支 `sb s7,0(a0)`、`qk.c.sb s1,1(a0)` |
| 64E1A..64E24 | `2686e285090597b0f91fe7802051` | 以 `a0+2`、caller buffer 與長度傳遞給 helper；其實際寫入範圍／副作用此處未封閉 |
| 64EE0 | `23207501` | 零分支 `sw s7,0(a0)`；word store 的來源是寄存器值，**不是**證明其為 pointer 的來源 |

所以若 64E0E 讀到 `0x20003538`、指令實際到達且記憶體有效，兩個分支各有一次與目標重疊的 store；非零分支第二個 byte store也重疊。其他 pointer 值也可能造成部分 overlap。這是有界 alias 條件，不是固定目的地。`[0x20003534]` 和 `[0x20003538]` 是不同 word；不能因相鄰就視作相同指標，不能將 txBuf 或 header 的 rxBuf 直接視為其值。且 callee、call/interrupt 或其他 agent 可改變記憶體，不能把一次 load 外推為整個生命週期。

## 可重現測試與邊界

```text
python scripts/check-rf-3538-api-alias.py
python -m unittest discover -s tests -p test_rf_3538_api_alias.py -v
```

工具鎖定完整 carrier/header hash、長度和列出的真實指令 bytes；測試對影像內見證、影像其他位置、截斷、header 修改均拒絕，並測半開區間 overlap 與 overflow。這些是**身分／算術測試**，不是執行指令或實機 mutation tests；完整 hash 拒絕 mutation 本身不能證明語意分析的完整性。由於未找到固定非零初始化入口，沒有冒充對該入口的 mutation tests。

未完成 `[0x20003534]` 的 writer／allocation 追查、helper 與間接 callback 副作用、跨分支和呼叫的 sound alias 分析、其他 RF APIs／所有 callers 或整個 image 的 writer 完備性。候選 header 和 ROM 不證明實際設備 resident 身分；沒有連線、刷寫、目標執行或改動輸入。後續應從 `0x20003534` 的初始化與生命週期開始，解析 helper 的目標及有效範圍，並對可證明的固定入口再做原始指令 mutation 測試。
