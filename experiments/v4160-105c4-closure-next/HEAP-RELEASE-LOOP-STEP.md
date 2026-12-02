# Release loop：單次有限延伸

本模型延續 `heap_release_bounds.py`，由 release entry 開始；只有既有 `0x2000013c` 分支落入 `0x20000140` 才執行本次 loop step。已驗證候選 heap 為 immutable `bytes`，繼承長度、SHA-256 及上游原位 ledger，另以獨立原位 ledger 固定本步和兩個停止邊界。這不是一般 ISA emulator，也不修改任何 BIN。

依 `experiments/tsl9-resident-heap-core/evidence-v1.json`：

| PC | bytes | 解碼及行為 |
|---|---|---|
| 20000140 | 83a80700 | `lw a7,0(a5)`，32-bit little-endian |
| 20000144 | 636df508 | `bltu a0,a5,200001de`，unsigned |
| 20000148 | 63eba808 | 下一條 `bltu a7,a0,200001de`；不執行 |
| 200001de | be86 | `mv a3,a5` |
| 200001e0 | c687 | `mv a5,a7` |
| 200001e2 | a9bf | `j 2000013c` |
| 2000013c | 63fe6708 | 回跳後在此分支前停止，不開始第二輪 |

不成立停在 148；成立執行三條壓縮指令後停在 13c。若原 bounds 分支成立，沿用原模型至 126 前停止，不進 loop。新增指令由實際 heap bytes 解碼 opcode、寄存器、立即數與跳轉目的，並同時比對獨立 ledger；包括未執行的 148 和 13c。重算 digest 無法繞過 ledger，但未涵蓋 ledger 的其他 heap bytes 仍依賴 digest。測試對所有上游及新增 ledger byte 逐一 mutation 並替換 digest 後確認拒絕。

## 記憶體與故障契約

全部使用呼叫者提供的合成 memory；`read(address,4)` 必須回傳恰好四個 `bytes`，否則當作 fault。RV32 地址加法模 2^32，word 必須 4-byte aligned；未對齊在呼叫 memory 前失敗。輸入寄存器由上游檢查為 32 個 RV32 值且 x0 為零。成功指令才記 trace 並前進 PC；fault 時 PC 留在失敗指令，先前指令及 memory 變更保留，失敗 load 不更新目的寄存器。上游 store 的 fault 原子性依賴外部 memory：必須自行保證失敗寫入不產生部分或其他副作用；read fault 或錯誤寬度亦假設無外部副作用。模型不能撤銷不遵守契約的外部實作，亦不保證外部事件記錄在 fault 時回滾。測試 memory 記錄嘗試事件，且一般 unmapped 存取原子失敗。

候選來源、條件式 copy mapping、實際安裝 ROM 身分、物理 MMIO 語意、實際記憶體 fault/unaligned 行為、併發、中斷、cache/fence 等均未由此模型證實；上游 fence.i 只是合成 no-op。這不是設備執行或硬體等價性證明。比較用合成 memory、事件、邊界及故障 trace，並未連接設備。

## 驗證

在本目錄執行：

```
python -B -m unittest test_heap_release_loop_step
python -B -O -m unittest test_heap_release_loop_step
```

涵蓋 evidence 原位 bytes、無號比較及相等邊界、bounds 提前退出，以及逐 byte 重算 digest mutation。成功與 loop load fault 分別完整比對 32 個寄存器、trace、memory bytes 和事件順序；unaligned 確認未呼叫 memory，unmapped/短讀/長讀確認失敗讀取事件與先前已提交的 store。`-O` 不依賴 assert 保持驗證。
