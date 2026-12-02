# 0x140ba 至第一個控制轉移：靜態增量證據

`passed: false`；僅受限候選，非韌體替代或 ISA 獨立驗證。既有 `experiments/v4160-140ba-three-edge-c-model/` 已覆蓋 34 bytes、三出口；其 `model.c` 在第一比較不等時才標示 `read2_required`，以第二個值參數代表後續讀取，並未實際讀 RAM。本實驗不重做後續分支，只補上第一分支 22 bytes 的逐位 decoder mutation 與嚴格候選文字負例。

## 邊界及假設

入口 PC 恰為 0x140ba；`s1` 是該點完整 32-bit 值，不截斷。若沿 0x14056 正常前序到此且中途未改寫，s1 保存的是該入口的 **a0，不是 a1**；此關聯不由本片段證明。前序 frame 為入口 SP 減 192，假設先前保存成功、有效且無破壞性 alias；本片段不讀寫 frame，也不聲稱所有可能入口都經過該前序。獨立提供 `ram_2000c796` 作為讀取結果（16-bit 值）；不宣稱其來源、映射、可讀性或有效性。若將其解作目標效果，假設該讀取成功、為普通小端 RAM，無 MMIO 副作用、fault、並行變化或有關 alias；不模擬例外。此片段沒有 store、call 或其他可見外部副作用；只投影 s1/a3/a4/a5/next_pc，其他狀態及例外不作保證。比較相等至 0x141ac，不等至 0x140d0；0x140d0 之後可能有條件第二讀，超出本界。

## 原始位元證據

參考 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，file base 0x8000，長度 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

| PC | 小端 bytes | 解析 |
|---|---|---|
| 140ba | 9787ff1f | auipc a5, 0x1fff8000 |
| 140be | 9387a76d | addi a5,a5,0x6da → 0x2000c794 |
| 140c2 | 9786ff1f | auipc a3, 0x1fff8000 |
| 140c6 | 83d6466d | lhu a3,0x6d4(a3) → 0x2000c796 |
| 140ca | 3e87 | c.mv a4,a5 |
| 140cc | 6380d40e | beq s1,a3, +0xe0 → 0x141ac；fallthrough 0x140d0 |

`check.py` 從原始位元解碼 opcode、暫存器、立即數與 PC-relative 地址，對 176 個單 bit 真突變分別直接呼叫 decoder，再比較完整欄位或拒絕；不是 hash mutation。候選以 exact hash 與 translation hazard guard 固定整個結構，五個結構負例包括比較方向、出口、地址、輸入寬度和 line splice；這不是 C parser 或語義證明。checks 同時對 BIN 和候選做完整檔案 pre/post hash 快照，失敗路徑由 finally 取 post；非原子快照不能排除短暫變化。

## 重播

使用已索引 Python，無 compiler、target、ISA 模擬、C 或硬體執行：

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-140ba-state-branch-turn59/check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-140ba-state-branch-turn59/test_check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -O -B experiments/v4160-140ba-state-branch-turn59/test_check.py
```

CLI 即使 local checks 成功仍固定 exit 1、`passed: false`。無編譯或執行候選，不能主張 C 語義、編譯等價或完整 CFG 已驗證。
