# 10402 guard / provenance gap — turn 12（靜態、未批准）

`probe.py` 僅讀取固定完整 BIN、完整 manifest 和列出的完整 source bytes，SHA-256 pin 列於腳本及輸出；首尾重讀，不是原子快照，假設無並行修改。hash 是本地漂移檢測，不是外部認證。無硬體、target、正式 generator/verifier 執行或正式檔修改；頂層恆 `passed: false`、`model_complete: false`、exit 1。失敗不輸出 evidence。

## 關鍵 caller 的獨立靜態證據

完整 pinned caller source 的 `Original0x10440..0x10470` 與 `tsl9_feature_external_10440` 提供入口地址的來源；這是來源標示的入口**假設**，不是獨立符號或真實執行入口證明。完整 BIN hash 固定包含 0x10440..0x10474 的整個區間；從 0x10440 起按每個 little-endian halfword 的 low2（非 3 前進 2，否則前進 4）走到 0x10470，輸出所有 boundaries。這僅在映射正確、入口正確且該區間是 RV32 compressed/32-bit 指令流的假設下成立；未驗證 ISA labels、指令語義、長於 32 bit 的編碼或可達性，不能把線性切分當成獨立的 ISA 證明。

BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，長 76800，假設映射基址 0x8000：file offset 0x8470 的 `ef f0 3f f9` 由實際 32-bit little-endian RISC-V JAL 欄位解出 opcode 0x6f、rd=x1、signed immediate -110、PC 0x10470 + immediate = 0x10402。目標 window 0x10402 為 `03 d5 01 05 82 80`。caller 完整 source SHA `857edc12c65cd1090dca7ac2e0536b30d46277d7784ba771c894a31450f01c6a`，同時固定前案 snapshot，唯一 anchor 是 `.Lrecord_field_transitions_edge_10470` 的 `jal ra,...` 與 `R_RISCV_JAL,tsl9_state_leaf_entry_10402` relocation。這是 source/窗口的關聯，不是 fresh object relocation、完整 call graph 或執行可達性證明。

## 精確差距

* **code candidates**：現有 `state_leaf_reads.c` / origin 均 hash `28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487`，包含 asm 10402。前案純記憶體候選在 offset 14770 把 187 bytes block 換為 44 bytes `ENTRY int tsl9_state_leaf_entry_10402(void);`，derived hash `50c9880d57ad1d679c2a2a9a3c586149c772f3e0e59771b94e2510242a1b4a83`，另提出 leaf `snapshot/leaf.c` hash `1738aa9c65a2520f21b0d545f7422a21263962c421b6b54a06b0d308e38b6623`。這不是已接受的 source 或 object。
* **ordinary source guard**：原 record origin 為 `experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c`，destination 為 `src/native/receive/state_leaf_reads.c`，replacements 空；metadata 核對完整 inventory、origin/destination hash、唯一 replacement 與 exact adapted bytes。本實驗以 AST 精確確認 file loop 的 `need(dest.read_bytes() == expected.encode('utf-8'), 'Exact recorded adaptations: ' + item['destination'])`；其他 guard 的局部 AST 見 `../v4160-10402-ordinary-guard-ast/`，不能當成完整控制流模型。單改 destination 即不符合 hash/精確 adaptation；僅更新 hash 也不能解決 exact adaptation 或 provenance。
* **input closure**：增加 leaf 必須有可核驗 origin、record、hash 和 unit/profile；現有 build manifest 173 files / 125 units，generator 亦固定 13 data；source-build-support 固定 manifest hash。`../v4160-10402-formal-guard-delta/` 描述這些 guard 的最小可辨識影響；是否、如何調整必須獨立授權，非接受政策。此實驗固定兩個完整 manifest 但沒有驗證所有 inventory、所有 closure 或 generator 執行。
* **原 unit/object guard**：`state-leaf-reads` 使用 `queue-consumer-a0-a5`，其 origin unit hash pin 與原 spec/deriver、原 scope 和歷史 object 驗證不能自動涵蓋被拆分 unit 或新 object。新 leaf codegen、GP/witness 的定義、地址、relaxation、original unit/object 差異與 guard 保持性尚未證明。候選不等於 closure，也不等於原 object guard 通過。

尚需獨立審核 provenance、live GP/RAM ownership、witness placement、flags、alias/aggregate、build/link/image 和 runtime；不可從單一 caller 推導整合成立。

## 重播

```
python -B experiments/v4160-10402-guard-gap-turn12/probe.py
python -O -B experiments/v4160-10402-guard-gap-turn12/probe.py
python -B experiments/v4160-10402-guard-gap-turn12/test_probe.py
python -O -B experiments/v4160-10402-guard-gap-turn12/test_probe.py
```

測試從真實 pinned bytes 複製後在記憶體直接進入內層：翻轉 BIN caller offset 0x8470 並檢查精確 `caller JAL mismatch`；將實際 guard AST 的 `==` 改 `!=` 並檢查精確 `exact adaptation guard AST mismatch`。另將實際 BIN 的 0x1046c 改成 16-bit 長度，使 0x1046e 開始的 32-bit 指令覆蓋仍未改動的 0x10470 JAL，精確觸發 `caller instruction boundary mismatch`。分別在記憶體複製的 BIN、caller source、guard 開頭翻轉 window 外位元組，要求各自精確的 `pin mismatch: <path>`，不寫回原檔。正常及 -O 均執行測試；CLI 兩種模式均要求 false/exit 1。不是任意 mutation 或硬體行為的證明。
